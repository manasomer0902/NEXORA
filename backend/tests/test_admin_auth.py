import uuid

from fastapi.testclient import TestClient
from sqlalchemy import select

from app.core.database import SessionLocal
from app.core.security import hash_password
from app.main import app
from app.models.user import User


client = TestClient(app)


def create_test_user(role: str, email: str, password: str) -> User:
    with SessionLocal() as db:
        user = User(
            full_name=f"Test {role.title()}",
            email=email,
            password_hash=hash_password(password),
            role=role,
            is_active=True,
            is_verified=True,
        )
        db.add(user)
        db.commit()
        db.refresh(user)
        return user


def delete_test_user(email: str):
    with SessionLocal() as db:
        user = db.scalar(
            select(User).where(User.email == email)
        )
        if user:
            db.delete(user)
            db.commit()


def test_customer_cannot_login_through_admin_endpoint():
    email = f"customer-{uuid.uuid4().hex}@example.com"
    password = "Nexora-Test-Password-2027"

    create_test_user("customer", email, password)

    try:
        response = client.post(
            "/api/v1/auth/admin/login",
            json={"email": email, "password": password},
        )

        assert response.status_code == 401

    finally:
        client.cookies.clear()
        delete_test_user(email)


def test_admin_cannot_login_through_customer_endpoint():
    email = f"admin-{uuid.uuid4().hex}@example.com"
    password = "Nexora-Test-Password-2027"

    create_test_user("admin", email, password)

    try:
        response = client.post(
            "/api/v1/auth/login",
            json={"email": email, "password": password},
        )

        assert response.status_code == 401

    finally:
        client.cookies.clear()
        delete_test_user(email)


def test_admin_can_login_through_admin_endpoint():
    email = f"admin-{uuid.uuid4().hex}@example.com"
    password = "Nexora-Test-Password-2027"

    create_test_user("admin", email, password)

    try:
        response = client.post(
            "/api/v1/auth/admin/login",
            json={"email": email, "password": password},
        )

        assert response.status_code == 200
        assert response.json()["user"]["role"] == "admin"
        assert client.cookies.get("nexora_access")
        assert client.cookies.get("nexora_refresh")

        me_response = client.get("/api/v1/auth/me")

        assert me_response.status_code == 200
        assert me_response.json()["user"]["role"] == "admin"

    finally:
        client.cookies.clear()
        delete_test_user(email)


def test_public_registration_rejects_role_field():
    response = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Not An Admin",
            "email": f"role-{uuid.uuid4().hex}@example.com",
            "password": "Nexora-Test-Password-2027",
            "role": "admin",
        },
    )

    assert response.status_code == 422
