"""Check persisted request logs without logging query values."""

import logging

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from api.logging_setup import configure_logging, log_request


@pytest.fixture
def log_file(tmp_path, monkeypatch):
    monkeypatch.setenv("NBA_LOG_DIR", str(tmp_path))
    monkeypatch.setenv("NBA_LOG_LEVEL", "DEBUG")
    configure_logging()
    yield tmp_path / "nba.log"
    logger = logging.getLogger("nba_dashboard")
    for handler in list(logger.handlers):
        handler.close()
        logger.removeHandler(handler)


def test_logging_configuration_does_not_duplicate_records(log_file):
    configure_logging()
    logging.getLogger("nba_dashboard").info("one configuration record")
    contents = log_file.read_text()
    assert contents.count("one configuration record") == 1
    assert "INFO nba_dashboard" in contents


def test_request_log_records_status_and_duration_without_query_values(log_file):
    app = FastAPI()
    app.middleware("http")(log_request)

    @app.get("/probe")
    def probe():
        return {"ok": True}

    with TestClient(app) as client:
        assert client.get("/probe?private=do-not-log-this").status_code == 200
        assert client.get("/missing").status_code == 404
    contents = log_file.read_text()
    assert "method=GET path=/probe status=200 duration_ms=" in contents
    assert "path=/missing status=404" in contents
    assert "do-not-log-this" not in contents
    assert "private=" not in contents


def test_unhandled_error_is_logged_and_still_returns_500(log_file):
    app = FastAPI()
    app.middleware("http")(log_request)

    @app.get("/broken")
    def broken():
        raise RuntimeError("private-error-detail")

    with TestClient(app, raise_server_exceptions=False) as client:
        assert client.get("/broken").status_code == 500
    contents = log_file.read_text()
    assert "request_failed method=GET path=/broken" in contents
    assert "error_type=RuntimeError" in contents
    assert "private-error-detail" not in contents


def test_cache_debug_logs_show_hit_miss_and_expiry(log_file):
    from api.cache import ResponseCache

    now = [0]
    cache = ResponseCache(ttl=1, clock=lambda: now[0])
    assert cache.get_or_compute("secret-key", lambda: 1) == 1
    assert cache.get_or_compute("secret-key", lambda: 2) == 1
    now[0] = 2
    assert cache.get_or_compute("secret-key", lambda: 3) == 3
    contents = log_file.read_text()
    assert "cache_miss" in contents
    assert "cache_hit" in contents
    assert "cache_expired" in contents
    assert "secret-key" not in contents


def test_database_failure_is_written_to_the_application_log(log_file, monkeypatch, tmp_path):
    from fastapi import HTTPException
    from api.storage import fetch_rows

    monkeypatch.setenv("NBA_DB_PATH", str(tmp_path / "missing.sqlite3"))
    with pytest.raises(HTTPException) as error:
        fetch_rows("SELECT 1")
    assert error.value.status_code == 503
    assert "Database query failed" in log_file.read_text()
