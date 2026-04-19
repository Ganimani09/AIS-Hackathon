from fastapi import APIRouter, Request
from database import get_db_connection
from services.gemini_service import analyze_incident
from guard import execute_or_queue

router = APIRouter(prefix="/api/incidents", tags=["Incidents"])

@router.post("/detect")
async def detect_incident(request: Request):
    data = await request.json()
    text = data.get("text", "")
    
    # NLP Classification
    result = await analyze_incident(text)
    
    guard_status = execute_or_queue("detect_incident", result)
    
    if guard_status["status"] == "executed":
        conn = get_db_connection()
        cursor = conn.cursor()
        
        role = result.get("assigned_role", "worker")
        # Find a staff member with this role
        cursor.execute("SELECT id FROM teachers WHERE role = ? LIMIT 1", (role,))
        staff = cursor.fetchone()
        staff_id = staff[0] if staff else None
        
        # 1. Log as Incident
        cursor.execute(
            """INSERT INTO incidents (description, urgency, status, detected_at, assigned_to) 
               VALUES (?, ?, 'open', datetime('now'), ?)""",
            (result.get("description", text), result.get("urgency", "medium"), staff_id)
        )
        
        # 2. Also create a Task for Kanban visibility
        cursor.execute(
            """INSERT INTO tasks (title, description, status, role_required, assigned_to) 
               VALUES (?, ?, 'new', ?, ?)""",
            (f"Инцидент: {result.get('urgency', 'medium')}", result.get("description", text), role, staff_id)
        )
        
        conn.commit()
        conn.close()
        return {"success": True, "incident": result, "assigned_to_id": staff_id, "guard": guard_status}
    
    return {"success": False, "guard": guard_status}
