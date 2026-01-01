import logging
import os
import time
from dataclasses import dataclass
from typing import Any, Iterable, Optional

import httpx
import json

logger = logging.getLogger("http_client")

def log_request(request: httpx.Request) -> None:
    logger.info("==> [Outgoing Request] %s %s", request.method, request.url)

def log_response(response: httpx.Response) -> None:
    request = response.request
    logger.info(
        "<== [Outgoing Response] %s %s - Status: %s",
        request.method,
        request.url,
        response.status_code,
    )

@dataclass(frozen=True)
class _HTTPLogConfig:
    log_headers: bool
    log_body: bool
    body_max_bytes: int


_SENSITIVE_HEADER_KEYS: set[str] = {
    "authorization",
    "cookie",
    "set-cookie",
    "proxy-authorization",
    "x-api-key",
    "x-auth-token",
}

_SENSITIVE_JSON_KEY_FRAGMENTS: tuple[str, ...] = (
    "authorization",
    "token",
    "access_token",
    "refresh_token",
    "api_key",
    "apikey",
    "secret",
    "password",
    "passwd",
)


def _load_http_log_config() -> _HTTPLogConfig:
    # 默认不记录 headers/body，避免误打敏感数据；需要时可通过环境变量显式开启
    log_headers = os.getenv("HTTP_LOG_HEADERS", "false").strip().lower() in {"1", "true", "yes", "y", "on"}
    log_body = os.getenv("HTTP_LOG_BODY", "false").strip().lower() in {"1", "true", "yes", "y", "on"}
    body_max_bytes_str = os.getenv("HTTP_LOG_BODY_MAX_BYTES", "4096").strip()
    try:
        body_max_bytes = max(0, int(body_max_bytes_str))
    except ValueError:
        body_max_bytes = 4096
    return _HTTPLogConfig(log_headers=log_headers, log_body=log_body, body_max_bytes=body_max_bytes)


def _iter_header_items(headers: httpx.Headers) -> Iterable[tuple[str, str]]:
    for key, value in headers.multi_items():
        yield key, value


def _format_headers(headers: httpx.Headers) -> str:
    parts: list[str] = []
    for key, value in _iter_header_items(headers):
        if key.lower() in _SENSITIVE_HEADER_KEYS:
            parts.append(f"{key}: <redacted>")
        else:
            parts.append(f"{key}: {value}")
    return "\n".join(parts)


def _guess_is_textual(content_type: Optional[str]) -> bool:
    if not content_type:
        return False
    ct = content_type.lower()
    return (
        ct.startswith("text/")
        or "application/json" in ct
        or "application/xml" in ct
        or "application/x-www-form-urlencoded" in ct
        or "application/javascript" in ct
    )


def _truncate_bytes(data: bytes, max_bytes: int) -> tuple[bytes, bool]:
    if max_bytes <= 0:
        return b"", True
    if len(data) <= max_bytes:
        return data, False
    return data[:max_bytes], True


def _looks_sensitive_json_key(key: str) -> bool:
    lowered = key.lower()
    return any(fragment in lowered for fragment in _SENSITIVE_JSON_KEY_FRAGMENTS)


def _redact_json(value: Any) -> Any:
    if isinstance(value, dict):
        out: dict[str, Any] = {}
        for k, v in value.items():
            if isinstance(k, str) and _looks_sensitive_json_key(k):
                out[k] = "<redacted>"
            else:
                out[k] = _redact_json(v)
        return out
    if isinstance(value, list):
        return [_redact_json(v) for v in value]
    return value


def _format_body_bytes(data: bytes, content_type: Optional[str], max_bytes: int) -> str:
    if not data:
        return ""

    truncated_data, truncated = _truncate_bytes(data, max_bytes)

    if _guess_is_textual(content_type):
        text = truncated_data.decode("utf-8", errors="replace")
        if (not truncated) and content_type and "application/json" in content_type.lower():
            try:
                parsed = json.loads(text)
                redacted = _redact_json(parsed)
                return json.dumps(redacted, ensure_ascii=False)
            except Exception:
                pass
        if truncated:
            return f"{text}\n<... truncated, total={len(data)} bytes ...>"
        return text

    if truncated:
        return f"<{len(data)} bytes binary; truncated>"
    return f"<{len(data)} bytes binary omitted>"


