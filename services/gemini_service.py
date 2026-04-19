import os
import json
import logging
import asyncio
from dotenv import load_dotenv

load_dotenv()
logger = logging.getLogger(__name__)

# Fallbacks
OFFLINE_FALLBACKS = {
    "attendance": {"present": 25, "absent": 2, "notes": "offline mode parse"},
    "incident": {"urgency": "medium", "description": "Offline mode summary", "responsible": "Admin"},
    "task": [{"title": "Offline Task", "description": "Generated in offline mode", "assignee": "Teacher"}],
    "substitution": {"suggested_teacher_id": 1, "reason": "Offline matched"}
}

# Langchain ChatGroq
try:
    from langchain_groq import ChatGroq
    from langchain_core.prompts import ChatPromptTemplate
    LLM_API_KEY = os.getenv("GROQ_API_KEY") 
    # Using Llama 3 70B for high quality orchestration
    llm = ChatGroq(model_name="llama-3.3-70b-versatile", groq_api_key=LLM_API_KEY) if LLM_API_KEY else None
except ImportError:
    llm = None
    logger.warning("langchain-groq not installed.")

async def call_langchain_agent(prompt: str, system: str, agent_type: str) -> str:
    if os.getenv("FORCE_FALLBACK") == "true" or not llm:
        return json.dumps(OFFLINE_FALLBACKS.get(agent_type, {}))
        
    try:
        chat_prompt = ChatPromptTemplate.from_messages([
            ("system", system),
            ("user", "{input}")
        ])
        chain = chat_prompt | llm
        response = await asyncio.to_thread(chain.invoke, {"input": prompt})
        res = response.content
        res = res.replace("```json", "").replace("```", "").strip()
        return res
    except Exception as e:
        logger.error(f"Groq failed: {e}")
        return json.dumps(OFFLINE_FALLBACKS.get(agent_type, {}))


async def parse_attendance(text: str) -> dict:
    prompt = f"Parse this attendance report into JSON with keys: present, absent, notes. Text: {text}"
    sys_prompt = "You are an AI parsing school attendance. Output EXCLUSIVELY valid JSON."
    res = await call_langchain_agent(prompt, sys_prompt, "attendance")
    try: return json.loads(res)
    except: return OFFLINE_FALLBACKS["attendance"]

async def analyze_incident(text: str) -> dict:
    prompt = f"""Классифицируй инцидент: "{text}"
    Верни JSON с полями:
    - description: краткое описание на русском
    - urgency: low|medium|high
    - assigned_role: worker|zavhoz|teacher|psychologist (кто должен этим заняться)
    """
    sys_prompt = "You are an AI classifying school incidents. Output EXCLUSIVELY valid JSON."
    res = await call_langchain_agent(prompt, sys_prompt, "incident")
    try: return json.loads(res)
    except: return OFFLINE_FALLBACKS["incident"]

async def parse_voice_task(text: str) -> list:
    prompt = f"Extract a list of tasks from transcript. Return JSON list of objects with title, description. Text: {text}"
    sys_prompt = "You are an AI parsing voice strings. Output EXCLUSIVELY a JSON list."
    res = await call_langchain_agent(prompt, sys_prompt, "task")
    try: return json.loads(res)
    except: return OFFLINE_FALLBACKS["task"]

async def suggest_substitution(absent_teacher: str, available_teachers: list) -> dict:
    prompt = f"Teacher {absent_teacher} is absent. Find substitute from {available_teachers}. Return JSON with suggested_teacher_id and reason."
    sys_prompt = "You are an AI scheduling agent. Output EXCLUSIVELY valid JSON."
    res = await call_langchain_agent(prompt, sys_prompt, "substitution")
    try: return json.loads(res)
    except: return OFFLINE_FALLBACKS["substitution"]
