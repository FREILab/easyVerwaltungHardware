"""Integrationstests: Terminal-API Ende-zu-Ende gegen Mock-Provider und Mock-Drucker (offline)."""

from __future__ import annotations

import importlib
import json
from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

PRINTERS = [{"slot": 1, "id": "prusa-mini", "name": "Prusa MINI (Test)", "model": "MINI", "ip": "127.0.0.1", "auth_type": "api_key", "api_key": "x"}]

CARD_OK = "04AABBCCDD01"  # Mock: 25,00 €, freigegeben
CARD_LOW = "04AABBCCDD02"  # Mock: 0,15 €
CARD_NOT_APPROVED = "04AABBCCDD03"  # Mock: ohne Einweisung


def _app_env(monkeypatch: pytest.MonkeyPatch, tmp_path: Path, **extra: str) -> None:
    cfg = tmp_path / "printers.json"
    cfg.write_text(json.dumps(PRINTERS), encoding="utf-8")
    env = {
        "DATA_DIR": str(tmp_path / "data"),
        "PRINTERS_CONFIG_FILE": str(cfg),
        "PRINTERS_CONFIG_URL": "",
        "DEVICE_AGENT_URL": "http://127.0.0.1:9",
        "HARDWARE_MODE": "mock",
        "PAYMENT_MODE": "mock",
        "PRINTER_MODE": "mock",
        "POWER_MODE": "mock",
        "ALLOW_NEGATIVE_BALANCE": "false",
    }
    env.update(extra)
    for k, v in env.items():
        monkeypatch.setenv(k, v)


