"""Live-Provider gegen einen simulierten easyVerwaltung-Server (offline)."""

from __future__ import annotations

import logging

import httpx
import pytest

from payment.easyverwaltung import READONLY_REASON, EasyVerwaltungPaymentProvider

BASE = "http://ev.test"
PAY_TOKEN = "PAY-TOKEN-SECRET"
MACHINE_TOKEN = "MACHINE-TOKEN-SECRET"

AUTHORIZED = {
    "authorized": True,
    "serviceId": "svc_inst_007",
    "serviceName": "3D-Druck-Terminal-Abrechnung",
    "mode": "rfid",
    "paymentAuthorizationId": "pa_17",
    "expiresInSeconds": 300,
    "user": {"member_id": "mem_1", "user_id": "usr_1", "display_name": "Normalfall Test"},
    "balance": {"amount": 5000, "currency": "EUR"},
}
PAID = {
    "paid": True,
    "paymentId": "pay_88",
    "paymentAuthorizationId": "pa_17",
    "amount": 250,
    "currency": "EUR",
    "remainingBalance": {"amount": 4750, "currency": "EUR"},
}
ITEMS = [{"name": "3D-Druck: Benchy", "description": "MINI · 12.0 g PLA", "quantity": 1, "unitPrice": 250, "totalPrice": 250}]


def make_provider(**kw) -> EasyVerwaltungPaymentProvider:
    args = dict(
        terminal_id="3dprint-01",
        machine_service_id="svc_inst_006",
        machine_service_token=MACHINE_TOKEN,
    )
    args.update(kw)
    return EasyVerwaltungPaymentProvider(BASE, "svc_inst_007", PAY_TOKEN, **args)


async def charge(p: EasyVerwaltungPaymentProvider, **kw):
    args = dict(
        payment_authorization_id="pa_17",
        amount_cents=250,
        items=ITEMS,
        idempotency_key="st3d-job1-pa_17",
        correlation_id="3dprint-01-job1",
    )
    args.update(kw)
    return await p.charge(**args)


# --- health / metadata (immer erlaubt) -------------------------------------


async def test_health_ok_sends_token_and_service_id(fake_ev, readonly_on) -> None:
    fake_ev.on("POST", "/api/service/health", body={"active": True, "serviceId": "svc_inst_007", "serviceName": "X"})
    res = await make_provider().health()
    assert res["active"] is True
    req = fake_ev.calls[0]
    assert req.headers["X-Service-Token"] == PAY_TOKEN
    assert req.url.params["serviceId"] == "svc_inst_007"


async def test_health_http_error_is_reported_inactive(fake_ev, readonly_on) -> None:
    fake_ev.on("POST", "/api/service/health", status=401, body={"error": {"code": "authentication_required"}})
    res = await make_provider().health()
    assert res == {"active": False, "status": "unknown", "reasonCode": "AUTHENTICATION_REQUIRED"}


async def test_health_unreachable(fake_ev, readonly_on) -> None:
    fake_ev.on("POST", "/api/service/health", raise_exc=httpx.ConnectError("boom"))
    assert (await make_provider().health())["reasonCode"] == "EASYVERWALTUNG_UNREACHABLE"


async def test_health_timeout(fake_ev, readonly_on) -> None:
    fake_ev.on("POST", "/api/service/health", raise_exc=httpx.ReadTimeout("slow"))
    assert (await make_provider().health())["reasonCode"] == "EASYVERWALTUNG_TIMEOUT"


async def test_not_configured_makes_no_call(fake_ev, readonly_off) -> None:
    p = EasyVerwaltungPaymentProvider("", "svc", "")
    assert (await p.health())["reasonCode"] == "EASYVERWALTUNG_NOT_CONFIGURED"
    assert fake_ev.calls == []


async def test_metadata_ok_and_error(fake_ev, readonly_on) -> None:
    meta = {"service": {"serviceId": "svc_inst_007", "name": "Abrechnung"}, "sections": []}
    fake_ev.on("GET", "/api/service/metadata", body=meta)
    assert await make_provider().get_metadata() == meta
    assert fake_ev.calls[0].url.params["serviceId"] == "svc_inst_007"
    fake_ev.on("GET", "/api/service/metadata", status=403, body={"error": {"code": "service_inactive"}})
    assert await make_provider().get_metadata() == {}


async def test_non_json_answer_does_not_crash(fake_ev, readonly_on) -> None:
    fake_ev.routes[("POST", "/api/service/health")] = lambda r: httpx.Response(502, text="<html>Bad Gateway</html>")
    assert (await make_provider().health())["reasonCode"] == "HTTP_502"


# --- Guardrail ---------------------------------------------------------------


async def test_readonly_blocks_all_writes_without_network(fake_ev, readonly_on) -> None:
    p = make_provider()
    a = await p.authorize(mode="rfid", rfid="CARD-1")
    c = await charge(p)
    x = await p.cancel_authorization(payment_authorization_id="pa_17", reason="USER_CANCELLED")
    assert a["authorized"] is False and a["reason"] == READONLY_REASON
    assert c["paid"] is False and c["reason"] == READONLY_REASON
    assert x["cancelled"] is False and x["reason"] == READONLY_REASON
    assert fake_ev.calls == []


