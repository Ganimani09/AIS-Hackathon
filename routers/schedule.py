from fastapi import APIRouter, HTTPException, Request
from database import get_db_connection
from ortools.sat.python import cp_model
import random

router = APIRouter(prefix="/api/schedule", tags=["Schedule"])

@router.post("/move")
async def move_lesson(request: Request):
    data = await request.json()
    lesson_id = data.get("id")
    # Mapping for frontend days to DB days if needed
    day_map = {
        "Дүйсенбі": "Mon", "Сейсенбі": "Tue", "Сәрсенбі": "Wed", 
        "Бейсенбі": "Thu", "Жұма": "Fri"
    }
    
    raw_day = data.get("day")
    new_day = day_map.get(raw_day, raw_day) 
    new_slot = data.get("period")
    
    if not all([lesson_id, new_day, new_slot]):
        raise HTTPException(status_code=400, detail="Missing required parameters (id, day, period)")

    conn = get_db_connection()
    cursor = conn.cursor()
    
    # 1. Fetch the lesson being moved
    cursor.execute("SELECT * FROM schedule WHERE id = ?", (lesson_id,))
    lesson = cursor.fetchone()
    if not lesson:
        conn.close()
        raise HTTPException(status_code=404, detail="Lesson not found")
    
    lesson = dict(lesson)
    teacher_id = lesson['teacher_id']
    class_name = lesson['class_name']

    # 2. Check for conflicts in the target slot
    # Conflict A: Teacher is busy in another class at that time
    cursor.execute("""
        SELECT * FROM schedule 
        WHERE day_of_week = ? AND lesson_number = ? AND teacher_id = ? AND id != ?
    """, (new_day, new_slot, teacher_id, lesson_id))
    if cursor.fetchone():
        conn.close()
        raise HTTPException(status_code=400, detail="Конфликт: Учитель уже занят в это время!")

    # Conflict B: Class already has another lesson at that time
    cursor.execute("""
        SELECT * FROM schedule 
        WHERE day_of_week = ? AND lesson_number = ? AND class_name = ? AND id != ?
    """, (new_day, new_slot, class_name, lesson_id))
    if cursor.fetchone():
        conn.close()
        raise HTTPException(status_code=400, detail="Конфликт: У этого класса уже есть урок в это время!")

    # 3. Perform the move
    cursor.execute("""
        UPDATE schedule 
        SET day_of_week = ?, lesson_number = ? 
        WHERE id = ?
    """, (new_day, new_slot, lesson_id))
    
    conn.commit()
    conn.close()
    return {"success": True, "message": "Урок успешно перенесен"}

@router.get("/today")
def get_today_schedule():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT s.*, t.name as teacher_name, t.subjects 
        FROM schedule s
        LEFT JOIN teachers t ON s.teacher_id = t.id
        WHERE s.day_of_week = 'Mon'  -- In demo, we default to Mon for 'Today'
    """)
    rows = cursor.fetchall()
    conn.close()
    return {"data": [dict(r) for r in rows]}

@router.get("/weekly")
def get_weekly_schedule():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT s.*, t.name as teacher_name, t.subjects 
        FROM schedule s
        LEFT JOIN teachers t ON s.teacher_id = t.id
        ORDER BY s.day_of_week, s.lesson_number
    """)
    rows = cursor.fetchall()
    conn.close()
    return {"data": [dict(r) for r in rows]}

@router.post("/generate")
async def generate_schedule():
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # 1. Fetch Teachers and their metadata
    cursor.execute("SELECT id, name, subjects, weekly_hours FROM teachers WHERE is_available = 1")
    teachers = [dict(r) for r in cursor.fetchall()]
    
    if not teachers:
        raise HTTPException(status_code=400, detail="No available teachers found in database.")

    # 2. Define School Parameters
    classes = ["1A", "2A", "3A", "4A", "5A", "6A", "7A", "8A"] # Limited set for demo speed
    days = ["Mon", "Tue", "Wed", "Thu", "Fri"]
    slots = [1, 2, 3, 4, 5, 6]
    
    model = cp_model.CpModel()
    
    # x[class, day, slot, teacher]
    x = {}
    for c in classes:
        for d in days:
            for s in slots:
                for t in teachers:
                    x[c, d, s, t['id']] = model.NewBoolVar(f'c{c}_d{d}_s{s}_t{t["id"]}')

    # --- Constraints ---

    # Constraint 1: Every class must have a teacher assigned for every slot
    for c in classes:
        for d in days:
            for s in slots:
                model.AddExactlyOne(x[c, d, s, t['id']] for t in teachers)

    # Constraint 2: A teacher can be in at most one class at a time
    for t in teachers:
        for d in days:
            for s in slots:
                model.AddAtMostOne(x[c, d, s, t['id']] for c in classes)

    # Constraint 3: Teacher weekly hours (simplified: 1 slot = 1 hour)
    for t in teachers:
        model.Add(
            sum(x[c, d, s, t['id']] for c in classes for d in days for s in slots) 
            <= t.get('weekly_hours', 20)
        )

    # --- Solver ---
    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = 10.0
    status = solver.Solve(model)

    if status == cp_model.OPTIMAL or status == cp_model.FEASIBLE:
        # 3. Clear existing schedule
        cursor.execute("DELETE FROM schedule")
        
        # 4. Insert new schedule
        new_records = []
        for c in classes:
            for d in days:
                for s in slots:
                    for t in teachers:
                        if solver.Value(x[c, d, s, t['id']]):
                            # Pick a random subject from teacher's list for variety
                            subjects = t['subjects'].split(',') if t['subjects'] else ["Урок"]
                            subject = random.choice(subjects).strip()
                            
                            cursor.execute("""
                                INSERT INTO schedule (class_name, day_of_week, lesson_number, subject, teacher_id)
                                VALUES (?, ?, ?, ?, ?)
                            """, (c, d, s, subject, t['id']))
        
        conn.commit()
        conn.close()
        return {"success": True, "message": "Расписание на неделю успешно сгенерировано!"}
    else:
        conn.close()
        return {"success": False, "message": "Не удалось сгенерировать расписание без конфликтов. Проверьте нагрузку учителей."}
