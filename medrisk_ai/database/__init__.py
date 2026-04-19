"""
MedRisk AI — Database Engine & Session Management
Handles DB creation, sessions, and initial doctor roster seeding.
"""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from database.db_models import Base, Doctor
from config import DATABASE_URL, DEFAULT_DOCTORS, DATABASE_DIR

# Ensure database directory exists
DATABASE_DIR.mkdir(parents=True, exist_ok=True)

engine = create_engine(DATABASE_URL, echo=False, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def init_db():
    """Create all tables and seed default doctor roster if empty."""
    Base.metadata.create_all(bind=engine)
    session = SessionLocal()
    try:
        # Seed doctors if none exist
        if session.query(Doctor).count() == 0:
            print("[DB] Seeding default doctor roster...")
            for doc_data in DEFAULT_DOCTORS:
                doctor = Doctor(**doc_data)
                session.add(doctor)
            session.commit()
            print(f"[DB] Seeded {len(DEFAULT_DOCTORS)} doctors.")
        else:
            print(f"[DB] Doctor roster already exists ({session.query(Doctor).count()} doctors).")
    except Exception as e:
        session.rollback()
        print(f"[DB] Error seeding doctors: {e}")
    finally:
        session.close()


def get_db():
    """Dependency for FastAPI — yields a database session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_session():
    """Get a direct database session (for non-FastAPI use)."""
    return SessionLocal()


if __name__ == "__main__":
    print("[DB] Initializing database...")
    init_db()
    print("[DB] Done.")
