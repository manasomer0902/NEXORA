import uuid

from fastapi.testclient import TestClient
from sqlalchemy import select

from app.core.database import SessionLocal
from app.main import app
from app.models.user import User

client = TestClient(app)


def test_profile_endpoint_requires_authentication():
    response = client.patch(
        "/api/v1/users/me",
        json={
            "full_name": "Test Customer",
            "phone": "9876543210",
        },
    )

    assert response.status_code == 401


def test_customer_can_update_own_profile():
    email = f"profile-{uuid.uuid4().hex}@example.com"
    password = "Nexora-Test-Password-2027"

    try:
        register = client.post(
            "/api/v1/auth/register",
            json={
                "full_name": "Profile Test",
                "email": email,
                "password": password,
            },
        )

        assert register.status_code == 201

        response = client.patch(
            "/api/v1/users/me",
            json={
                "full_name": "Updated Customer",
                "phone": "9876543210",
            },
        )

        assert response.status_code == 200
        assert response.json()["user"]["full_name"] == "Updated Customer"
        assert response.json()["user"]["phone"] == "9876543210"

        me = client.get("/api/v1/auth/me")

        assert me.status_code == 200
        assert me.json()["user"]["full_name"] == "Updated Customer"
        assert me.json()["user"]["phone"] == "9876543210"

    finally:
        client.cookies.clear()

        with SessionLocal() as db:
            user = db.scalar(select(User).where(User.email == email))

            if user:
                db.delete(user)
                db.commit()


def test_profile_rejects_invalid_phone_number():
    email = f"profile-invalid-{uuid.uuid4().hex}@example.com"
    password = "Nexora-Test-Password-2027"

    try:
        register = client.post(
            "/api/v1/auth/register",
            json={
                "full_name": "Profile Test",
                "email": email,
                "password": password,
            },
        )

        assert register.status_code == 201

        response = client.patch(
            "/api/v1/users/me",
            json={
                "full_name": "Profile Test",
                "phone": "123",
            },
        )

        assert response.status_code == 422

    finally:
        client.cookies.clear()

        with SessionLocal() as db:
            user = db.scalar(select(User).where(User.email == email))

            if user:
                db.delete(user)
                db.commit()


def test_profile_rejects_unknown_fields():
    email = f"profile-extra-{uuid.uuid4().hex}@example.com"
    password = "Nexora-Test-Password-2027"

    try:
        register = client.post(
            "/api/v1/auth/register",
            json={
                "full_name": "Profile Test",
                "email": email,
                "password": password,
            },
        )

        assert register.status_code == 201

        response = client.patch(
            "/api/v1/users/me",
            json={
                "full_name": "Profile Test",
                "phone": None,
                "role": "admin",
            },
        )

        assert response.status_code == 422

    finally:
        client.cookies.clear()

        with SessionLocal() as db:
            user = db.scalar(select(User).where(User.email == email))

            if user:
                db.delete(user)
                db.commit()
