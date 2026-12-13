"""Vertragstest: Provider gegen die Doku payment-service.md von easyVerwaltung.

Die Doku liegt als Kopie in tests/fixtures (Quelle und Commit in payment-service.SOURCE).
Ändert easyVerwaltung Endpunkte oder Fehlercodes, schlägt dieser Test an und die
Anbindung muss bewusst nachgezogen werden: Fixture aktualisieren, KNOWN_* anpassen.
"""

from __future__ import annotations

import re

import pytest

from conftest import FIXTURES
from payment.easyverwaltung import EasyVerwaltungPaymentProvider

DOC = (FIXTURES / "payment-service.md").read_text(encoding="utf-8")

# Stand der Doku, gegen den die Anbindung geprüft ist.
KNOWN_HTTP_ERROR_CODES = {
    "authentication_required", "service_token_invalid", "service_token_revoked", "service_id_mismatch",
    "service_inactive", "service_type_mismatch", "invalid_request_body", "payment_authorization_mode_invalid",
    "rfid_required", "pin_required", "email_required", "machine_service_required", "amount_invalid",
    "currency_invalid", "items_invalid", "general_ledger_account_invalid", "cost_center_invalid",
    "accounting_assignment_missing", "item_total_mismatch", "amount_total_mismatch",
    "finance_hold_claim_amount_invalid", "idempotency_key_missing", "email_authorization_not_allowed",
    "deposit_hold_not_allowed", "payment_authorization_not_found", "deposit_hold_not_found",
    "payment_authorization_service_mismatch", "payment_authorization_expired", "payment_authorization_consumed",
    "payment_authorization_cancelled", "payment_authorization_user_mismatch", "machine_session_not_active",
    "idempotency_payload_mismatch", "finance_hold_not_active", "backend_operation_failed", "internal_server_error",
}
KNOWN_DENIAL_REASONS = {
    "NO_ACTIVE_USER", "MACHINE_SERVICE_NOT_FOUND", "MACHINE_SERVICE_HEARTBEAT_REQUIRED", "MACHINE_SERVICE_INACTIVE",
    "RFID_NOT_FOUND", "RFID_INACTIVE", "USER_NOT_FOUND", "USER_INACTIVE", "ACCESS_PROFILE_NOT_ALLOWED",
    "PIN_NOT_CONFIGURED", "PIN_INVALID", "CREDENTIAL_LOCKED",
}
USED_ENDPOINTS = {
    ("POST", "/api/service/health"),
    ("GET", "/api/service/metadata"),
    ("POST", "/api/service/payment/authorize"),
    ("POST", "/api/service/payment/charge"),
    ("POST", "/api/service/payment/cancel-authorization"),
}


def _http_error_codes() -> set[str]:
    codes: set[str] = set()
    for row in re.findall(r"^\|\s*`?(\d{3})`?\s*\|\s*(.+?)\s*\|", DOC, flags=re.M):
        codes.update(re.findall(r"`([a-z_]+)`", row[1]))
    return codes


def _denial_reasons() -> set[str]:
    return set(re.findall(r"^\|\s*`(?:no_user|denied)`\s*\|\s*`([A-Z_]+)`", DOC, flags=re.M))


def _doc_endpoints() -> set[tuple[str, str]]:
    return set(re.findall(r"`(GET|POST) (/api/service/[a-z/\-]+)`", DOC))


def test_doc_error_codes_unchanged() -> None:
    assert _http_error_codes() == KNOWN_HTTP_ERROR_CODES


def test_doc_denial_reasons_unchanged() -> None:
    assert _denial_reasons() == KNOWN_DENIAL_REASONS


def test_used_endpoints_exist_in_doc() -> None:
    missing = USED_ENDPOINTS - _doc_endpoints()
    assert not missing, f"Terminal nutzt Endpunkte, die die Doku nicht mehr nennt: {missing}"


def test_charge_rules_from_doc_still_hold() -> None:
    for phrase in ("Idempotency-Key", "valid for 300 seconds", "Amounts are integer cents", "`currency` is `EUR`"):
        assert phrase in DOC, phrase


def _provider() -> EasyVerwaltungPaymentProvider:
    return EasyVerwaltungPaymentProvider(
        "http://ev.test", "svc_inst_007", "tok", machine_service_id="svc_inst_006", machine_service_token="mtok"
    )


@pytest.mark.parametrize("code", sorted(KNOWN_HTTP_ERROR_CODES))
@pytest.mark.parametrize("status", [400, 401, 403, 404, 409, 500])
async def test_every_documented_error_is_a_clean_refusal(fake_ev, readonly_off, code: str, status: int) -> None:
    err = {"error": {"code": code, "category": "x", "message": "m", "correlationId": "c"}}
    for path in ("/api/service/payment/authorize", "/api/service/payment/charge", "/api/service/payment/cancel-authorization"):
        fake_ev.on("POST", path, status=status, body=err)
    p = _provider()
    a = await p.authorize(mode="rfid", rfid="CARD-1")
    c = await p.charge(payment_authorization_id="pa", amount_cents=1, items=[{"name": "x", "quantity": 1, "unitPrice": 1, "totalPrice": 1}], idempotency_key="k", correlation_id="c")
    x = await p.cancel_authorization(payment_authorization_id="pa", reason="r")
    assert a["authorized"] is False and a["reason"] == code.upper()
    assert c["paid"] is False and c["reason"] == code.upper()
    assert x["cancelled"] is False and x["reason"] == code.upper()


@pytest.mark.parametrize("reason", sorted(KNOWN_DENIAL_REASONS))
async def test_every_documented_denial_passes_through_without_qualification_call(fake_ev, readonly_off, reason: str) -> None:
    fake_ev.on("POST", "/api/service/payment/authorize", body={"authorized": False, "status": "denied", "reason": reason})
    res = await _provider().authorize(mode="rfid", rfid="CARD-1")
    assert res["authorized"] is False and res["reason"] == reason
    assert fake_ev.calls_to("/api/service/machine/login") == []
