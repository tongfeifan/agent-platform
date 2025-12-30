"""CloudBase 身份认证验证模块

用于验证 CloudBase accessToken 并获取用户信息
"""
from dataclasses import dataclass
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
    pass


def verify_access_token(access_token: str) -> CloudBaseUserInfo:
    """
    验证 CloudBase accessToken 并获取用户信息
    
    Args:
        access_token: CloudBase accessToken
        
    Returns:
        CloudBaseUserInfo: 用户信息
        
    Raises:
        CloudBaseAuthError: 认证失败时抛出
    """
    env = get_cloudbase_env()
    region = get_cloudbase_region()
    
    # CloudBase 身份认证网关：获取当前登录用户信息
    # 文档：GET https://{envId}.api.tcloudbasegateway.com/auth/v1/user/me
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
        except ValueError as e:
            # 常见场景：系统代理环境变量格式错误，httpx 在解析 proxy 时抛 ValueError（例如 Invalid port）
            data = _fetch_current_user(trust_env=False, auth_mode="bearer", method="GET")
        except Exception as e:
            # 兜底：如果异常信息明确是 proxy 解析问题，也进行一次无代理重试
            if "Invalid port" in str(e) or "proxy" in str(e).lower():
                data = _fetch_current_user(trust_env=False, auth_mode="bearer", method="GET")
            else:
                raise

        # 从响应中提取用户信息
        # 文档示例字段为 sub / user_id（并非 uid）。这里兼容三种字段。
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

        # email_obj: object | None = data.get("email")
        phone_obj: object | None = data.get("phone_number")
        name_obj: object | None = data.get("name")
        created_at_obj: object | None = data.get("created_at")

        created_at: str | None = created_at_obj if isinstance(created_at_obj, str) else None
        nick_name: str | None = name_obj if isinstance(name_obj, str) else None

        return CloudBaseUserInfo(
            uid=user_identifier,
            # email=email_obj if isinstance(email_obj, str) else None,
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

