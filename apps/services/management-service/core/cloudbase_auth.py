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
    created_at: Optional[int] = None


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
    
    url = f"https://{env}.{region}.tcb-api.tencentcloudapi.com/auth/v1/user/current"
    
    headers = {
        "Authorization": access_token,
    }
    
    try:
        with httpx.Client(timeout=10.0) as client:
            response = client.get(url, headers=headers)
            response.raise_for_status()
            
            data = response.json()
            
            # 从响应中提取用户信息
            uid = data.get("uid")
            if not uid:
                raise CloudBaseAuthError("Missing uid in response")
            
            return CloudBaseUserInfo(
                uid=uid,
                email=data.get("email"),
                phone_number=data.get("phone_number"),
                created_at=data.get("created_at"),
            )
    except httpx.HTTPStatusError as e:
        if e.response.status_code == 401:
            raise CloudBaseAuthError("Invalid access token") from e
        raise CloudBaseAuthError(f"HTTP error: {e.response.status_code}") from e
    except httpx.RequestError as e:
        raise CloudBaseAuthError(f"Request failed: {str(e)}") from e
    except Exception as e:
        raise CloudBaseAuthError(f"Unexpected error: {str(e)}") from e

