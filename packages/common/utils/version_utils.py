"""版本号工具类"""

import re
from typing import Optional, Tuple


class VersionUtils:
    """版本号工具类
    
    版本号格式：X.Y.Z
    - X.Y: 正式版号（Major.Minor）
    - Z: 调试版号（Debug）
    
    规则：
    - 调试版本：Z+1（Z 可以无限增加）
    - 正式版本：Y+1，Z=0（Y 可以无限增加）
    - 如果高位增加，低位清零（手动指定版本时）
    - 版本号只能递增，不能降级
    """
    
    VERSION_PATTERN = re.compile(r'^(\d+)\.(\d+)\.(\d+)$')
    
    @staticmethod
    def parse_version(version: str) -> Optional[Tuple[int, int, int]]:
        """解析版本号
        
        Args:
            version: 版本号字符串，格式为 X.Y.Z
            
        Returns:
            (major, minor, debug) 元组，如果格式无效返回 None
        """
        match = VersionUtils.VERSION_PATTERN.match(version)
        if not match:
            return None
        return (int(match.group(1)), int(match.group(2)), int(match.group(3)))
    
    @staticmethod
    def format_version(major: int, minor: int, debug: int) -> str:
        """格式化版本号
        
        Args:
            major: 主版本号
            minor: 次版本号
            debug: 调试版本号
            
        Returns:
            格式化的版本号字符串
        """
        return f"{major}.{minor}.{debug}"
    
    @staticmethod
    def compare_versions(version1: str, version2: str) -> int:
        """比较两个版本号
        
        Args:
            version1: 第一个版本号
            version2: 第二个版本号
            
        Returns:
            -1 如果 version1 < version2
            0 如果 version1 == version2
            1 如果 version1 > version2
            如果格式无效返回 0
        """
        parsed1 = VersionUtils.parse_version(version1)
        parsed2 = VersionUtils.parse_version(version2)
        
        if parsed1 is None or parsed2 is None:
            return 0
        
        major1, minor1, debug1 = parsed1
        major2, minor2, debug2 = parsed2
        
        # 先比较 X
        if major1 < major2:
            return -1
        elif major1 > major2:
            return 1
        
        # X 相等，比较 Y
        if minor1 < minor2:
            return -1
        elif minor1 > minor2:
            return 1
        
        # X 和 Y 都相等，比较 Z
        if debug1 < debug2:
            return -1
        elif debug1 > debug2:
            return 1
        
        return 0
    
    @staticmethod
    def is_version_greater(new_version: str, current_version: str) -> bool:
        """检查新版本号是否大于当前版本号
        
        Args:
            new_version: 新版本号
            current_version: 当前版本号
            
        Returns:
            如果新版本号大于当前版本号返回 True
        """
        return VersionUtils.compare_versions(new_version, current_version) > 0
    
    @staticmethod
    def increment_debug_version(version: str) -> Optional[str]:
        """递增调试版本号（Z+1）
        
        规则：Z+1，X 和 Y 不变
        
        Args:
            version: 当前版本号
            
        Returns:
            新的版本号，如果格式无效返回 None
        """
        parsed = VersionUtils.parse_version(version)
        if parsed is None:
            return None
        
        major, minor, debug = parsed
        debug += 1
        
        return VersionUtils.format_version(major, minor, debug)
    
    @staticmethod
    def increment_release_version(version: str) -> Optional[str]:
        """递增正式版本号（Y+1，Z=0）
        
        规则：Y+1，Z=0，X 不变
        
        Args:
            version: 当前版本号
            
        Returns:
            新的版本号，如果格式无效返回 None
        """
        parsed = VersionUtils.parse_version(version)
        if parsed is None:
            return None
        
        major, minor, debug = parsed
        minor += 1
        debug = 0  # 正式版本，Z 清零
        
        return VersionUtils.format_version(major, minor, debug)
    
    @staticmethod
    def get_next_debug_version(current_version: Optional[str]) -> str:
        """获取下一个调试版本号
        
        Args:
            current_version: 当前版本号，如果为 None 则返回 "1.0.0"
            
        Returns:
            下一个调试版本号
        """
        if not current_version:
            return "1.0.0"
        
        next_version = VersionUtils.increment_debug_version(current_version)
        if next_version is None:
            return "1.0.0"
        return next_version
    
    @staticmethod
    def get_next_release_version(current_version: Optional[str]) -> str:
        """获取下一个正式版本号
        
        Args:
            current_version: 当前版本号，如果为 None 则返回 "1.0.0"
            
        Returns:
            下一个正式版本号
        """
        if not current_version:
            return "1.0.0"
        
        next_version = VersionUtils.increment_release_version(current_version)
        if next_version is None:
            return "1.0.0"
        return next_version
    
    @staticmethod
    def validate_version(version: str) -> bool:
        """验证版本号格式
        
        Args:
            version: 版本号字符串
            
        Returns:
            是否为有效格式
        """
        return VersionUtils.parse_version(version) is not None
    
    @staticmethod
    def validate_version_upgrade(new_version: str, current_version: Optional[str]) -> tuple[bool, Optional[str]]:
        """验证版本号升级是否有效
        
        检查新版本号是否大于当前版本号（不能降级）
        
        Args:
            new_version: 新版本号
            current_version: 当前版本号，如果为 None 则任何版本都有效
            
        Returns:
            (is_valid, error_message) 元组
            is_valid: 是否有效
            error_message: 错误信息，如果有效则为 None
        """
        if not VersionUtils.validate_version(new_version):
            return (False, f"Invalid version format: {new_version}. Expected format: X.Y.Z")
        
        if current_version is None:
            return (True, None)
        
        if not VersionUtils.validate_version(current_version):
            return (False, f"Invalid current version format: {current_version}")
        
        if not VersionUtils.is_version_greater(new_version, current_version):
            return (False, f"New version {new_version} must be greater than current version {current_version}")
        
        return (True, None)

