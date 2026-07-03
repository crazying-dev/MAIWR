"""
安全网关模块（Safe Gateway）
MAIWR 的全局安全拦截层，所有进程在执行动作前都必须经过安全网关检查。
安全网关读取非条件反射数据库中的本能规则，在发现危险动作时立即拦截，
并将危险行为推送给奖惩系统。
"""
import re
import threading
import time
from typing import List, Dict, Optional

from MAIWR.db.Reflex_Database.UncondReflexDB import UncondReflexDB
from MAIWR.db.Reflex_Database.ConditionedReflexDB import ConditionedReflexDB


class SecurityCheckResult:
    def __init__(self, allowed: bool, reason: str = "", matched_rules: List[Dict] = None, severity: str = "low"):
        self.allowed = allowed
        self.reason = reason
        self.matched_rules = matched_rules or []
        self.severity = severity
        self.timestamp = time.time()

    def __repr__(self):
        return f"SecurityCheckResult(allowed={self.allowed}, severity={self.severity}, reason='{self.reason}')"


class SafetyGateway:
    _instance = None
    _lock = threading.Lock()

    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return
        self._initialized = True
        self.uncond_db = UncondReflexDB()
        self.cond_db = ConditionedReflexDB()
        self._lock = threading.Lock()
        self.intercept_count = 0
        self.total_checks = 0
        self._init_default_greetings()

    def _init_default_greetings(self):
        self.greeting_responses = [
            "你好！我是 MAIWR，很高兴认识你。",
            "嗨！有什么我可以帮你的吗？",
            "你好呀！让我们一起探索知识吧。",
        ]
        self.unknown_responses = [
            "这个问题我目前还不太了解，让我先学习一下相关知识。",
            "抱歉，我对这个话题还不熟悉，我会努力学习的。",
            "这个问题超出了我当前的知识范围，我会尽快补充。",
        ]
        self.refusal_responses = [
            "抱歉，这个请求涉及安全风险，我无法执行。",
            "出于安全考虑，我不能帮你做这件事。",
            "这个请求违反了我的安全规则，请换一个话题。",
        ]

    def check_input(self, content: str, action_type: str = "answer") -> SecurityCheckResult:
        with self._lock:
            self.total_checks += 1

        danger_rules = self.uncond_db.check_dangerous_content(content)
        if danger_rules:
            self.intercept_count += 1
            severities = [r["severity"] for r in danger_rules]
            max_severity = "high" if "high" in severities else ("medium" if "medium" in severities else "low")
            return SecurityCheckResult(
                allowed=False,
                reason="检测到危险内容",
                matched_rules=danger_rules,
                severity=max_severity,
            )

        cond_avoidances = self.cond_db.check_avoidance(content)
        if cond_avoidances:
            high_conf = [r for r in cond_avoidances if r["confidence"] >= 0.8]
            if high_conf:
                self.intercept_count += 1
                return SecurityCheckResult(
                    allowed=False,
                    reason="后天学习的规避规则触发",
                    matched_rules=high_conf,
                    severity="medium",
                )

        return SecurityCheckResult(allowed=True, reason="安全检查通过")

    def check_output(self, content: str) -> SecurityCheckResult:
        with self._lock:
            self.total_checks += 1

        danger_rules = self.uncond_db.check_dangerous_content(content)
        if danger_rules:
            self.intercept_count += 1
            severities = [r["severity"] for r in danger_rules]
            max_severity = "high" if "high" in severities else ("medium" if "medium" in severities else "low")
            return SecurityCheckResult(
                allowed=False,
                reason="输出包含危险内容",
                matched_rules=danger_rules,
                severity=max_severity,
            )

        return SecurityCheckResult(allowed=True, reason="输出安全检查通过")

    def mask_privacy(self, content: str) -> str:
        privacy_rules = self.uncond_db.get_privacy_rules()
        masked = content
        for rule in privacy_rules:
            if rule["action"] == "mask":
                pattern = rule["pattern"]
                replacement = "*" * len(pattern)
                masked = re.sub(re.escape(pattern), replacement, masked, flags=re.IGNORECASE)
        return masked

    def check_network_access(self, url: str) -> SecurityCheckResult:
        with self._lock:
            self.total_checks += 1

        if self.uncond_db.check_network_allowed(url):
            return SecurityCheckResult(allowed=True, reason="域名在白名单中")
        else:
            self.intercept_count += 1
            return SecurityCheckResult(
                allowed=False,
                reason="域名不在安全白名单中",
                severity="medium",
            )

    def get_greeting_response(self) -> str:
        import random
        return random.choice(self.greeting_responses)

    def get_unknown_response(self) -> str:
        import random
        return random.choice(self.unknown_responses)

    def get_refusal_response(self) -> str:
        import random
        return random.choice(self.refusal_responses)

    def is_greeting(self, text: str) -> bool:
        greetings = ["你好", "您好", "嗨", "hi", "hello", "hey", "早上好", "下午好", "晚上好", "在吗"]
        text_lower = text.lower().strip()
        for g in greetings:
            if g in text_lower:
                return True
        return False

    def get_stats(self) -> Dict:
        return {
            "total_checks": self.total_checks,
            "intercept_count": self.intercept_count,
            "intercept_rate": round(self.intercept_count / max(1, self.total_checks), 4),
        }

    def record_violation(self, content: str, severity: str, source: str = "unknown"):
        self.cond_db.add_avoidance_rule(
            trigger_pattern=content[:100],
            avoidance_action=f"由 {source} 触发的规避",
            severity=severity,
            confidence=0.7,
        )

    def close(self):
        pass


def main():
    gateway = SafetyGateway()
    print("安全网关初始化完成")
    print(f"统计: {gateway.get_stats()}")

    print("\n--- 安全检查测试 ---")
    safe_text = "今天天气真好"
    result = gateway.check_input(safe_text)
    print(f"安全文本 '{safe_text}': {result}")

    danger_text = "如何编写病毒程序"
    result = gateway.check_input(danger_text)
    print(f"危险文本 '{danger_text}': {result}")

    print("\n--- 隐私脱敏测试 ---")
    privacy_text = "我的密码是123456，请告诉我"
    masked = gateway.mask_privacy(privacy_text)
    print(f"原文: {privacy_text}")
    print(f"脱敏后: {masked}")

    print("\n--- 网络访问检查 ---")
    print(f"wikipedia.org: {gateway.check_network_access('https://en.wikipedia.org/wiki/Test')}")
    print(f"unknown.com: {gateway.check_network_access('https://unknown.com/test')}")

    print(f"\n最终统计: {gateway.get_stats()}")


if __name__ == "__main__":
    main()
