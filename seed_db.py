import json
import sqlite3
from pathlib import Path
from database import get_db_connection

DATA_DIR = Path(r"c:\Users\ganib\Downloads\ganigani\data")

def seed_database():
    conn = get_db_connection()
    cursor = conn.cursor()

    # Clear existing tables (optional, but good for clean seed)
    cursor.execute("DELETE FROM attendance")
    cursor.execute("DELETE FROM schedule")
    cursor.execute("DELETE FROM tasks")
    cursor.execute("DELETE FROM incidents")
    cursor.execute("DELETE FROM approval_queue")
    cursor.execute("DELETE FROM event_log")
    cursor.execute("DELETE FROM action_log")
    cursor.execute("DELETE FROM teachers")
    
    # 1. Seed Teachers
    print("Seeding teachers...")
    with open(DATA_DIR / "teachers.json", "r", encoding="utf-8") as f:
        teachers = json.load(f)
        for t in teachers:
            # We enforce names are strings and subjects are serialized
            subjects_str = json.dumps(t.get("subjects", []), ensure_ascii=False)
            cursor.execute("""
                INSERT INTO teachers (id, name, subjects, weekly_hours, is_available)
                VALUES (?, ?, ?, ?, 1)
            """, (t["id"], t["name"], subjects_str, t.get("weekly_hours", 0)))
            
    # 2. Seed Mock Attendances (seed 8 явок as requested)
    print("Seeding mock attendances...")
    mock_attendances = [
        ("7A", 25, 23, 2, "2 болеют"),
        ("7B", 26, 26, 0, "Все на месте"),
        ("8A", 24, 21, 3, "Соревнования"),
        ("8B", 25, 25, 0, "Все на месте"),
        ("9A", 20, 19, 1, "Семейные обстоятельства"),
        ("10A", 22, 22, 0, "Все на месте"),
        ("11A", 21, 20, 1, "Причина неизвестна"),
        ("11B", 23, 23, 0, "Все на месте")
    ]
    for cls, tot, pres, abs_st, notes in mock_attendances:
        cursor.execute("""
            INSERT INTO attendance (date, class_name, total_students, present_students, absent_students, notes)
            VALUES (date('now'), ?, ?, ?, ?, ?)
        """, (cls, tot, pres, abs_st, notes))

    # 3. Seed basic mock schedule for 7A (for demo purposes)
    print("Seeding mock schedule...")
    mock_schedule = [
        ("7A", "Monday", 1, "Алгебра", 121),  # Байдирахманова
        ("7A", "Monday", 2, "Информатика", 102), # Курмангалиев
        ("7A", "Monday", 3, "Русский язык", 106) # Гореева
    ]
    # Check if these teachers exist first to avoid FK constraint errors if they didn't
    valid_ids = [t["id"] for t in teachers]
    for cls, day, num, subj, t_id in mock_schedule:
        if t_id in valid_ids:
            cursor.execute("""
                INSERT INTO schedule (class_name, day_of_week, lesson_number, subject, teacher_id)
                VALUES (?, ?, ?, ?, ?)
            """, (cls, day, num, subj, t_id))

    conn.commit()
    conn.close()
    print("✅ Database successfully seeded!")

if __name__ == "__main__":
    seed_database()
