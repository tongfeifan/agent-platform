"""安全相关工具函数

注意：JWT 相关函数已移除，现在使用 CloudBase 身份认证
"""
import bcrypt


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """
    验证密码（保留用于向后兼容，但新系统不再使用密码登录）
    
    注意：此函数仅用于向后兼容，新的认证系统使用 CloudBase
    """
    if not hashed_password:
        return False
    return bcrypt.checkpw(plain_password.encode("utf-8"), hashed_password.encode("utf-8"))


def get_password_hash(password: str) -> str:
    """
    获取密码哈希（保留用于向后兼容，但新系统不再使用密码登录）
    
    注意：此函数仅用于向后兼容，新的认证系统使用 CloudBase
    """
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")

