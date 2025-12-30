"""Backward-compatible re-export for CloudBase auth helpers.

New code should import from `packages.common.auth.cloudbase_auth`.
"""

from packages.common.auth.cloudbase_auth import (  # noqa: F401
    CloudBaseAuthError,
    CloudBaseUserInfo,
    verify_access_token,
)
