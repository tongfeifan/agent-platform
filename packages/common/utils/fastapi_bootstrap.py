import asyncio
import logging
import os
from contextlib import asynccontextmanager
from typing import Callable

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse


def init_sentry_from_env(*, dsn_env_vars: tuple[str, ...]) -> bool:
    dsn = None
    for key in dsn_env_vars:
        value = os.getenv(key, "").strip()
        if value:
            dsn = value
            break
    if not dsn:
        return False

    import sentry_sdk

    send_default_pii = os.getenv("SENTRY_SEND_DEFAULT_PII", "false").strip().lower() in {"1", "true", "yes", "y", "on"}
    environment = os.getenv("SENTRY_ENVIRONMENT", "").strip() or None
    release = os.getenv("SENTRY_RELEASE", "").strip() or None
    debug = os.getenv("SENTRY_DEBUG", "false").strip().lower() in {"1", "true", "yes", "y", "on"}
    enable_logs = os.getenv("SENTRY_ENABLE_LOGS", "false").strip().lower() in {"1", "true", "yes", "y", "on"}

    def _parse_rate(name: str, default: float) -> float:
        raw = os.getenv(name, "").strip()
        if not raw:
            return default
        try:
            return float(raw)
        except ValueError:
            return default

    traces_sample_rate = _parse_rate("SENTRY_TRACES_SAMPLE_RATE", 0.0)
    profiles_sample_rate = _parse_rate("SENTRY_PROFILES_SAMPLE_RATE", 0.0)

    sentry_sdk.init(
        dsn=dsn,
        send_default_pii=send_default_pii,
        environment=environment,
        release=release,
        debug=debug,
        traces_sample_rate=traces_sample_rate,
        profiles_sample_rate=profiles_sample_rate,
        enable_logs=enable_logs,
    )
    return True


def create_migration_lifespan(*, init_db: Callable[[], None], logger: logging.Logger):
    async def _run_init_db_in_background() -> None:
        try:
            await asyncio.to_thread(init_db)
            logger.info("Database initialization (migrations) finished")
        except Exception:
            logger.exception("Database initialization (migrations) failed")

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        migrations_mode = os.getenv("DB_MIGRATIONS_MODE", "blocking").strip().lower()
        if migrations_mode in {"background", "async", "non-blocking", "nonblocking"}:
            logger.info("DB migrations mode=background (will run in background task)")
            asyncio.create_task(_run_init_db_in_background())
        else:
            logger.info("DB migrations mode=blocking (will run before startup completes)")
            init_db()
        yield

    return lifespan


def install_unhandled_exception_handler(*, app: FastAPI, logger: logging.Logger) -> None:
    @app.exception_handler(Exception)
    async def _unhandled_exception_handler(request: Request, exc: Exception):
        trace_id = getattr(request.state, "trace_id", None)
        logger.exception("Unhandled exception: %s %s (trace_id=%s)", request.method, request.url.path, trace_id)
        try:
            import sentry_sdk

            sentry_sdk.set_tag("trace_id", trace_id)
            sentry_sdk.capture_exception(exc)
        except Exception:
            # Never fail the exception handler due to Sentry issues.
            pass
        return JSONResponse(
            status_code=500,
            content={"detail": "Internal Server Error", "trace_id": trace_id},
        )
