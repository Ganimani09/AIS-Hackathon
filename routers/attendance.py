from fastapi import APIRouter, Request
from database import get_db_connection
from services.gemini_service import parse_attendance
from guard import execute_or_queue

router = APIRouter(prefix="/api/attendance", tags=["Attendance"])

@router.post("/parse")
async def parse_attendance_report(request: Request):
    data = await request.json()
    text = data.get("text", "")
    class_name = data.get("class_name", "Unknown")

    # Perceive & Reason
    result = await parse_attendance(text)
    
    # AgentGuard Check
    guard_status = execute_or_queue("parse_attendance", result)
    
    if guard_status["status"] == "executed":
        # Act
        conn = get_db_connection()
        conn.execute(
            """INSERT INTO attendance 
            (date, class_name, total_students, present_students, absent_students, notes) 
            VALUES (date('now'), ?, 0, ?, ?, ?)""",
            (class_name, result.get("present", 0), result.get("absent", 0), result.get("notes", ""))
        )
        conn.commit()
        conn.close()
        return {"success": True, "parsed": result, "guard": guard_status}
    
    return {"success": False, "guard": guard_status}

@router.get("/today")
def get_today_attendance():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM attendance WHERE date = date('now')")
    rows = cursor.fetchall()
    conn.close()
    return {"data": [dict(r) for r in rows]}