# --- authorize + Einweisung ---------------------------------------------------


async def test_authorize_rfid_body_and_qualification_ok(fake_ev, readonly_off) -> None:
    fake_ev.on("POST", "/api/service/payment/authorize", body=AUTHORIZED)
    fake_ev.on("POST", "/api/service/machine/login", body={"authorized": True})
    res = await make_provider().authorize(mode="rfid", rfid=" card-6016 ")
    assert res["authorized"] is True and res["approved"] is True and "approvalReason" not in res
    auth_req, login_req = fake_ev.calls
    assert fake_ev.body(auth_req) == {"serviceId": "svc_inst_007", "mode": "rfid", "rfid": "CARD-6016"}
    assert auth_req.headers["X-Service-Token"] == PAY_TOKEN
    assert fake_ev.body(login_req) == {"serviceId": "svc_inst_006", "rfid": "CARD-6016", "mode": "single"}
    assert login_req.headers["X-Service-Token"] == MACHINE_TOKEN


async def test_authorize_rfid_pin_sends_pin(fake_ev, readonly_off) -> None:
    fake_ev.on("POST", "/api/service/payment/authorize", body=AUTHORIZED)
    fake_ev.on("POST", "/api/service/machine/login", body={"authorized": True})
    await make_provider().authorize(mode="rfid_pin", rfid="CARD-1", pin=" 4711 ")
    assert fake_ev.body(fake_ev.calls[0])["pin"] == "4711"


async def test_qualification_missing_sets_not_approved(fake_ev, readonly_off) -> None:
    fake_ev.on("POST", "/api/service/payment/authorize", body=AUTHORIZED)
    fake_ev.on("POST", "/api/service/machine/login", body={"authorized": False, "reason": "QUALIFICATION_MISSING"})
    res = await make_provider().authorize(mode="rfid", rfid="CARD-1")
    assert res["authorized"] is True
    assert res["approved"] is False and res["approvalReason"] == "QUALIFICATION_MISSING"


@pytest.mark.parametrize(
    "route_kwargs, reason",
    [
        ({"status": 500, "body": {"error": {"code": "internal_server_error"}}}, "INTERNAL_SERVER_ERROR"),
        ({"raise_exc": httpx.ReadTimeout("slow")}, "EASYVERWALTUNG_TIMEOUT"),
        ({"raise_exc": httpx.ConnectError("down")}, "EASYVERWALTUNG_UNREACHABLE"),
        ({"body": {"authorized": False}}, "QUALIFICATION_CHECK_DENIED"),
    ],
)
async def test_qualification_check_fails_closed(fake_ev, readonly_off, route_kwargs, reason) -> None:
    fake_ev.on("POST", "/api/service/payment/authorize", body=AUTHORIZED)
    fake_ev.on("POST", "/api/service/machine/login", **route_kwargs)
    res = await make_provider().authorize(mode="rfid", rfid="CARD-1")
    assert res["approved"] is False and res["approvalReason"] == reason


async def test_missing_machine_service_fails_closed(fake_ev, readonly_off) -> None:
    fake_ev.on("POST", "/api/service/payment/authorize", body=AUTHORIZED)
    res = await make_provider(machine_service_id="", machine_service_token="").authorize(mode="rfid", rfid="CARD-1")
    assert res["approved"] is False and res["approvalReason"] == "MACHINE_SERVICE_NOT_CONFIGURED"
    assert len(fake_ev.calls) == 1


async def test_denied_authorize_skips_qualification(fake_ev, readonly_off) -> None:
    denied = {"authorized": False, "status": "denied", "reason": "RFID_INACTIVE"}
    fake_ev.on("POST", "/api/service/payment/authorize", body=denied)
    res = await make_provider().authorize(mode="rfid", rfid="CARD-7021")
    assert res == denied
    assert fake_ev.calls_to("/api/service/machine/login") == []


async def test_authorize_http_error_maps_code(fake_ev, readonly_off) -> None:
    fake_ev.on("POST", "/api/service/payment/authorize", status=403, body={"error": {"code": "service_type_mismatch"}})
    res = await make_provider().authorize(mode="rfid", rfid="CARD-1")
    assert res == {"authorized": False, "status": "error", "reason": "SERVICE_TYPE_MISMATCH"}


# --- charge -------------------------------------------------------------------


async def test_charge_request_format(fake_ev, readonly_off) -> None:
    fake_ev.on("POST", "/api/service/payment/charge", body=PAID)
    res = await charge(make_provider(account_number="4100"))
    assert res == PAID
    req = fake_ev.calls[0]
    assert req.headers["Idempotency-Key"] == "st3d-job1-pa_17"
    assert req.headers["X-Correlation-Id"] == "3dprint-01-job1"
    body = fake_ev.body(req)
    assert body["serviceId"] == "svc_inst_007"
    assert body["paymentAuthorizationId"] == "pa_17"
    assert body["amount"] == 250 and body["currency"] == "EUR"
    item = body["items"][0]
    assert item["accountNumber"] == "4100" and "costCenterNumber" not in item
    assert item["totalPrice"] == item["quantity"] * item["unitPrice"]
    assert body["amount"] == sum(i["totalPrice"] for i in body["items"])


