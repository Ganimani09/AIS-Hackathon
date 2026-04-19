from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from apscheduler.schedulers.asyncio import AsyncIOScheduler
import logging
from contextlib import asynccontextmanager
from database import init_db, get_db_connection

# Import Routers
from routers import attendance, schedule, substitution, tasks, incidents, rag, whatsapp

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Scheduler Setup
scheduler = AsyncIOScheduler()

async def job_wait_for_attendance():
    logger.info("07:55 - AI Agent: Waiting for attendance reports from teachers...")

async def job_cafeteria_report():
    logger.info("09:00 - AI Agent: Sending final attendance report to cafeteria...")

async def job_reset_availability():
    logger.info("00:00 - AI Agent: Resetting all teachers is_available flag...")
    conn = get_db_connection()
    conn.execute("UPDATE teachers SET is_available = 1")
    conn.commit()
    conn.close()

# Startup and Shutdown Events
@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    
    # Configure and start APScheduler
    scheduler.add_job(job_wait_for_attendance, 'cron', hour=7, minute=55)
    scheduler.add_job(job_cafeteria_report, 'cron', hour=9, minute=0)
    scheduler.add_job(job_reset_availability, 'cron', hour=0, minute=0)
    scheduler.start()
    logger.info("Scheduler started successfully.")
    
    yield
    scheduler.shutdown()

app = FastAPI(title="AI-Zavuch Dashboard API", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
def read_root():
    return {"status": "AI-Zavuch Backend Running (Routers Modularized)"}

@app.get("/api/approval/pending")
def api_get_pending_approvals():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM approval_queue WHERE status = 'pending'")
    rows = cursor.fetchall()
    conn.close()
    return {"pending": [dict(r) for r in rows]}

# Include all the domain routers
app.include_router(attendance.router)
app.include_router(schedule.router)
app.include_router(substitution.router)
app.include_router(tasks.router)
app.include_router(incidents.router)
app.include_router(rag.router)
app.include_router(whatsapp.router)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
