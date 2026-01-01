"""CloudBase 身份认证验证模块

用于验证 CloudBase accessToken 并获取用户信息。
"""

from dataclasses import dataclass
import os
import threading
import time
from typing import Optional

import httpx

from packages.common.config.env import get_cloudbase_env, get_cloudbase_region


@dataclass
class CloudBaseUserInfo:
    """CloudBase 用户信息"""

    uid: str
    email: Optional[str] = None
    phone_number: Optional[str] = None
    nick_name: Optional[str] = None
    created_at: Optional[str] = None


class CloudBaseAuthError(Exception):
    """CloudBase 认证错误"""


_CACHE_TTL_SECONDS = float(os.getenv("CLOUDBASE_TOKEN_CACHE_TTL_SECONDS", "30").strip() or "30")
_CACHE_MAX_SIZE = int(os.getenv("CLOUDBASE_TOKEN_CACHE_MAX_SIZE", "2048").strip() or "2048")
_TOKEN_CACHE: dict[str, tuple[CloudBaseUserInfo, float]] = {}
_TOKEN_CACHE_LOCK = threading.Lock()


def get_cached_user_info(access_token: str) -> CloudBaseUserInfo | None:
    if _CACHE_TTL_SECONDS <= 0:
        return None
    now = time.monotonic()
    with _TOKEN_CACHE_LOCK:
        cached = _TOKEN_CACHE.get(access_token)
        if not cached:
            return None
        user_info, expires_at = cached
        if expires_at <= now:
            _TOKEN_CACHE.pop(access_token, None)
            return None
        return user_info


def put_cached_user_info(access_token: str, user_info: CloudBaseUserInfo) -> None:
    if _CACHE_TTL_SECONDS <= 0 or _CACHE_MAX_SIZE <= 0:
        return
    now = time.monotonic()
    expires_at = now + _CACHE_TTL_SECONDS
    with _TOKEN_CACHE_LOCK:
        if len(_TOKEN_CACHE) >= _CACHE_MAX_SIZE:
            # Opportunistic cleanup; keep it simple.
            expired_keys = [k for k, (_, exp) in _TOKEN_CACHE.items() if exp <= now]
            for k in expired_keys:
                _TOKEN_CACHE.pop(k, None)
            if len(_TOKEN_CACHE) >= _CACHE_MAX_SIZE:
                _TOKEN_CACHE.pop(next(iter(_TOKEN_CACHE)), None)
        _TOKEN_CACHE[access_token] = (user_info, expires_at)


def verify_access_token(access_token: str) -> CloudBaseUserInfo:
    """验证 CloudBase accessToken 并获取用户信息。"""

    env = get_cloudbase_env()
    _ = get_cloudbase_region()

    url = f"https://{env}.api.tcloudbasegateway.com/auth/v1/user/me"

    def _auth_header_value(*, auth_mode: str) -> str:
        if auth_mode == "bearer":
            return f"Bearer {access_token}"
        return access_token

    def _fetch_current_user(*, trust_env: bool, auth_mode: str, method: str) -> dict[str, object]:
        headers = {"Authorization": _auth_header_value(auth_mode=auth_mode)}
        with httpx.Client(timeout=10.0, trust_env=trust_env) as client:
            response = client.request(method.upper(), url, headers=headers)
            response.raise_for_status()
            parsed: object = response.json()
            if not isinstance(parsed, dict):
                raise CloudBaseAuthError("Unexpected CloudBase response type")
            return parsed

    try:
        try:
            data = _fetch_current_user(trust_env=True, auth_mode="bearer", method="GET")
        except ValueError:
            data = _fetch_current_user(trust_env=False, auth_mode="bearer", method="GET")
        except Exception as e:
            if "Invalid port" in str(e) or "proxy" in str(e).lower():
                data = _fetch_current_user(trust_env=False, auth_mode="bearer", method="GET")
            else:
                raise

        sub_obj: object | None = data.get("sub")
        user_id_obj: object | None = data.get("user_id")
        uid_obj: object | None = data.get("uid")

        user_identifier: str | None = None
        if isinstance(sub_obj, str) and sub_obj:
            user_identifier = sub_obj
        elif isinstance(user_id_obj, str) and user_id_obj:
            user_identifier = user_id_obj
        elif isinstance(uid_obj, str) and uid_obj:
            user_identifier = uid_obj

        if not user_identifier:
            raise CloudBaseAuthError("Missing user identifier in response")

        phone_obj: object | None = data.get("phone_number")
        name_obj: object | None = data.get("name")
        created_at_obj: object | None = data.get("created_at")

        created_at: str | None = created_at_obj if isinstance(created_at_obj, str) else None
        nick_name: str | None = name_obj if isinstance(name_obj, str) else None

        return CloudBaseUserInfo(
            uid=user_identifier,
            phone_number=phone_obj if isinstance(phone_obj, str) else None,
            nick_name=nick_name,
            created_at=created_at,
        )
    except httpx.HTTPStatusError as e:
        if e.response.status_code == 401:
            raise CloudBaseAuthError("Invalid access token") from e
        raise CloudBaseAuthError(f"HTTP error: {e.response.status_code}") from e
    except httpx.RequestError as e:
        raise CloudBaseAuthError(f"Request failed: {str(e)}") from e
    except Exception as e:
        raise CloudBaseAuthError(f"Unexpected error: {str(e)}") from e