async def test_charge_without_accounting_config_sends_no_numbers(fake_ev, readonly_off) -> None:
    fake_ev.on("POST", "/api/service/payment/charge", body=PAID)
    await charge(make_provider())
    item = fake_ev.body(fake_ev.calls[0])["items"][0]
    assert "accountNumber" not in item and "costCenterNumber" not in item


async def test_charge_item_override_wins(fake_ev, readonly_off) -> None:
    fake_ev.on("POST", "/api/service/payment/charge", body=PAID)
    items = [dict(ITEMS[0], accountNumber="4200", costCenterNumber="400")]
    await charge(make_provider(account_number="4100", cost_center_number="100"), items=items)
    item = fake_ev.body(fake_ev.calls[0])["items"][0]
    assert item["accountNumber"] == "4200" and item["costCenterNumber"] == "400"


async def test_charge_drops_unknown_item_fields(fake_ev, readonly_off) -> None:
    fake_ev.on("POST", "/api/service/payment/charge", body=PAID)
    items = [dict(ITEMS[0], internalSecret="x")]
    await charge(make_provider(), items=items)
    assert "internalSecret" not in fake_ev.body(fake_ev.calls[0])["items"][0]


async def test_correlation_id_is_capped_at_80(fake_ev, readonly_off) -> None:
    fake_ev.on("POST", "/api/service/payment/charge", body=PAID)
    await charge(make_provider(), correlation_id="x" * 200)
    assert len(fake_ev.calls[0].headers["X-Correlation-Id"]) == 80


async def test_charge_insufficient_balance_passthrough(fake_ev, readonly_off) -> None:
    body = {"paid": False, "paymentAuthorizationId": "pa_17", "reason": "INSUFFICIENT_BALANCE", "balance": {"amount": 100, "currency": "EUR"}}
    fake_ev.on("POST", "/api/service/payment/charge", body=body)
    assert await charge(make_provider()) == body


async def test_charge_timeout_reports_no_answer(fake_ev, readonly_off) -> None:
    fake_ev.on("POST", "/api/service/payment/charge", raise_exc=httpx.ReadTimeout("slow"))
    res = await charge(make_provider())
    assert res["paid"] is False and res["reason"] == "EASYVERWALTUNG_TIMEOUT" and res["httpStatus"] == 0


async def test_charge_retry_uses_same_key(fake_ev, readonly_off) -> None:
    fake_ev.on("POST", "/api/service/payment/charge", body=PAID)
    p = make_provider()
    await charge(p)
    await charge(p)
    keys = {c.headers["Idempotency-Key"] for c in fake_ev.calls}
    bodies = {c.content for c in fake_ev.calls}
    assert len(keys) == 1 and len(bodies) == 1


# --- cancel -------------------------------------------------------------------


async def test_cancel_request_and_not_found(fake_ev, readonly_off) -> None:
    fake_ev.on("POST", "/api/service/payment/cancel-authorization", body={"cancelled": True, "paymentAuthorizationId": "pa_17"})
    res = await make_provider().cancel_authorization(payment_authorization_id="pa_17", reason="USER_CANCELLED")
    assert res["cancelled"] is True
    assert fake_ev.body(fake_ev.calls[0]) == {"serviceId": "svc_inst_007", "paymentAuthorizationId": "pa_17", "reason": "USER_CANCELLED"}
    fake_ev.on("POST", "/api/service/payment/cancel-authorization", status=404, body={"error": {"code": "payment_authorization_not_found"}})
    res = await make_provider().cancel_authorization(payment_authorization_id="pa_x", reason="")
    assert res == {"cancelled": False, "paymentAuthorizationId": "pa_x", "reason": "PAYMENT_AUTHORIZATION_NOT_FOUND"}
    assert fake_ev.body(fake_ev.calls[-1])["reason"] == "USER_CANCELLED"


# --- Geheimnisse ---------------------------------------------------------------


async def test_secrets_never_logged(fake_ev, readonly_off, caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.DEBUG)
    fake_ev.on("POST", "/api/service/payment/authorize", status=500, body={"error": {"code": "internal_server_error"}})
    fake_ev.on("POST", "/api/service/payment/charge", raise_exc=httpx.ConnectError("down"))
    p = make_provider()
    await p.authorize(mode="rfid_pin", rfid="CARD-SECRET-9", pin="9876")
    await charge(p)
    for secret in (PAY_TOKEN, MACHINE_TOKEN, "CARD-SECRET-9", "9876"):
        assert secret not in caplog.text


async def test_live_has_no_mock_features(readonly_off) -> None:
    p = make_provider()
    assert (await p.topup_mock(rfid="X", amount_cents=100))["ok"] is False
    assert (await p.approve_user_mock(target_rfid="X", instructor_rfid="Y"))["ok"] is False
