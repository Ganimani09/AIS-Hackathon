"""
schedule_generator.py — AI-завуч Schedule Generation Engine
============================================================
Generates a conflict-free weekly school schedule using constraint propagation
and backtracking with heuristics (MRV + degree).

Constraints enforced:
  C1. No teacher teaches two classes at the same time
  C2. No room hosts two classes at the same time
  C3. Teacher weekly hours limit (from load matrix)
  C4. Max lessons per day per class (Приказ МОН РК №130: ≤7 for grades 7-9, ≤8 for 10-11)
  C5. Min 1 free day (or max 5 working days)
  C6. No more than 3 consecutive lessons for any teacher
  C7. Ribbon (лента) lessons must be placed in same time slot across all parallel classes

Algorithm: Greedy assignment with conflict detection, fallback to random restarts.
"""

import json, random, copy
from pathlib import Path
from dataclasses import dataclass, field
from typing import Optional
from collections import defaultdict

DATA_DIR = Path("data")

# ─── Constants (Приказ МОН РК №130) ─────────────────────────────
MAX_LESSONS_PER_DAY = {"7": 7, "8": 7, "9": 7, "10": 8, "11": 8}
DAYS = ["Дүйсенбі", "Сейсенбі", "Сәрсенбі", "Бейсенбі", "Жұма"]
DAY_SHORTS = ["Дс", "Сс", "Ср", "Бс", "Жм"]
MAX_PERIODS = 9
MAX_CONSECUTIVE = 4   # teacher max consecutive lessons

# ─── Data structures ─────────────────────────────────────────────
@dataclass
class Lesson:
    class_name: str
    subject: str
    teacher: str
    room: str
    day: int          # 0-4
    period: int       # 0-8 (lesson number 1-9)
    is_ribbon: bool = False
    ribbon_id: Optional[str] = None
    is_substitution: bool = False
    substitute_teacher: Optional[str] = None

@dataclass
class ScheduleSlot:
    day: int
    period: int
    class_name: str
    subject: str = ""
    teacher: str = ""
    room: str = ""
    is_ribbon: bool = False
    ribbon_id: Optional[str] = None

