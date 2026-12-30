import uuid

import pytest
from pydantic import ValidationError
from fastapi.testclient import TestClient

from app.main import app
from app.schemas.checkout import (
    AddressCreate,
    CheckoutQuoteRequest,
    CheckoutOrderRequest,
    RazorpayVerificationRequest,
)

client = TestClient(app)


# ---------------- AUTHORIZATION ----------------


def test_checkout_config_requires_authentication():
    response = client.get("/api/v1/checkout/config")
    assert response.status_code == 401


def test_addresses_require_authentication():
    response = client.get("/api/v1/users/me/addresses")
    assert response.status_code == 401


def test_create_address_requires_authentication():
    response = client.post(
        "/api/v1/users/me/addresses",
        json={
            "full_name": "Test Customer",
            "phone": "9876543210",
            "address_line1": "Test Street, Sector 10",
            "city": "Noida",
            "state": "Uttar Pradesh",
            "postal_code": "201301",
            "country": "India",
        },
    )
    assert response.status_code == 401


def test_checkout_quote_requires_authentication():
    response = client.post(
        "/api/v1/checkout/quote",
        json={
            "address_id": str(uuid.uuid4()),
            "shipping_method_id": "standard",
            "payment_method": "cod",
        },
    )
    assert response.status_code == 401


def test_create_order_requires_authentication():
    response = client.post(
        "/api/v1/checkout/orders",
        json={"quote_id": str(uuid.uuid4())},
    )
    assert response.status_code == 401


def test_payment_verification_requires_authentication():
    response = client.post(
        "/api/v1/checkout/payments/razorpay/verify",
        json={
            "order_id": str(uuid.uuid4()),
            "razorpay_payment_id": "pay_test_12345",
            "razorpay_order_id": "order_test_12345",
            "razorpay_signature": "a" * 64,
        },
    )
    assert response.status_code == 401


def test_admin_checkout_settings_requires_admin():
    response = client.patch(
        "/api/v1/admin/checkout/settings",
        json={"standard_shipping_fee": "59.00"},
    )
    assert response.status_code == 401


# ---------------- REQUEST VALIDATION ----------------


def test_address_requires_valid_fields():
    with pytest.raises(ValidationError):
        AddressCreate.model_validate(
            {
                "full_name": "A",
                "phone": "123",
                "address_line1": "x",
                "city": "N",
                "state": "U",
                "postal_code": "1",
            }
        )


def test_valid_address_request():
    payload = AddressCreate.model_validate(
        {
            "full_name": "Test Customer",
            "phone": "9876543210",
            "address_line1": "Sector 10, Main Road",
            "city": "Noida",
            "state": "Uttar Pradesh",
            "postal_code": "201301",
        }
    )
    assert payload.country == "India"


def test_checkout_only_accepts_supported_payment_methods():
    with pytest.raises(ValidationError):
        CheckoutQuoteRequest.model_validate(
            {
                "address_id": str(uuid.uuid4()),
                "shipping_method_id": "standard",
                "payment_method": "cash_or_crypto",
            }
        )


def test_checkout_quote_requires_shipping_method():
    with pytest.raises(ValidationError):
        CheckoutQuoteRequest.model_validate(
            {
                "address_id": str(uuid.uuid4()),
                "shipping_method_id": "",
                "payment_method": "cod",
            }
        )


def test_order_request_requires_quote_id():
    with pytest.raises(ValidationError):
        CheckoutOrderRequest.model_validate({})


def test_razorpay_verification_requires_signature():
    with pytest.raises(ValidationError):
        RazorpayVerificationRequest.model_validate(
            {
                "order_id": str(uuid.uuid4()),
                "razorpay_payment_id": "pay_test_12345",
                "razorpay_order_id": "order_test_12345",
                "razorpay_signature": "bad",
            }
        )
