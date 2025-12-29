import logging
import time
import httpx
from typing import Any

logger = logging.getLogger("http_client")

def log_request(request: httpx.Request) -> None:
    logging.info(f"==> [Outgoing Request] {request.method} {request.url}")

def log_response(response: httpx.Response) -> None:
    request = response.request
    logging.info(f"<== [Outgoing Response] {request.method} {request.url} - Status: {response.status_code}")

def setup_http_logging() -> None:
    """
    通过 Monkey Patch httpx 来实现全局外部请求日志记录
    """
    original_client_init = httpx.Client.__init__
    original_async_client_init = httpx.AsyncClient.__init__

    def patched_client_init(self: httpx.Client, *args: Any, **kwargs: Any) -> None:
        if "event_hooks" not in kwargs:
            kwargs["event_hooks"] = {"request": [log_request], "response": [log_response]}
        else:
            if "request" not in kwargs["event_hooks"]:
                kwargs["event_hooks"]["request"] = [log_request]
            else:
                kwargs["event_hooks"]["request"].append(log_request)
            
            if "response" not in kwargs["event_hooks"]:
                kwargs["event_hooks"]["response"] = [log_response]
            else:
                kwargs["event_hooks"]["response"].append(log_response)
        
        original_client_init(self, *args, **kwargs)

    def patched_async_client_init(self: httpx.AsyncClient, *args: Any, **kwargs: Any) -> None:
        if "event_hooks" not in kwargs:
            kwargs["event_hooks"] = {"request": [log_request], "response": [log_response]}
        else:
            if "request" not in kwargs["event_hooks"]:
                kwargs["event_hooks"]["request"] = [log_request]
            else:
                kwargs["event_hooks"]["request"].append(log_request)
            
            if "response" not in kwargs["event_hooks"]:
                kwargs["event_hooks"]["response"] = [log_response]
            else:
                kwargs["event_hooks"]["response"].append(log_response)
        
        original_async_client_init(self, *args, **kwargs)

    httpx.Client.__init__ = patched_client_init
    httpx.AsyncClient.__init__ = patched_async_client_init
    logging.info("Global HTTP client logging initialized")

