"""
routers/schedule_generator.py
FastAPI router for schedule generation, viewing, and substitution.
"""
import json, os
from pathlib import Path
from typing import Optional
from fastapi import APIRouter, HTTPException, BackgroundTasks
from pydantic import BaseModel

router = APIRouter(prefix="/api/schedule-gen", tags=["schedule-generator"])

DATA_DIR = Path("data")
SCHEDULE_FILE = DATA_DIR / "generated_schedule.json"

# ── Lazy-load generator ───────────────────────────────────────────
_generator = None
_schedule_cache = None

def get_generator():
    global _generator
    if _generator is None:
        import sys; sys.path.insert(0, "backend")
        from services.schedule_generator import ScheduleGenerator
        _generator = ScheduleGenerator()
    return _generator


def get_cached_schedule():
    global _schedule_cache
    if _schedule_cache is None and SCHEDULE_FILE.exists():
        _schedule_cache = json.loads(SCHEDULE_FILE.read_text())
    return _schedule_cache


# ── Models ────────────────────────────────────────────────────────
class GenerateRequest(BaseModel):
    seed: int = 42
    force: bool = False

class SubstituteRequest(BaseModel):
    absent_teacher: str
    day: int  # 0=Monday … 4=Friday

class ApplySubRequest(BaseModel):
    lesson_id: str
    substitute_teacher: str


# ── Endpoints ─────────────────────────────────────────────────────

@router.post("/generate")
async def generate_schedule(req: GenerateRequest):
    """Generate a full weekly schedule. Takes ~1-2 seconds."""
    global _schedule_cache
    gen = get_generator()
    result = gen.generate(seed=req.seed)
    SCHEDULE_FILE.write_text(json.dumps(result, ensure_ascii=False, indent=2))
    _schedule_cache = result
    return {
        "ok": True,
        "data": {
            "total_lessons": result["stats"]["total_lessons"],
            "conflicts": result["stats"]["conflicts_count"],
            "stats": result["stats"],
        }
    }


@router.get("/schedule")
async def get_schedule(class_name: Optional[str] = None,
                       teacher: Optional[str] = None,
                       day: Optional[int] = None):
    """Return generated schedule, optionally filtered."""
    sched = get_cached_schedule()
    if not sched:
        raise HTTPException(404, "Schedule not generated yet. Call POST /generate first.")
    slots = sched["slots"]
    if class_name:
        slots = [s for s in slots if s.get("class") == class_name]
    if teacher:
        slots = [s for s in slots if teacher.lower() in s.get("teacher","").lower()]
    if day is not None:
        slots = [s for s in slots if s.get("day") == day]
    return {"ok": True, "data": {"slots": slots, "bell": sched["bell"], "days": sched["days"]}}


@router.get("/schedule/class/{class_name}")
async def get_class_schedule(class_name: str):
    sched = get_cached_schedule()
    if not sched:
        raise HTTPException(404, "Schedule not generated yet.")
    gen = get_generator()
    result = gen.get_class_schedule(class_name, sched["slots"])
    return {"ok": True, "data": result}


@router.get("/schedule/teacher/{teacher_name}")
async def get_teacher_schedule(teacher_name: str):
    sched = get_cached_schedule()
    if not sched:
        raise HTTPException(404, "Schedule not generated yet.")
    gen = get_generator()
    result = gen.get_teacher_schedule(teacher_name, sched["slots"])
    return {"ok": True, "data": result}


@router.get("/classes")
async def get_classes():
    classes = json.loads((DATA_DIR/"classes.json").read_text())
    return {"ok": True, "data": classes}


@router.get("/teachers")
async def get_teachers():
    teachers = json.loads((DATA_DIR/"teachers.json").read_text())
    return {"ok": True, "data": [
        {"name": t["name"], "subjects": t.get("subjects",[]),
         "weekly_hours": t.get("weekly_hours",0), "role": t.get("role","teacher")}
        for t in teachers
    ]}


@router.get("/stats")
async def get_stats():
    sched = get_cached_schedule()
    if not sched:
        return {"ok": True, "data": {"generated": False}}
    return {"ok": True, "data": {**sched["stats"], "generated": True,
                                  "conflicts_list": sched.get("conflicts",[])[:20]}}


@router.post("/substitution/find")
async def find_substitution(req: SubstituteRequest):
    sched = get_cached_schedule()
    if not sched:
        raise HTTPException(404, "Schedule not generated yet.")
    gen = get_generator()
    proposals = gen.find_substitutes(req.absent_teacher, req.day, sched["slots"])
    if not proposals:
        return {"ok": True, "data": {"proposals": [], "message": "No lessons found for this teacher on this day."}}
    return {"ok": True, "data": {"proposals": proposals, "absent_teacher": req.absent_teacher}}


@router.post("/substitution/apply")
async def apply_substitution(req: ApplySubRequest):
    """Apply a substitution to the cached schedule."""
    global _schedule_cache
    sched = get_cached_schedule()
    if not sched:
        raise HTTPException(404, "Schedule not generated yet.")
    updated = 0
    for slot in sched["slots"]:
        if f"{slot['day']}_{slot['period']}_{slot['class']}" == req.lesson_id:
            slot["is_substitution"] = True
            slot["substitute_teacher"] = req.substitute_teacher
            slot["original_teacher"] = slot["teacher"]
            slot["teacher"] = req.substitute_teacher
            updated += 1
    if updated:
        _schedule_cache = sched
        SCHEDULE_FILE.write_text(json.dumps(sched, ensure_ascii=False, indent=2))
        return {"ok": True, "data": {"updated": updated}}
    raise HTTPException(404, f"Lesson {req.lesson_id} not found.")


@router.get("/heatmap")
async def get_heatmap():
    """Teacher load heatmap data for dashboard visualization."""
    sched = get_cached_schedule()
    if not sched:
        return {"ok": True, "data": []}
    from collections import defaultdict
    teacher_day_count = defaultdict(lambda: defaultdict(int))
    for s in sched["slots"]:
        if not s.get("is_ribbon"):
            teacher_day_count[s["teacher"]][s["day"]] += 1
    heatmap = []
    for teacher, days in teacher_day_count.items():
        row = {"teacher": teacher, "days": [days.get(d, 0) for d in range(5)],
               "total": sum(days.values())}
        row["max_day"] = max(row["days"])
        row["overloaded"] = row["max_day"] > 7
        heatmap.append(row)
    heatmap.sort(key=lambda x: -x["total"])
    return {"ok": True, "data": heatmap[:30]}
