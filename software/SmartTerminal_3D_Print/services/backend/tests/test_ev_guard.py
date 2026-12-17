"""Guardrail: ohne ausdrückliche Freigabe erreichen nur lesende Aufrufe easyVerwaltung."""

from __future__ import annotations

import logging

import pytest

import ev_guard

WRITE_PATHS = [
    "/api/service/payment/authorize",
    "/api/service/payment/charge",
    "/api/service/payment/cancel-authorization",
    "/api/service/payment/hold",
    "/api/service/machine/login",
    "/api/service/machine/heartbeat",
    "/api/service/machine/power",
]
READ_PATHS = ["/api/service/health", "/api/service/metadata"]


def test_default_is_readonly(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("EASYVERWALTUNG_READONLY", raising=False)
    assert ev_guard.readonly_enabled() is True


@pytest.mark.parametrize("value", ["", "true", "1", "yes", "on", "TRUE", "garbage"])
def test_values_that_keep_readonly(monkeypatch: pytest.MonkeyPatch, value: str) -> None:
    monkeypatch.setenv("EASYVERWALTUNG_READONLY", value)
    assert ev_guard.readonly_enabled() is True


@pytest.mark.parametrize("value", ["false", "0", "no", "off", "FALSE", " Off "])
def test_values_that_open_the_guard(monkeypatch: pytest.MonkeyPatch, value: str) -> None:
    monkeypatch.setenv("EASYVERWALTUNG_READONLY", value)
    assert ev_guard.readonly_enabled() is False


@pytest.mark.parametrize("path", READ_PATHS)
def test_read_paths_always_allowed(readonly_on: None, path: str) -> None:
    assert ev_guard.is_allowed(path)
    assert ev_guard.is_allowed(path + "/")
    assert ev_guard.is_allowed(path + "?serviceId=svc_inst_007")


@pytest.mark.parametrize("path", WRITE_PATHS)
def test_write_paths_blocked_when_readonly(readonly_on: None, path: str) -> None:
    assert not ev_guard.is_allowed(path)


@pytest.mark.parametrize("path", WRITE_PATHS)
def test_write_paths_allowed_when_opened(readonly_off: None, path: str) -> None:
    assert ev_guard.is_allowed(path)


def test_prefix_tricks_do_not_pass(readonly_on: None) -> None:
    assert not ev_guard.is_allowed("/api/service/health/../payment/charge")
    assert not ev_guard.is_allowed("/api/service/healthcheck")
    assert not ev_guard.is_allowed("/api/service/metadata-extra")


def test_block_logs_only_keys_never_values(readonly_on: None, caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.WARNING, logger="st3d.ev_guard")
    res = ev_guard.block("POST", "/api/service/payment/authorize", {"rfid": "CARD-SECRET-UID", "pin": "4711"})
    assert res == {"dryRun": True, "blocked": True, "method": "POST", "path": "/api/service/payment/authorize"}
    text = caplog.text
    assert "CARD-SECRET-UID" not in text and "4711" not in text
    assert "rfid" in text and "pin" in text