@pytest.fixture
def client(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Iterator[TestClient]:
    _app_env(monkeypatch, tmp_path)
    import main

    importlib.reload(main)
    with TestClient(main.app) as c:
        yield c


def _upload(c: TestClient, **kw) -> dict:
    res = c.post("/api/dev/upload-sample", json={"slot": 1, **kw})
    assert res.status_code == 200, res.text
    return res.json()["job"]


def _login(c: TestClient, rfid: str) -> dict:
    res = c.post("/api/session/authorize", json={"rfid": rfid})
    assert res.status_code == 200, res.text
    return res.json()


def _start(c: TestClient, job_id: str, sid: str, **kw) -> dict:
    res = c.post(f"/api/jobs/{job_id}/start", json={"sessionId": sid, **kw})
    assert res.status_code == 200, res.text
    return res.json()


def _balance_of(c: TestClient, rfid: str) -> int:
    return c.app.state.payment._users[rfid]["balance_cents"]


def test_health(client: TestClient) -> None:
    body = client.get("/api/health").json()
    assert body["status"] == "ok"


def test_happy_path_charges_exactly_once(client: TestClient) -> None:
    job = _upload(client)
    assert job["priceCents"] > 0
    before = _balance_of(client, CARD_OK)
    login = _login(client, CARD_OK)
    assert login["authorized"] is True
    sid = login["session"]["sessionId"]
    res = _start(client, job["id"], sid)
    assert res["started"] is True and res["chargedCents"] == job["priceCents"]
    assert _balance_of(client, CARD_OK) == before - job["priceCents"]
    # Erneutes Starten desselben Jobs darf nicht noch einmal abbuchen
    login2 = _login(client, CARD_OK)
    again = _start(client, job["id"], login2["session"]["sessionId"])
    assert again["started"] is False
    assert _balance_of(client, CARD_OK) == before - job["priceCents"]


def test_session_is_consumed_after_start(client: TestClient) -> None:
    job = _upload(client)
    sid = _login(client, CARD_OK)["session"]["sessionId"]
    assert _start(client, job["id"], sid)["started"] is True
    res = client.post(f"/api/jobs/{job['id']}/start", json={"sessionId": sid})
    assert res.status_code == 401


def test_unknown_card_is_refused(client: TestClient) -> None:
    res = _login(client, "FFFFFFFFFFFF")
    assert res["authorized"] is False and res["reason"] == "RFID_NOT_FOUND"


def test_not_approved_member_cannot_print_and_pays_nothing(client: TestClient) -> None:
    job = _upload(client)
    before = _balance_of(client, CARD_NOT_APPROVED)
    sid = _login(client, CARD_NOT_APPROVED)["session"]["sessionId"]
    res = _start(client, job["id"], sid)
    assert res == {"started": False, "reason": "NOT_APPROVED"}
    assert _balance_of(client, CARD_NOT_APPROVED) == before


def test_insufficient_balance_pays_nothing(client: TestClient) -> None:
    job = _upload(client, filamentGrams=50.0, slicerCostEur=2.0)
    before = _balance_of(client, CARD_LOW)
    sid = _login(client, CARD_LOW)["session"]["sessionId"]
    res = _start(client, job["id"], sid)
    assert res["started"] is False and res["reason"] == "INSUFFICIENT_BALANCE"
    assert res["missingCents"] == job["priceCents"] - before
    assert _balance_of(client, CARD_LOW) == before


@pytest.mark.parametrize("state", ["PRINTING", "PAUSED", "ATTENTION"])
def test_busy_printer_is_checked_before_charging(client: TestClient, state: str) -> None:
    job = _upload(client)
    client.post("/api/dev/printer-state", json={"printerId": "prusa-mini", "state": state})
    before = _balance_of(client, CARD_OK)
    sid = _login(client, CARD_OK)["session"]["sessionId"]
    res = _start(client, job["id"], sid)
    assert res["started"] is False and res["reason"] == "PRINTER_BUSY"
    assert _balance_of(client, CARD_OK) == before


def test_offline_printer_is_checked_before_charging(client: TestClient) -> None:
    job = _upload(client)
    client.post("/api/dev/printer-state", json={"printerId": "prusa-mini", "state": "OFFLINE"})
    before = _balance_of(client, CARD_OK)
    sid = _login(client, CARD_OK)["session"]["sessionId"]
    assert _start(client, job["id"], sid)["reason"] == "PRINTER_OFFLINE"
    assert _balance_of(client, CARD_OK) == before


def test_expired_job_is_not_charged(client: TestClient) -> None:
    job = _upload(client)
    store = client.app.state.store
    with store._connect() as conn:
        conn.execute("UPDATE jobs SET expires_at = 0 WHERE id = ?", (job["id"],))
    before = _balance_of(client, CARD_OK)
    sid = _login(client, CARD_OK)["session"]["sessionId"]
    assert _start(client, job["id"], sid)["reason"] == "JOB_EXPIRED"
    assert _balance_of(client, CARD_OK) == before


def test_cancel_releases_authorization(client: TestClient) -> None:
    sid = _login(client, CARD_OK)["session"]["sessionId"]
    pa = client.app.state.sessions[sid].payment_authorization_id
    assert client.post(f"/api/session/cancel?sessionId={sid}").json() == {"cancelled": True}
    assert client.app.state.payment._authorizations[pa]["cancelled"] is True
    assert sid not in client.app.state.sessions


def test_cancel_unknown_session_touches_nothing(client: TestClient) -> None:
    # Ist-Verhalten: antwortet auch ohne gültige Session mit cancelled:true (siehe Testkonzept, offen)
    auths_before = dict(client.app.state.payment._authorizations)
    assert client.post("/api/session/cancel?sessionId=sess_unknown").json() == {"cancelled": True}
    assert client.app.state.payment._authorizations == auths_before


def test_invalid_start_mode_is_rejected(client: TestClient) -> None:
    job = _upload(client)
    sid = _login(client, CARD_OK)["session"]["sessionId"]
    res = client.post(f"/api/jobs/{job['id']}/start", json={"sessionId": sid, "mode": "free"})
    assert res.status_code == 400


def test_club_print_requires_pin(client: TestClient) -> None:
    job = _upload(client)
    sid = _login(client, CARD_OK)["session"]["sessionId"]
    assert _start(client, job["id"], sid, mode="club")["reason"] == "PIN_REQUIRED"


def test_wrong_pin_for_already_paid_is_refused(client: TestClient) -> None:
    job = _upload(client)
    before = _balance_of(client, CARD_OK)
    sid = _login(client, CARD_OK)["session"]["sessionId"]
    res = _start(client, job["id"], sid, mode="already_paid", pin="0000")
    assert res["started"] is False and res["reason"] == "PIN_INVALID"
    assert _balance_of(client, CARD_OK) == before


# --- Live-Provider im Terminal (easyVerwaltung simuliert) ----------------------


@pytest.fixture
def live_client(monkeypatch: pytest.MonkeyPatch, tmp_path: Path, fake_ev) -> Iterator[tuple[TestClient, object]]:
    _app_env(
        monkeypatch,
        tmp_path,
        PAYMENT_MODE="live",
        DEV_UI_TOOLS="true",
        EASYVERWALTUNG_URL="http://ev.test",
        EASYVERWALTUNG_SERVICE_ID="svc_inst_006",
        EASYVERWALTUNG_SERVICE_TOKEN="mtok",
        EASYVERWALTUNG_PAYMENT_SERVICE_ID="svc_inst_007",
        EASYVERWALTUNG_PAYMENT_SERVICE_TOKEN="ptok",
        EASYVERWALTUNG_ACCOUNT_NUMBER="4100",
        EASYVERWALTUNG_READONLY="false",
        ALLOW_NEGATIVE_BALANCE="true",
    )
    fake_ev.on("GET", "/api/service/metadata", body={"service": {"serviceId": "svc_inst_007", "name": "Abrechnung"}, "sections": []})
    import main

    importlib.reload(main)
    with TestClient(main.app) as c:
        yield c, fake_ev


AUTH_OK = {
    "authorized": True,
    "paymentAuthorizationId": "pa_1",
    "expiresInSeconds": 300,
    "user": {"user_id": "usr_1", "display_name": "Normalfall Test"},
    "balance": {"amount": 5000, "currency": "EUR"},
}


def test_live_without_qualification_never_charges(live_client) -> None:
    c, fake = live_client
    fake.on("POST", "/api/service/payment/authorize", body=AUTH_OK)
    fake.on("POST", "/api/service/machine/login", body={"authorized": False, "reason": "QUALIFICATION_MISSING"})
    job = _upload(c)
    login = _login(c, "CARD-T2")
    assert login["authorized"] is True and login["session"]["approved"] is False
    assert _start(c, job["id"], login["session"]["sessionId"]) == {"started": False, "reason": "NOT_APPROVED"}
    assert fake.calls_to("/api/service/payment/charge") == []


def test_live_happy_path_books_on_4100_with_idempotency_key(live_client) -> None:
    c, fake = live_client
    fake.on("POST", "/api/service/payment/authorize", body=AUTH_OK)
    fake.on("POST", "/api/service/machine/login", body={"authorized": True})
    job = _upload(c)
    fake.on(
        "POST",
        "/api/service/payment/charge",
        body={"paid": True, "paymentId": "pay_1", "remainingBalance": {"amount": 5000 - job["priceCents"], "currency": "EUR"}},
    )
    sid = _login(c, "CARD-T1")["session"]["sessionId"]
    res = _start(c, job["id"], sid)
    assert res["started"] is True
    (charge,) = fake.calls_to("/api/service/payment/charge")
    body = fake.body(charge)
    assert body["amount"] == job["priceCents"]
    assert body["items"][0]["accountNumber"] == "4100"
    assert charge.headers["Idempotency-Key"].startswith(f"st3d-{job['id']}-pa_1")


def test_live_charge_refusal_does_not_start_print(live_client) -> None:
    c, fake = live_client
    fake.on("POST", "/api/service/payment/authorize", body=AUTH_OK)
    fake.on("POST", "/api/service/machine/login", body={"authorized": True})
    fake.on("POST", "/api/service/payment/charge", status=409, body={"error": {"code": "payment_authorization_expired"}})
    job = _upload(c)
    sid = _login(c, "CARD-T1")["session"]["sessionId"]
    res = _start(c, job["id"], sid)
    assert res == {"started": False, "reason": "PAYMENT_AUTHORIZATION_EXPIRED"}
    assert c.app.state.store.get_job(job["id"])["status"] == "queued"


def test_live_readonly_blocks_login(monkeypatch: pytest.MonkeyPatch, live_client) -> None:
    c, fake = live_client
    monkeypatch.setenv("EASYVERWALTUNG_READONLY", "true")
    res = _login(c, "CARD-T1")
    assert res["authorized"] is False and res["reason"] == "EASYVERWALTUNG_READONLY"
    assert fake.calls_to("/api/service/payment/authorize") == []


# --- Anzeigen fuer Nutzer kommen aus Server-Antworten (kein lokaler Guthaben-Check) ---


def _live_login(c: TestClient, fake, balance_cents: int) -> str:
    auth = dict(AUTH_OK, balance={"amount": balance_cents, "currency": "EUR"})
    fake.on("POST", "/api/service/payment/authorize", body=auth)
    fake.on("POST", "/api/service/machine/login", body={"authorized": True})
    login = _login(c, "CARD-T1")
    assert login["session"]["balanceCents"] == balance_cents  # Saldo-Anzeige = Serverwert
    return login["session"]["sessionId"]


def test_live_negative_balance_from_server_is_shown(live_client) -> None:
    c, fake = live_client
    _live_login(c, fake, -2280)


def test_live_insufficient_balance_message_uses_server_balance(live_client) -> None:
    c, fake = live_client
    job = _upload(c)
    sid = _live_login(c, fake, 5000)  # Terminal glaubt: genug Guthaben
    fake.on(
        "POST",
        "/api/service/payment/charge",
        body={"paid": False, "paymentAuthorizationId": "pa_1", "reason": "INSUFFICIENT_BALANCE", "balance": {"amount": 30, "currency": "EUR"}},
    )
    res = _start(c, job["id"], sid)
    assert res == {
        "started": False,
        "reason": "INSUFFICIENT_BALANCE",
        "balanceCents": 30,
        "missingCents": job["priceCents"] - 30,
        "overdraftDenied": False,
    }
    # Session behaelt den Serversaldo fuer die erneute Anzeige "Zahlung bestaetigen"
    assert c.app.state.sessions[sid].balance_cents == 30


def test_live_no_local_refusal_server_decides(live_client) -> None:
    c, fake = live_client
    job = _upload(c)
    sid = _live_login(c, fake, 0)  # Terminal-Saldo reicht nicht
    fake.on("POST", "/api/service/payment/charge", body={"paid": True, "paymentId": "pay_1", "remainingBalance": {"amount": -job["priceCents"], "currency": "EUR"}})
    res = _start(c, job["id"], sid, allowOverdraft=True)
    assert res["started"] is True
    assert len(fake.calls_to("/api/service/payment/charge")) == 1


def test_live_remaining_balance_after_print_is_server_value(live_client) -> None:
    c, fake = live_client
    job = _upload(c)
    sid = _live_login(c, fake, 100)
    fake.on("POST", "/api/service/payment/charge", body={"paid": True, "paymentId": "pay_1", "remainingBalance": {"amount": -400, "currency": "EUR"}})
    res = _start(c, job["id"], sid, allowOverdraft=True)
    assert res["started"] is True and res["remainingBalanceCents"] == -400  # Anzeige "nach Druck -4,00 EUR"
    assert res["chargedCents"] == job["priceCents"]


def test_live_overdraft_limit_refusal_from_server(live_client) -> None:
    c, fake = live_client
    job = _upload(c)
    sid = _live_login(c, fake, -1990)
    fake.on(
        "POST",
        "/api/service/payment/charge",
        body={"paid": False, "paymentAuthorizationId": "pa_1", "reason": "INSUFFICIENT_BALANCE", "balance": {"amount": -1990, "currency": "EUR"}},
    )
    res = _start(c, job["id"], sid, allowOverdraft=True)
    assert res["reason"] == "INSUFFICIENT_BALANCE" and res["balanceCents"] == -1990
    assert res["missingCents"] == job["priceCents"] + 1990


def test_live_member_without_negative_balance_gets_clear_refusal(live_client) -> None:
    """Mitglied darf nicht unter 0 (Einstellung in easyVerwaltung): Minus-Versuch wird abgelehnt,
    das Terminal merkt sich das und bietet den Minus-Knopf nicht erneut an."""
    c, fake = live_client
    job = _upload(c)
    sid = _live_login(c, fake, 50)
    fake.on(
        "POST",
        "/api/service/payment/charge",
        body={"paid": False, "paymentAuthorizationId": "pa_1", "reason": "INSUFFICIENT_BALANCE", "balance": {"amount": 50, "currency": "EUR"}},
    )
    res = _start(c, job["id"], sid, allowOverdraft=True)
    assert res["started"] is False and res["reason"] == "INSUFFICIENT_BALANCE"
    assert res["overdraftDenied"] is True and res["balanceCents"] == 50
    assert res["missingCents"] == job["priceCents"] - 50
    assert c.app.state.sessions[sid].public_dict()["overdraftDenied"] is True
    assert c.app.state.store.get_job(job["id"])["status"] == "queued"


def test_live_negative_balance_not_allowed_409_is_clear_refusal(live_client) -> None:
    """Aeltere easyVerwaltung-Version meldet 'nicht unter 0' als 409 negative_balance_not_allowed."""
    c, fake = live_client
    job = _upload(c)
    sid = _live_login(c, fake, 50)
    fake.on("POST", "/api/service/payment/charge", status=409, body={"error": {"code": "negative_balance_not_allowed"}})
    res = _start(c, job["id"], sid)
    assert res == {
        "started": False,
        "reason": "INSUFFICIENT_BALANCE",
        "balanceCents": 50,
        "missingCents": job["priceCents"] - 50,
        "overdraftDenied": True,
    }
    assert c.app.state.store.get_job(job["id"])["status"] == "queued"


def test_mock_member_without_negative_balance(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    _app_env(monkeypatch, tmp_path, ALLOW_NEGATIVE_BALANCE="true", MAX_NEGATIVE_BALANCE_CENTS="2000")
    import main

    importlib.reload(main)
    with TestClient(main.app) as c:
        job = _upload(c)
        before = _balance_of(c, CARD_LOW)  # Mock: Erika, 0,15 EUR, Minus abgeschaltet
        sid = _login(c, CARD_LOW)["session"]["sessionId"]
        first = _start(c, job["id"], sid)
        assert first["reason"] == "INSUFFICIENT_BALANCE" and first["overdraftDenied"] is False
        second = _start(c, job["id"], sid, allowOverdraft=True)
        assert second["reason"] == "INSUFFICIENT_BALANCE" and second["overdraftDenied"] is True
        assert _balance_of(c, CARD_LOW) == before
        # Mitglied mit erlaubtem Minus kann bewusst ins Minus drucken
        job2 = _upload(c, filamentGrams=900.0, slicerCostEur=30.0)
        sid2 = _login(c, CARD_OK)["session"]["sessionId"]
        res = _start(c, job2["id"], sid2, allowOverdraft=True)
        assert res["started"] is True and res["remainingBalanceCents"] < 0
