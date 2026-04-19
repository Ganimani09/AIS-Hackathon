"""
routers/whatsapp.py — AI-Завуч WhatsApp Message Handler

Принимает сообщения от whatsapp_bridge.js, классифицирует через Groq Llama,
маршрутизирует в attendance / incidents / substitution / rag роутеры.
"""

from fastapi import APIRouter
from pydantic import BaseModel
from datetime import datetime
import json
import os
from pathlib import Path

import httpx
from groq import Groq

router = APIRouter(prefix="/api/whatsapp", tags=["WhatsApp"])

# ─── Рабочие часы агента ──────────────────────────────────────────────────
AGENT_START = 6   # 06:00
AGENT_END   = 21  # 21:00

# ─── Схема входящего сообщения ────────────────────────────────────────────
class WaMessage(BaseModel):
    text: str
    sender: str
    chat_name: str
    timestamp: str
    message_id: str


# ─── Основной эндпоинт ────────────────────────────────────────────────────
@router.post("/message")
async def handle_message(msg: WaMessage):
    """
    Получает сообщение из WhatsApp группы, классифицирует и маршрутизирует.
    Возвращает: { action, reply, intent }
    """
    hour = datetime.now().hour
    if not (AGENT_START <= hour < AGENT_END):
        return {"action": "dormant", "reply": None, "intent": "dormant"}

    # 1. Роль отправителя
    sender_role = await resolve_sender_role(msg.sender)

    # 2. Классификация через Groq Llama
    classification = await classify_message(msg.text, sender_role)
    intent = classification.get("intent", "unclassified")

    action: str | None = None
    reply: str | None = None

    # 3. Маршрутизация по намерению
    if intent == "attendance":
        action = await handle_attendance(msg, classification)
        reply = None  # Тихое подтверждение — не спамим в чат

    elif intent == "incident":
        action = await handle_incident(msg, classification)
        reply = "✅ Понял, создал задачу для завхоза"

    elif intent == "substitution_request":
        action = await handle_substitution(msg, classification)
        reply = "✅ Ищу замену, сообщу директору"

    elif intent == "question":
        reply = await handle_rag_question(msg.text)
        action = "rag_answered"

    else:
        # Неклассифицированное → показываем директору на дашборде
        action = "unclassified_alert"
        reply = None

    # 4. Логируем событие
    await log_event(msg, intent, action)

    return {"action": action, "reply": reply, "intent": intent}


# ─── Статус бриджа ────────────────────────────────────────────────────────
@router.get("/status")
async def whatsapp_status():
    """Быстрая проверка что роутер живой (для ping из bridge.js)."""
    return {"status": "ok", "service": "whatsapp-handler"}


# ─── Классификация ────────────────────────────────────────────────────────
async def classify_message(text: str, sender_role: str) -> dict:
    """Groq Llama классифицирует намерение сообщения."""

    fallback = {
        "intent": "unclassified",
        "confidence": 0.0,
        "extracted": {},
        "fallback": True,
    }

    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        print("⚠️  GROQ_API_KEY не задан — возвращаем fallback")
        return fallback

    prompt = f"""Ты AI-ассистент школьного директора. Классифицируй сообщение учителя.

Отправитель (роль): {sender_role}
Сообщение: "{text}"

Ответь ТОЛЬКО валидным JSON (без markdown, без пояснений):
{{
  "intent": "attendance | incident | substitution_request | question | unclassified",
  "confidence": 0.0,
  "extracted": {{}}
}}

Правила:
- attendance: учитель сообщает количество детей ("7А — 25 детей, 2 болеют")
  extracted: {{"class": "7А", "present": 25, "absent": 2}}
- incident: поломка / происшествие ("сломалась парта", "разбито окно")
  extracted: {{"description": "...", "location": "...", "urgency": "high|medium|low"}}
- substitution_request: учитель не может прийти ("я заболел", "не смогу выйти")
  extracted: {{"teacher_name": "...", "reason": "..."}}
- question: вопрос о расписании, правилах, приказах
- Если confidence < 0.7 → intent должен быть "unclassified"
"""

    try:
        groq_client = Groq(api_key=api_key)
        res = groq_client.chat.completions.create(
            model="llama-3.1-8b-instant",
            messages=[{"role": "user", "content": prompt}],
            max_tokens=250,
            temperature=0,
        )
        raw = res.choices[0].message.content.strip()
        # Убираем markdown-обёртку если Groq добавил
        raw = raw.replace("```json", "").replace("```", "").strip()
        return json.loads(raw)
    except json.JSONDecodeError as e:
        print(f"Groq JSON parse error: {e} | raw={raw!r}")
        return fallback
    except Exception as e:
        print(f"Groq error: {e}")
        return fallback


# ─── Обработчики по намерению ────────────────────────────────────────────
async def handle_attendance(msg: WaMessage, classification: dict) -> str:
    """Записываем явку через attendance роутер."""
    ext = classification.get("extracted", {})
    async with httpx.AsyncClient(timeout=5.0) as c:
        try:
            await c.post("http://localhost:8000/api/attendance/parse", json={
                "text": msg.text,
                "class_name": ext.get("class", "?"),
                "reporter": msg.sender,
            })
        except Exception as e:
            print(f"attendance forward error: {e}")
    return "attendance_logged"


async def handle_incident(msg: WaMessage, classification: dict) -> str:
    """Создаём инцидент через incidents роутер."""
    async with httpx.AsyncClient(timeout=5.0) as c:
        try:
            await c.post("http://localhost:8000/api/incidents/detect", json={
                "text": msg.text,
                "reported_by": msg.sender,
            })
        except Exception as e:
            print(f"incident forward error: {e}")
    return "incident_created"


async def handle_substitution(msg: WaMessage, classification: dict) -> str:
    """Учитель заболел — запускаем поиск замены."""
    ext = classification.get("extracted", {})
    async with httpx.AsyncClient(timeout=5.0) as c:
        try:
            await c.post("http://localhost:8000/api/substitution/teacher-absent", json={
                "teacher_name": ext.get("teacher_name", msg.sender),
                "reason": ext.get("reason", "болезнь"),
            })
        except Exception as e:
            print(f"substitution forward error: {e}")
    return "substitution_search_started"


async def handle_rag_question(text: str) -> str:
    """Задаём вопрос RAG-системе и возвращаем ответ в чат."""
    async with httpx.AsyncClient(timeout=15.0) as c:
        try:
            res = await c.post("http://localhost:8000/api/rag/ask", json={"question": text})
            data = res.json()
            return data.get("data", {}).get("answer", "Не удалось найти ответ в базе приказов.")
        except Exception as e:
            print(f"RAG forward error: {e}")
            return "⚠️ RAG-сервис временно недоступен."


# ─── Вспомогательные функции ─────────────────────────────────────────────
async def resolve_sender_role(sender_name: str) -> str:
    """Проверяем по data/teachers.json — есть ли такой учитель."""
    try:
        teachers_path = Path("data/teachers.json")
        if teachers_path.exists():
            teachers = json.loads(teachers_path.read_text(encoding="utf-8"))
            for t in teachers:
                if sender_name.lower() in t.get("name", "").lower():
                    return t.get("role", "teacher")
    except Exception:
        pass
    return "unknown"


async def log_event(msg: WaMessage, intent: str, action: str | None):
    """TODO: INSERT INTO event_log — пока пишем в stdout."""
    print(
        f"[LOG] {msg.timestamp} | sender={msg.sender} | "
        f"intent={intent} | action={action} | chat={msg.chat_name}"
    )
