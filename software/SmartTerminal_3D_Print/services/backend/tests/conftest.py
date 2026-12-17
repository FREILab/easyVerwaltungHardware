"""Gemeinsame Test-Infrastruktur (Stufe 1, offline).

Kein Test darf ein echtes Netz erreichen: Der easyVerwaltung-Verkehr läuft über
httpx.MockTransport, der Device-Agent zeigt auf einen geschlossenen Port.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any, Callable

import httpx
import pytest

SRC = Path(__file__).resolve().parents[1] / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

FIXTURES = Path(__file__).resolve().parent / "fixtures"


class FakeEasyVerwaltung:
    """Programmierbarer Ersatz für den easyVerwaltung-Server.

    routes: (METHOD, path) -> callable(request) -> httpx.Response
    Alle Requests werden in self.calls protokolliert.
    """

    def __init__(self) -> None:
        self.routes: dict[tuple[str, str], Callable[[httpx.Request], httpx.Response]] = {}
        self.calls: list[httpx.Request] = []

    def on(self, method: str, path: str, status: int = 200, body: Any = None, raise_exc: Exception | None = None) -> None:
        def handler(_req: httpx.Request) -> httpx.Response:
            if raise_exc is not None:
                raise raise_exc
            return httpx.Response(status, json=body if body is not None else {})

        self.routes[(method.upper(), path)] = handler

    def handle(self, request: httpx.Request) -> httpx.Response:
        self.calls.append(request)
        key = (request.method.upper(), request.url.path)
        if key not in self.routes:
            return httpx.Response(404, json={"error": {"code": "route_not_found_in_fake"}})
        return self.routes[key](request)

    def calls_to(self, path: str) -> list[httpx.Request]:
        return [c for c in self.calls if c.url.path == path]

    @staticmethod
    def body(request: httpx.Request) -> dict[str, Any]:
        return json.loads(request.content or b"{}")


@pytest.fixture
def fake_ev(monkeypatch: pytest.MonkeyPatch) -> FakeEasyVerwaltung:
    """Leitet alle httpx.AsyncClient-Aufrufe des Payment-Providers auf den Fake um."""
    fake = FakeEasyVerwaltung()
    transport = httpx.MockTransport(fake.handle)
    real_client = httpx.AsyncClient

    def factory(*args: Any, **kwargs: Any) -> httpx.AsyncClient:
        kwargs["transport"] = transport
        return real_client(*args, **kwargs)

    import payment.easyverwaltung as ev_mod

    monkeypatch.setattr(ev_mod.httpx, "AsyncClient", factory)
    return fake


@pytest.fixture
def readonly_off(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("EASYVERWALTUNG_READONLY", "false")


@pytest.fixture
def readonly_on(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("EASYVERWALTUNG_READONLY", "true")
