"""Live-Anbindung an den easyVerwaltung Payment-Service (docs/integrations/payment-service.md).

Alle Aufrufe laufen über ev_guard: Bei EASYVERWALTUNG_READONLY=true erreichen nur
health und metadata den Server. authorize, charge und cancel-authorization werden
lokal abgefangen und als Ablehnung mit reason EASYVERWALTUNG_READONLY beantwortet.

Token, Karten-UIDs und PINs werden nie geloggt.
"""

from __future__ import annotations

import logging
from typing import Any

import httpx

import ev_guard
from payment.service import PaymentProvider

logger = logging.getLogger("st3d.payment.ev")

READONLY_REASON = "EASYVERWALTUNG_READONLY"


class EasyVerwaltungPaymentProvider(PaymentProvider):
    def __init__(
        self,
        base_url: str,
        service_id: str,
        service_token: str,
        *,
        terminal_id: str = "3dprint",
        account_number: str = "",
        cost_center_number: str = "",
        timeout_seconds: float = 8.0,
        machine_service_id: str = "",
        machine_service_token: str = "",
    ) -> None:
        self._base_url = base_url.rstrip("/")
        self._service_id = service_id
        self._token = service_token
        self._terminal_id = terminal_id
        self._account_number = account_number.strip()
        self._cost_center_number = cost_center_number.strip()
        self._timeout = timeout_seconds
        self._service_name = ""
        # Maschinendienst (Typ Maschinenzugang): nur er prüft Einweisungen (QUALIFICATION_MISSING)
        self._machine_service_id = machine_service_id
        self._machine_token = machine_service_token

    # --- HTTP ---------------------------------------------------------------

    def _headers(
        self,
        correlation_id: str | None = None,
        idempotency_key: str | None = None,
        token: str | None = None,
    ) -> dict[str, str]:
        h = {
            "X-Service-Token": token or self._token,
            "Content-Type": "application/json",
            "Accept": "application/json",
        }
        if correlation_id:
            h["X-Correlation-Id"] = correlation_id[:80]
        if idempotency_key:
            h["Idempotency-Key"] = idempotency_key
        return h

    async def _request(
        self,
        method: str,
        path: str,
        *,
        json_body: dict[str, Any] | None = None,
        params: dict[str, str] | None = None,
        correlation_id: str | None = None,
        idempotency_key: str | None = None,
        token: str | None = None,
    ) -> tuple[int, dict[str, Any]]:
        """Return (status, payload). status 0 = no answer (timeout/network). Raises nothing."""
        if not self._base_url or not self._token:
            return 0, {"error": {"code": "EASYVERWALTUNG_NOT_CONFIGURED"}}
        try:
            async with httpx.AsyncClient(timeout=self._timeout) as client:
                resp = await client.request(
                    method,
                    f"{self._base_url}{path}",
                    json=json_body,
                    params=params,
                    headers=self._headers(correlation_id, idempotency_key, token),
                )
            try:
                data = resp.json() if resp.content else {}
            except ValueError:
                data = {}
            if resp.status_code >= 400:
                err = (data.get("error") or {}) if isinstance(data, dict) else {}
                logger.warning(
                    "easyVerwaltung %s %s -> HTTP %d code=%s corr=%s",
                    method,
                    path,
                    resp.status_code,
                    err.get("code"),
                    resp.headers.get("X-Correlation-Id"),
                )
            return resp.status_code, data if isinstance(data, dict) else {}
        except httpx.TimeoutException:
            logger.warning("easyVerwaltung %s %s -> timeout", method, path)
            return 0, {"error": {"code": "EASYVERWALTUNG_TIMEOUT"}}
        except Exception as exc:  # noqa: BLE001
            logger.error("easyVerwaltung %s %s -> %s", method, path, type(exc).__name__)
            return 0, {"error": {"code": "EASYVERWALTUNG_UNREACHABLE"}}

    @staticmethod
    def _error_reason(status: int, data: dict[str, Any]) -> str:
        code = (data.get("error") or {}).get("code") or f"HTTP_{status}"
        return str(code).upper()

    # --- Contract -----------------------------------------------------------

    async def health(self) -> dict[str, Any]:
        status, data = await self._request(
            "POST", "/api/service/health", params={"serviceId": self._service_id} if self._service_id else None
        )
        if status == 200:
            self._service_name = data.get("serviceName") or self._service_name
            return data
        return {"active": False, "status": "unknown", "reasonCode": self._error_reason(status, data)}

    async def get_metadata(self) -> dict[str, Any]:
        status, data = await self._request("GET", "/api/service/metadata", params={"serviceId": self._service_id})
        if status == 200:
            self._service_name = (data.get("service") or {}).get("name") or self._service_name
            return data
        return {}

    async def authorize(self, *, mode: str, rfid: str, pin: str | None = None) -> dict[str, Any]:
        path = "/api/service/payment/authorize"
        body: dict[str, Any] = {"serviceId": self._service_id, "mode": mode, "rfid": rfid.strip().upper()}
        if mode == "rfid_pin":
            body["pin"] = (pin or "").strip()
        if not ev_guard.is_allowed(path):
            ev_guard.block("POST", path, body)
            return {"authorized": False, "status": "denied", "reason": READONLY_REASON}
        status, data = await self._request("POST", path, json_body=body)
        if status != 200:
            return {"authorized": False, "status": "error", "reason": self._error_reason(status, data)}
        if not data.get("authorized"):
            return data  # authorized false laut Doku, reason bereits in Großbuchstaben
        approved, approval_reason = await self._check_qualification(rfid)
        data["approved"] = approved
        if approval_reason:
            data["approvalReason"] = approval_reason
        return data

    async def _check_qualification(self, rfid: str) -> tuple[bool, str]:
        """Einweisung über machine/login (Modus single) am Maschinendienst prüfen. Fail-closed."""
        if not self._machine_service_id or not self._machine_token:
            logger.warning("Kein Maschinendienst konfiguriert: Einweisung nicht prüfbar, Druck gesperrt")
            return False, "MACHINE_SERVICE_NOT_CONFIGURED"
        path = "/api/service/machine/login"
        body = {"serviceId": self._machine_service_id, "rfid": rfid.strip().upper(), "mode": "single"}
        if not ev_guard.is_allowed(path):
            ev_guard.block("POST", path, body)
            return False, READONLY_REASON
        status, data = await self._request("POST", path, json_body=body, token=self._machine_token)
        if status != 200:
            return False, self._error_reason(status, data)
        if data.get("authorized"):
            return True, ""
        return False, str(data.get("reason") or "QUALIFICATION_CHECK_DENIED")

    async def charge(
        self,
        *,
        payment_authorization_id: str,
        amount_cents: int,
        items: list[dict[str, Any]],
        idempotency_key: str,
        correlation_id: str,
        allow_overdraft: bool = False,  # entscheidet der Server
        max_overdraft_cents: int = 0,  # entscheidet der Server
    ) -> dict[str, Any]:
        path = "/api/service/payment/charge"
        api_items = []
        for it in items:
            entry = {k: it[k] for k in ("name", "description", "quantity", "unitPrice", "totalPrice") if k in it}
            if self._account_number and "accountNumber" not in it:
                entry["accountNumber"] = self._account_number
            if self._cost_center_number and "costCenterNumber" not in it:
                entry["costCenterNumber"] = self._cost_center_number
            for k in ("accountNumber", "costCenterNumber"):
                if it.get(k):
                    entry[k] = it[k]
            api_items.append(entry)
        body = {
            "serviceId": self._service_id,
            "paymentAuthorizationId": payment_authorization_id,
            "amount": int(amount_cents),
            "currency": "EUR",
            "items": api_items,
        }
        if not ev_guard.is_allowed(path):
            ev_guard.block("POST", path, body)
            return {"paid": False, "paymentAuthorizationId": payment_authorization_id, "reason": READONLY_REASON}
        status, data = await self._request(
            "POST", path, json_body=body, correlation_id=correlation_id, idempotency_key=idempotency_key
        )
        if status == 200:
            return data
        # Kein Ergebnis (Timeout/Netz): Router darf nur mit gleichem Idempotency-Key wiederholen.
        return {
            "paid": False,
            "paymentAuthorizationId": payment_authorization_id,
            "reason": self._error_reason(status, data),
            "httpStatus": status,
        }

    async def cancel_authorization(self, *, payment_authorization_id: str, reason: str) -> dict[str, Any]:
        path = "/api/service/payment/cancel-authorization"
        body = {
            "serviceId": self._service_id,
            "paymentAuthorizationId": payment_authorization_id,
            "reason": reason or "USER_CANCELLED",
        }
        if not ev_guard.is_allowed(path):
            ev_guard.block("POST", path, body)
            return {"cancelled": False, "paymentAuthorizationId": payment_authorization_id, "reason": READONLY_REASON}
        status, data = await self._request("POST", path, json_body=body)
        if status == 200:
            return data
        return {"cancelled": False, "paymentAuthorizationId": payment_authorization_id, "reason": self._error_reason(status, data)}

    async def topup_mock(self, *, rfid: str, amount_cents: int) -> dict[str, Any]:
        return {"ok": False, "reason": "NOT_SUPPORTED_LIVE"}

    async def approve_user_mock(self, *, target_rfid: str, instructor_rfid: str) -> dict[str, Any]:
        return {"ok": False, "reason": "NOT_SUPPORTED_LIVE"}