def _get_request_body_bytes(request: httpx.Request) -> Optional[bytes]:
    """
    不破坏请求发送：如果是 streaming body，就跳过。
    """
    stream = getattr(request, "stream", None)
    if stream is not None and not isinstance(stream, (httpx.ByteStream, httpx.AsyncByteStream)):
        return None
    try:
        return request.content
    except Exception:
        return None


def _get_response_body_bytes(response: httpx.Response) -> Optional[bytes]:
    try:
        return response.content
    except Exception:
        return None

def setup_http_logging() -> None:
    """
    通过 Monkey Patch httpx 来实现全局外部请求日志记录。

    注意：
    - 之前 patch `Client.__init__` 只对“之后新建”的 client 生效；
      如果某些 client 在 import 时已创建，就不会有任何日志。
    - 这里 patch `send()`，对已有/未来所有 client 实例都生效。
    """
    if getattr(setup_http_logging, "_patched", False):
        return

    cfg = _load_http_log_config()

    original_client_send = httpx.Client.send
    original_async_client_send = httpx.AsyncClient.send

    def patched_client_send(
        self: httpx.Client,
        request: httpx.Request,
        *args: Any,
        **kwargs: Any,
    ) -> httpx.Response:
        start = time.perf_counter()
        log_request(request)
        if cfg.log_headers:
            logger.info("[Outgoing Request Headers]\n%s", _format_headers(request.headers))
        if cfg.log_body:
            req_body = _get_request_body_bytes(request)
            if req_body is None:
                logger.info("[Outgoing Request Body]\n<streaming body omitted>")
            else:
                logger.info(
                    "[Outgoing Request Body]\n%s",
                    _format_body_bytes(req_body, request.headers.get("content-type"), cfg.body_max_bytes),
                )
        try:
            response = original_client_send(self, request, *args, **kwargs)
        except Exception:
            elapsed_ms = (time.perf_counter() - start) * 1000
            logger.exception(
                "<!! [Outgoing Error] %s %s - Time: %.2fms",
                request.method,
                request.url,
                elapsed_ms,
            )
            raise
        elapsed_ms = (time.perf_counter() - start) * 1000
        logger.info(
            "<== [Outgoing Response] %s %s - Status: %s - Time: %.2fms",
            request.method,
            request.url,
            response.status_code,
            elapsed_ms,
        )
        if cfg.log_headers:
            logger.info("[Outgoing Response Headers]\n%s", _format_headers(response.headers))
        if cfg.log_body:
            resp_body = _get_response_body_bytes(response) or b""
            logger.info(
                "[Outgoing Response Body]\n%s",
                _format_body_bytes(resp_body, response.headers.get("content-type"), cfg.body_max_bytes),
            )
        return response

    async def patched_async_client_send(
        self: httpx.AsyncClient,
        request: httpx.Request,
        *args: Any,
        **kwargs: Any,
    ) -> httpx.Response:
        start = time.perf_counter()
        log_request(request)
        if cfg.log_headers:
            logger.info("[Outgoing Request Headers]\n%s", _format_headers(request.headers))
        if cfg.log_body:
            req_body = _get_request_body_bytes(request)
            if req_body is None:
                logger.info("[Outgoing Request Body]\n<streaming body omitted>")
            else:
                logger.info(
                    "[Outgoing Request Body]\n%s",
                    _format_body_bytes(req_body, request.headers.get("content-type"), cfg.body_max_bytes),
                )
        try:
            response = await original_async_client_send(self, request, *args, **kwargs)
        except Exception:
            elapsed_ms = (time.perf_counter() - start) * 1000
            logger.exception(
                "<!! [Outgoing Error] %s %s - Time: %.2fms",
                request.method,
                request.url,
                elapsed_ms,
            )
            raise
        elapsed_ms = (time.perf_counter() - start) * 1000
        logger.info(
            "<== [Outgoing Response] %s %s - Status: %s - Time: %.2fms",
            request.method,
            request.url,
            response.status_code,
            elapsed_ms,
        )
        if cfg.log_headers:
            logger.info("[Outgoing Response Headers]\n%s", _format_headers(response.headers))
        if cfg.log_body:
            resp_body = _get_response_body_bytes(response) or b""
            logger.info(
                "[Outgoing Response Body]\n%s",
                _format_body_bytes(resp_body, response.headers.get("content-type"), cfg.body_max_bytes),
            )
        return response

    httpx.Client.send = patched_client_send
    httpx.AsyncClient.send = patched_async_client_send
    setattr(setup_http_logging, "_patched", True)
    logger.info("Global HTTP client logging initialized")