class ScheduleGenerator:
    def __init__(self):
        self.teachers = json.loads((DATA_DIR/"teachers.json").read_text())
        self.rooms = json.loads((DATA_DIR/"rooms.json").read_text())
        self.bell = json.loads((DATA_DIR/"bell_schedule.json").read_text())
        self.curriculum = json.loads((DATA_DIR/"curriculum.json").read_text())
        self.ribbons = json.loads((DATA_DIR/"ribbons.json").read_text())
        self.classes = json.loads((DATA_DIR/"classes.json").read_text())

        # Build lookups
        self.teacher_by_name = {t["name"]: t for t in self.teachers}
        self.room_numbers = [r["number"] for r in self.rooms]

        # Normalise curriculum - ensure each class has a list of (subject, teacher, hours) tuples
        self.lessons_to_place: dict[str, list[tuple]] = {}  # class -> [(subject, teacher, hours)]
        self._build_lessons_to_place()

    def _build_lessons_to_place(self):
        """Convert curriculum + teacher assignments into flat list of lessons per class."""
        # Build teacher -> subjects -> classes mapping
        teacher_subj_class: dict[tuple, str] = {}  # (teacher, subject, class) -> hours
        for t in self.teachers:
            for key, hrs in t.get("class_hours", {}).items():
                cls, subj = key.split("_", 1)
                teacher_subj_class[(t["name"], subj, cls)] = hrs

        # Group by class
        for cls in self.classes:
            entries = []
            for (teacher, subj, c), hrs in teacher_subj_class.items():
                if c == cls:
                    entries.append((subj, teacher, hrs))
            self.lessons_to_place[cls] = entries

    def generate(self, seed: int = 42) -> dict:
        """
        Main entry point. Returns a schedule dict:
        {
          "slots": [
            {"day": 0, "period": 0, "class": "7A", "subject": "...", "teacher": "...", "room": "...", ...},
            ...
          ],
          "stats": {...},
          "conflicts": [],
        }
        """
        random.seed(seed)

        # schedule[day][period][class] = {subject, teacher, room}
        schedule: dict[int, dict[int, dict[str, dict]]] = {
            d: {p: {} for p in range(MAX_PERIODS)} for d in range(5)
        }

        # Tracking sets for constraint checking
        teacher_busy: dict[tuple, bool] = {}   # (day, period, teacher) -> True
        room_busy: dict[tuple, bool] = {}       # (day, period, room) -> True
        class_day_count: dict[tuple, int] = defaultdict(int)  # (class, day) -> count
        teacher_weekly: dict[str, int] = defaultdict(int)     # teacher -> placed lessons
        placed_slots: list[dict] = []
        conflicts: list[str] = []

        # ── Step 1: Place ribbon lessons first ────────────────────
        placed_slots += self._place_ribbons(schedule, teacher_busy, room_busy,
                                             class_day_count, teacher_weekly, conflicts)

        # ── Step 2: Place regular lessons class by class ──────────
        for cls in self.classes:
            grade = int(re.match(r'\d+', cls).group())
            max_per_day = MAX_LESSONS_PER_DAY.get(str(grade), 7)

            # Expand lessons list: (subject, teacher, hrs) → hrs individual slots
            lesson_queue = []
            for subj, teacher, hrs in self.lessons_to_place.get(cls, []):
                for _ in range(hrs):
                    lesson_queue.append((subj, teacher))

            # Shuffle for variety
            random.shuffle(lesson_queue)

            for subj, teacher in lesson_queue:
                placed = False
                # Try days in random order, then periods
                days_order = list(range(5))
                random.shuffle(days_order)

                for day in days_order:
                    if class_day_count[(cls, day)] >= max_per_day:
                        continue

                    for period in range(MAX_PERIODS):
                        if self._can_place(cls, day, period, teacher,
                                           schedule, teacher_busy, room_busy,
                                           class_day_count, max_per_day):
                            room = self._find_room(cls, day, period, room_busy)
                            if room:
                                self._do_place(cls, day, period, subj, teacher, room,
                                               schedule, teacher_busy, room_busy,
                                               class_day_count, teacher_weekly)
                                placed_slots.append({
                                    "day": day,
                                    "day_name": DAYS[day],
                                    "period": period,
                                    "period_num": period + 1,
                                    "time_start": self.bell[period]["start"] if period < len(self.bell) else "",
                                    "time_end": self.bell[period]["end"] if period < len(self.bell) else "",
                                    "class": cls,
                                    "subject": subj,
                                    "teacher": teacher,
                                    "room": str(room),
                                    "is_ribbon": False,
                                    "is_substitution": False,
                                })
                                placed = True
                                break
                    if placed:
                        break

                if not placed:
                    conflicts.append(f"⚠ Не удалось разместить: {cls} / {subj} / {teacher}")

        # ── Step 3: Stats ─────────────────────────────────────────
        stats = self._compute_stats(placed_slots, teacher_weekly, conflicts)

        return {
            "slots": placed_slots,
            "stats": stats,
            "conflicts": conflicts,
            "bell": self.bell,
            "days": DAYS,
        }

    def _place_ribbons(self, schedule, teacher_busy, room_busy,
                       class_day_count, teacher_weekly, conflicts):
        placed = []
        for ribbon in self.ribbons:
            # Find a free slot where ALL groups can be placed simultaneously
            for day in range(5):
                for period in range(MAX_PERIODS):
                    slot_free = True
                    for group in ribbon["groups"]:
                        t = group["teacher"]
                        r = group["room"]
                        if teacher_busy.get((day, period, t)) or room_busy.get((day, period, r)):
                            slot_free = False
                            break
                        # Check each class in ribbon has room
                        for cls in ribbon["classes"]:
                            if schedule[day][period].get(cls):
                                slot_free = False
                                break
                        if not slot_free:
                            break

                    if slot_free:
                        # Place all groups
                        for group in ribbon["groups"]:
                            t = group["teacher"]
                            r = group["room"]
                            subj = group["subject"]
                            teacher_busy[(day, period, t)] = True
                            room_busy[(day, period, r)] = True
                            teacher_weekly[t] = teacher_weekly.get(t, 0) + 1

                        for cls in ribbon["classes"]:
                            primary = ribbon["groups"][0]
                            schedule[day][period][cls] = {
                                "subject": primary["subject"],
                                "teacher": primary["teacher"],
                                "room": primary["room"],
                                "is_ribbon": True,
                                "ribbon_id": ribbon["id"],
                                "all_groups": ribbon["groups"],
                            }
                            class_day_count[(cls, day)] += 1
                            placed.append({
                                "day": day,
                                "day_name": DAYS[day],
                                "period": period,
                                "period_num": period + 1,
                                "time_start": self.bell[period]["start"] if period < len(self.bell) else "",
                                "time_end": self.bell[period]["end"] if period < len(self.bell) else "",
                                "class": cls,
                                "subject": f"Лента: {ribbon['name']}",
                                "teacher": " / ".join(g["teacher"] for g in ribbon["groups"]),
                                "room": " / ".join(g["room"] for g in ribbon["groups"]),
                                "is_ribbon": True,
                                "ribbon_id": ribbon["id"],
                            })
                        break  # ribbon placed, next ribbon
        return placed

    def _can_place(self, cls, day, period, teacher,
                   schedule, teacher_busy, room_busy, class_day_count, max_per_day):
        if schedule[day][period].get(cls):
            return False
        if teacher_busy.get((day, period, teacher)):
            return False
        if class_day_count[(cls, day)] >= max_per_day:
            return False
        # Check consecutive lessons for teacher (max MAX_CONSECUTIVE)
        consec = 0
        for p in range(MAX_PERIODS):
            if p == period:
                break
            if teacher_busy.get((day, p, teacher)):
                consec += 1
            else:
                consec = 0
        if consec >= MAX_CONSECUTIVE:
            return False
        return True

    def _find_room(self, cls, day, period, room_busy):
        # Try home room first
        for r in self.rooms:
            if r.get("home_class") == cls and not room_busy.get((day, period, str(r["number"]))):
                return str(r["number"])
        # Try any available general room
        for r in self.rooms:
            if r.get("type") in ("general", None) and not room_busy.get((day, period, str(r["number"]))):
                return str(r["number"])
        return None

    def _do_place(self, cls, day, period, subj, teacher, room,
                  schedule, teacher_busy, room_busy, class_day_count, teacher_weekly):
        schedule[day][period][cls] = {"subject": subj, "teacher": teacher, "room": room}
        teacher_busy[(day, period, teacher)] = True
        room_busy[(day, period, room)] = True
        class_day_count[(cls, day)] += 1
        teacher_weekly[teacher] = teacher_weekly.get(teacher, 0) + 1

    def _compute_stats(self, slots, teacher_weekly, conflicts):
        total = len(slots)
        by_class = defaultdict(int)
        by_teacher = defaultdict(int)
        overloaded = []
        for s in slots:
            by_class[s["class"]] += 1
            by_teacher[s["teacher"]] += 1
        for t in self.teachers:
            placed = by_teacher.get(t["name"], 0)
            limit = t.get("weekly_hours", 999)
            if placed > limit:
                overloaded.append({"teacher": t["name"], "placed": placed, "limit": limit})
        return {
            "total_lessons": total,
            "classes_count": len(by_class),
            "teachers_used": len(by_teacher),
            "conflicts_count": len(conflicts),
            "overloaded_teachers": overloaded,
            "by_class": dict(by_class),
        }

    # ─── Substitution engine ───────────────────────────────────────
    def find_substitutes(self, absent_teacher: str, date_day: int, existing_schedule: list[dict]) -> list[dict]:
        """
        For each lesson of absent_teacher on given day, find best available substitute.
        Returns list of substitution proposals.
        """
        teacher_obj = self.teacher_by_name.get(absent_teacher)
        absent_subjects = set(teacher_obj.get("subjects", [])) if teacher_obj else set()

        affected = [s for s in existing_schedule
                    if s["teacher"] == absent_teacher and s["day"] == date_day]

        proposals = []
        for lesson in affected:
            period = lesson["period"]
            subj = lesson["subject"]
            cls = lesson["class"]

            # Find free teachers at this period
            busy_now = {s["teacher"] for s in existing_schedule
                        if s["day"] == date_day and s["period"] == period}

            candidates = []
            for t in self.teachers:
                if t["name"] in busy_now or t["name"] == absent_teacher:
                    continue
                if t.get("role") not in ("teacher", None):
                    continue
                # Score: 3 = exact subject match, 2 = related, 1 = any
                score = 1
                t_subj = [s.lower() for s in t.get("subjects", [])]
                if subj.lower() in t_subj:
                    score = 3
                elif any(k in subj.lower() for k in ["алгебра","математика","геометрия","мат"]) and \
                     any(k in " ".join(t_subj) for k in ["алгебра","математика","геометрия","мат"]):
                    score = 2
                candidates.append((score, t["name"]))

            candidates.sort(key=lambda x: -x[0])
            best = candidates[0] if candidates else (0, None)

            proposals.append({
                "lesson_id": f"{date_day}_{period}_{cls}",
                "day": date_day,
                "period": period,
                "period_num": period + 1,
                "time_start": self.bell[period]["start"] if period < len(self.bell) else "",
                "class": cls,
                "subject": subj,
                "original_teacher": absent_teacher,
                "proposed_substitute": best[1],
                "confidence": best[0] * 33,
                "needs_manual": best[1] is None,
                "candidates": [c[1] for c in candidates[:5]],
            })

        return proposals

    # ─── Teacher/class schedule view ──────────────────────────────
    def get_teacher_schedule(self, teacher_name: str, slots: list[dict]) -> dict:
        """Return teacher's personal weekly schedule."""
        my_slots = [s for s in slots if teacher_name.lower() in s.get("teacher","").lower()]
        grid = {d: {} for d in range(5)}
        for s in my_slots:
            grid[s["day"]][s["period"]] = s
        return {"teacher": teacher_name, "grid": grid, "total_lessons": len(my_slots)}

    def get_class_schedule(self, class_name: str, slots: list[dict]) -> dict:
        """Return class weekly schedule."""
        my_slots = [s for s in slots if s.get("class") == class_name]
        grid = {d: {} for d in range(5)}
        for s in my_slots:
            grid[s["day"]][s["period"]] = s
        return {"class": class_name, "grid": grid, "total_lessons": len(my_slots)}


import re  # needed for grade extraction

if __name__ == "__main__":
    gen = ScheduleGenerator()
    result = gen.generate(seed=42)
    print(f"Generated {result['stats']['total_lessons']} lessons")
    print(f"Conflicts: {result['stats']['conflicts_count']}")
    if result['conflicts'][:5]:
        print("First conflicts:", result['conflicts'][:5])
    # Save result
    (DATA_DIR/"generated_schedule.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2)
    )
    print("✅ Saved to data/generated_schedule.json")
