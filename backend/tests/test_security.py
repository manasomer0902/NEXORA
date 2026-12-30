from app.core.security import hash_password, verify_password


def test_password_is_hashed_and_verified():
    password = "Nexora-Secure-Password-2026"

    password_hash = hash_password(password)

    assert password_hash != password
    assert verify_password(password, password_hash)
    assert not verify_password("Wrong-Password", password_hash)
