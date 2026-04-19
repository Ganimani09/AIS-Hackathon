import os
import json
import logging
from sqlalchemy import create_engine, Column, Integer, String, Boolean, Text, ForeignKey, TIMESTAMP, func, text
from sqlalchemy.orm import declarative_base, sessionmaker, relationship
from pgvector.sqlalchemy import Vector
from dotenv import load_dotenv

load_dotenv()
logger = logging.getLogger(__name__)

# Global variables that can be reassigned during fallback
DATABASE_URL = os.getenv("DATABASE_URL", "")
engine = None
SessionLocal = None
Base = declarative_base()

# --- Models ---

class Teacher(Base):
    __tablename__ = "teachers"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    telegram_id = Column(String)
    subjects = Column(String)
    weekly_hours = Column(Integer)
    is_available = Column(Boolean, default=True)
    role = Column(String, default="teacher") # teacher, zavhoz, worker, psychologist

class Schedule(Base):
    __tablename__ = "schedule"
    id = Column(Integer, primary_key=True, index=True)
    class_name = Column(String)
    day_of_week = Column(String)
    lesson_number = Column(Integer)
    subject = Column(String)
    teacher_id = Column(Integer, ForeignKey("teachers.id"))
    room = Column(String)
    is_substituted = Column(Boolean, default=False)

class Attendance(Base):
    __tablename__ = "attendance"
    id = Column(Integer, primary_key=True, index=True)
    date = Column(String)
    class_name = Column(String)
    total_students = Column(Integer)
    present_students = Column(Integer)
    absent_students = Column(Integer)
    notes = Column(String)

class Incident(Base):
    __tablename__ = "incidents"
    id = Column(Integer, primary_key=True, index=True)
    description = Column(Text)
    urgency = Column(String) # low, medium, high
    status = Column(String, default="open") # open, in_progress, resolved
    detected_at = Column(TIMESTAMP, server_default=func.now())
    assigned_to = Column(Integer, ForeignKey("teachers.id"), nullable=True)

class Task(Base):
    __tablename__ = "tasks"
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String)
    description = Column(Text)
    status = Column(String, default="new") # new, in_progress, done
    role_required = Column(String) # teacher, zavhoz, worker
    created_at = Column(TIMESTAMP, server_default=func.now())
    assigned_to = Column(Integer, ForeignKey("teachers.id"), nullable=True)

class ApprovalItem(Base):
    __tablename__ = "approval_queue"
    id = Column(Integer, primary_key=True, index=True)
    action_type = Column(String)
    payload = Column(Text)
    status = Column(String, default="pending")
    created_at = Column(TIMESTAMP, server_default=func.now())

# --- Database Initialization with Fallback ---

def setup_database():
    global DATABASE_URL, engine, SessionLocal
    
    current_url = DATABASE_URL
    # Initial placeholder detection
    if not current_url or "your-project-id" in current_url or "your-password" in current_url:
        logger.warning("Supabase placeholders detected. Forcing SQLite fallback.")
        current_url = "sqlite:///./school.db"

    try:
        if current_url.startswith("postgresql"):
            logger.info(f"Attempting connection to Postgres: {current_url.split('@')[-1]}")
            temp_engine = create_engine(current_url, connect_timeout=5)
            # Test connection immediately
            with temp_engine.connect() as conn:
                conn.execute(text("SELECT 1"))
            engine = temp_engine
        else:
            engine = create_engine(current_url, connect_args={"check_same_thread": False})
        
        DATABASE_URL = current_url
        SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
        logger.info(f"Database engine initialized: {DATABASE_URL.split('://')[0]}")
        
    except Exception as e:
        logger.error(f"Failed to connect to primary DB ({current_url}): {e}")
        logger.warning("RECRITICAL FALLBACK: Using local SQLite for service stability.")
        DATABASE_URL = "sqlite:///./school.db"
        engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
        SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def get_db():
    if SessionLocal is None: setup_database()
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def get_db_connection():
    if engine is None: setup_database()
    import sqlite3
    if DATABASE_URL.startswith("sqlite"):
        conn = sqlite3.connect("school.db", check_same_thread=False)
        conn.row_factory = sqlite3.Row
        return conn
    else:
        # Fallback wrapper for raw SQL compatibility in Postgres
        class DummyCursor:
            def __init__(self, db):
                self.db = db
                self.res = []
            def execute(self, q, params=()):
                q_translated = q.replace('?', ':param')
                result = self.db.execute(text(q_translated), {"param": params} if params else {})
                if result.returns_rows:
                    self.res = [dict(r) for r in result.mappings().all()]
            def fetchall(self): return self.res
            @property
            def lastrowid(self): return 1

        class DummyConn:
            def __init__(self): self.db = SessionLocal()
            def cursor(self): return DummyCursor(self.db)
            def commit(self): self.db.commit()
            def close(self): self.db.close()
        return DummyConn()

def init_db():
    if engine is None: setup_database()
    if DATABASE_URL.startswith("postgresql"):
        try:
            with engine.connect() as conn:
                conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
                conn.commit()
        except:
            pass
    Base.metadata.create_all(bind=engine)

# Auto-setup on import
setup_database()

if __name__ == "__main__":
    init_db()
    print(f"Database successfully synced using: {DATABASE_URL}")
