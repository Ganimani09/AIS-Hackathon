from fastapi import APIRouter, Request
from database import get_db_connection
from guard import execute_or_queue
from ortools.sat.python import cp_model
import json

router = APIRouter(prefix="/api/substitution", tags=["Substitution"])

# OR-Tools constraint satisfaction solver explicitly for Hackathon Stack
def solve_substitution(absent_teacher: str, teachers: list) -> dict:
    model = cp_model.CpModel()
    
    # Example heuristic algorithm logic mapping to Math model
    # X_i is boolean: 1 if teacher i is selected, else 0
    teacher_vars = {}
    for t in teachers:
        if t["name"] == absent_teacher: continue
        teacher_vars[t["id"]] = model.NewBoolVar(f"t_{t['id']}")
    
    if not teacher_vars:
        return {"suggested_teacher_id": None, "reason": "No available teachers mapped."}
        
    # Constraint 1: Exactly 1 substitute picked
    model.AddExactlyOne(teacher_vars.values())
    
    # Mocking hours per teacher logic
    # Objective: Minimize load for the picked teacher (load balancing)
    # Using 'weekly_hours' from our db extract as the weight
    obj_terms = []
    for t in teachers:
        if t["id"] in teacher_vars:
            obj_terms.append(teacher_vars[t["id"]] * t.get("weekly_hours", 20))
            
    model.Minimize(sum(obj_terms))
    
    solver = cp_model.CpSolver()
    status = solver.Solve(model)
    
    if status == cp_model.OPTIMAL or status == cp_model.FEASIBLE:
        selected_id = next(t_id for t_id, var in teacher_vars.items() if solver.BooleanValue(var))
        selected_name = next(t["name"] for t in teachers if t["id"] == selected_id)
        return {
            "suggested_teacher_id": selected_id, 
            "suggested_teacher_name": selected_name,
            "reason": "Math Optimization via Google OR-Tools selected the candidate with the lowest current workload."
        }
        
    return {"suggested_teacher_id": None, "reason": "OR-Tools Solver could not find optimal assignment without breaking constraints."}


@router.post("/teacher-absent")
async def process_teacher_absence(request: Request):
    data = await request.json()
    absent_teacher = data.get("teacher_name")
    
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id, name, subjects, weekly_hours FROM teachers WHERE is_available = 1")
    available_teachers = [dict(r) for r in cursor.fetchall()]
    conn.close()
    
    # OR-Tools
    result = solve_substitution(absent_teacher, available_teachers)
    
    # L2 Queue
    guard_status = execute_or_queue("suggest_substitution", result)
    
    return {"success": True, "suggestion": result, "guard": guard_status}
