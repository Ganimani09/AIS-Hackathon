import os
import json
import logging
import requests
from fastapi import APIRouter, Request, UploadFile, File
import openai
from services.gemini_service import parse_voice_task
from guard import execute_or_queue
from database import get_db_connection

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/tasks", tags=["Tasks"])

# Initialize OpenAI client for Whisper
client = openai.OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

@router.get("")
def get_tasks():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM tasks")
    rows = cursor.fetchall()
    conn.close()
    return {"tasks": [dict(r) for r in rows]}

@router.post("/voice-parse")
async def parse_voice(request: Request):
    data = await request.json()
    transcript = data.get("transcript", "")
    tasks_list = await parse_voice_task(transcript)
    
    conn = get_db_connection()
    cursor = conn.cursor()
    saved_tasks = []
    for task in tasks_list:
        guard_status = execute_or_queue("create_task", task)
        if guard_status["status"] == "executed":
            cursor.execute(
                "INSERT INTO tasks (title, description, status) VALUES (?, ?, 'new')",
                (task.get("title", "New Task"), task.get("description", ""))
            )
            saved_tasks.append(task)
    conn.commit()
    conn.close()
    return {"success": True, "created_tasks": saved_tasks}

@router.post("/whisper-supabase")
async def whisper_supabase(request: Request):
    data = await request.json()
    audio_url = data.get("url") # Link from Supabase Storage
    
    if not audio_url:
        return {"success": False, "error": "No URL provided"}

    # 1. Download file content from Supabase
    temp_filename = "temp_voice.webm"
    try:
        response = requests.get(audio_url)
        with open(temp_filename, "wb") as f:
            f.write(response.content)

        # 2. Transcribe using Whisper
        audio_file = open(temp_filename, "rb")
        transcript = client.audio.transcriptions.create(
            model="whisper-1", 
            file=audio_file
        ).text
        audio_file.close()

        # 3. Parse tasks
        tasks_list = await parse_voice_task(transcript)
        
        conn = get_db_connection()
        cursor = conn.cursor()
        saved_tasks = []
        for task in tasks_list:
            guard_status = execute_or_queue("create_task", task)
            if guard_status["status"] == "executed":
                cursor.execute(
                    "INSERT INTO tasks (title, description, status) VALUES (?, ?, 'new')",
                    (task.get("title", "New Task"), task.get("description", ""))
                )
                saved_tasks.append(task)
        conn.commit()
        conn.close()

        return {"success": True, "transcript": transcript, "created_tasks": saved_tasks}
    except Exception as e:
        logger.error(f"Whisper Supabase error: {e}")
        return {"success": False, "error": str(e)}
    finally:
        if os.path.exists(temp_filename):
            os.remove(temp_filename)
