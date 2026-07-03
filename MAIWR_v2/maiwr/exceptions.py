"""MAIWR 自定义异常"""


class MAIWRException(Exception):
    """MAIWR 基础异常"""
    pass


class DatabaseError(MAIWRException):
    """数据库操作异常"""
    pass


class DatabaseConnectionError(DatabaseError):
    """数据库连接异常"""
    pass


class SecurityViolation(MAIWRException):
    """安全违规异常 - 被安全网关拦截时抛出"""

    def __init__(self, reason: str, severity: str = "medium", matched_rules: list = None):
        self.reason = reason
        self.severity = severity
        self.matched_rules = matched_rules or []
        super().__init__(f"[{severity.upper()}] {reason}")


class ProcessError(MAIWRException):
    """进程运行时异常"""
    pass


class ProcessNotRunningError(ProcessError):
    """进程未运行"""
    pass


class ConfigurationError(MAIWRException):
    """配置异常"""
    pass
