"""
安全模块（Safe Module）
包含全局安全网关、安全检查、隐私保护等功能。
MAIWR 的所有进程在执行动作前都必须经过安全网关。
"""
from MAIWR.safe.gateway import SafetyGateway, SecurityCheckResult
import threading


def main():
    gateway = SafetyGateway()
    print("安全模块初始化完成")
    print(f"网关统计: {gateway.get_stats()}")


__all__ = ["SafetyGateway", "SecurityCheckResult"]
