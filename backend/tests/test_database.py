from sqlalchemy import text

from app.core.database import SessionLocal, check_database_connection


def test_database_connection():
    check_database_connection()


def test_database_session_executes_query():
    with SessionLocal() as db:
        result = db.execute(text("SELECT 1")).scalar_one()

    assert result == 1
