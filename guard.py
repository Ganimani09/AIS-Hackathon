import sqlite3
import json
from database import get_db_connection

# Define Action Levels
class ActionLevel:
    L1_AUTO = "L1"
    L2_APPROVAL = "L2"
    L3_FORBIDDEN = "L3"

# Rules Engine defining the required level for different agent actions
ACTION_RULES = {
    "parse_attendance": ActionLevel.L1_AUTO,
    "detect_incident": ActionLevel.L1_AUTO,
    "suggest_substitution": ActionLevel.L2_APPROVAL,
    "create_task": ActionLevel.L1_AUTO,
    "modify_master_schedule": ActionLevel.L3_FORBIDDEN,
    "generate_legal_report": ActionLevel.L2_APPROVAL
}

def evaluate_action(action_type: str, payload: dict) -> str:
    """
    Evaluates what level of autonomy an action has.
    """
    # Hard constraints logic can go here (e.g. check if override hard constraints)
    if action_type == "suggest_substitution" and "exceed_max_load" in payload:
         if payload["exceed_max_load"]:
             return ActionLevel.L3_FORBIDDEN
             
    return ACTION_RULES.get(action_type, ActionLevel.L2_APPROVAL) # Default safe to L2


def execute_or_queue(action_type: str, payload: dict) -> dict:
    """
    Passes an action through the AgentGuard.
    """
    level = evaluate_action(action_type, payload)
    
    if level == ActionLevel.L1_AUTO:
        # Note: Actual execution would be routed to specific handlers here 
        # or executed immediately by the caller. We just return status for now.
        return {"status": "executed", "level": level, "action": action_type}
        
    elif level == ActionLevel.L2_APPROVAL:
        # Push to approval queue
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO approval_queue (action_type, payload, status, expires_at) VALUES (?, ?, 'pending', datetime('now', '+5 minutes'))",
            (action_type, json.dumps(payload))
        )
        queue_id = cursor.lastrowid
        conn.commit()
        conn.close()
        return {"status": "queued", "level": level, "queue_id": queue_id}
        
    elif level == ActionLevel.L3_FORBIDDEN:
        return {"status": "forbidden", "level": level, "reason": "Action breaks hard constraints or is forbidden"}
        
    return {"status": "error", "reason": "Unknown error in guard"}

