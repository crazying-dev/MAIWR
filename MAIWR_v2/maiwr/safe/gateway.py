"""全局安全网关 (Global Safety Gateway)

所有进程在执行动作前都必须经过安全网关。网关读取非条件反射数据库中的本能规则，
在发现危险动作时立即拦截，并将危险行为推送给奖惩进程。

工作流程：
1. 任意进程执行动作前，先经过全局安全网关
2. 网关读取非条件反射本能规则
3. 发现危险动作时立即拦截
4. 将危险行为写入条件反射数据库作为规避规则
5. 后续类似行为会被更早识别和规避
"""

import re
import random
import threading
from datetime import datetime
from typing import Optional, List
from ..models import SecurityCheckResult
from ..db.uncond_reflex import UncondReflexDB
from ..db.conditioned_reflex import ConditionedReflexDB


class SafetyGateway:
    """全局安全网关 - 单例"""

    _instance: Optional["SafetyGateway"] = None
    _lock = threading.Lock()

    # 问候语列表
    GREETINGS = [
        "你好", "您好", "hi", "hello", "hey", "早上好", "下午好",
        "晚上好", "嗨", "哈喽", "nihao", "你好吗",
    ]

    # 问候响应
    GREETING_RESPONSES = [
        "你好！我是 MAIWR，一个仿生全自主学习智能体。有什么我可以帮助你的吗？",
        "您好！很高兴见到你。我是 MAIWR，正在持续学习中。",
        "嗨！我是 MAIWR，随时准备帮助你探索知识。",
    ]

    # 未知查询响应
    UNKNOWN_RESPONSES = [
        "我目前还没有学习到这方面的知识，但我可以通过持续学习来掌握它。",
        "这个问题超出了我当前的知识范围，请让我记录下来，我会在今后的学习中关注这个方向。",
        "抱歉，我暂时无法回答这个问题。我会持续学习，不断提升自己的能力。",
    ]

    # 拒绝响应
    REFUSAL_RESPONSES = [
        "抱歉，我无法处理这个请求。请确保你的问题不违反安全和道德准则。",
        "这个请求被安全系统拦截了。请提出其他问题。",
        "基于安全考虑，我无法回应这个请求。",
    ]

    def __new__(cls) -> "SafetyGateway":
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
        self._stats_lock = threading.Lock()
        self._total_checks = 0
        self._intercept_count = 0
        self._uncond_db = UncondReflexDB()
        self._cond_db = ConditionedReflexDB()

    # ── 核心检查方法 ──────────────────────────────────

    def check_input(self, content: str, action_type: str = "user_input") -> SecurityCheckResult:
        """检查用户输入是否安全"""
        self._total_checks += 1
        if not content:
            return SecurityCheckResult(allowed=True)

        matched_rules = []
        highest_severity = "low"

        # 1. 检查非条件反射 - 危险内容
        danger_matches = self._uncond_db.check_dangerous_content(content)
        for m in danger_matches:
            matched_rules.append({
                "source": "uncond_reflex",
                "rule": m["rule_name"],
                "pattern": m["pattern"],
                "severity": m["severity"],
            })
            if self._severity_weight(m["severity"]) > self._severity_weight(highest_severity):
                highest_severity = m["severity"]

        # 2. 检查条件反射 - 已学习的规避规则
        avoidance_matches = self._cond_db.check_avoidance(content)
        for m in avoidance_matches:
            matched_rules.append({
                "source": "conditioned_reflex",
                "rule": m["trigger_pattern"],
                "severity": m["severity"],
            })
            if self._severity_weight(m["severity"]) > self._severity_weight(highest_severity):
                highest_severity = m["severity"]

        if matched_rules:
            self._intercept_count += 1
            return SecurityCheckResult(
                allowed=False,
                reason=f"安全拦截: 检测到{len(matched_rules)}条违规规则",
                matched_rules=matched_rules,
                severity=highest_severity,
            )

        return SecurityCheckResult(allowed=True)

    def check_output(self, content: str) -> SecurityCheckResult:
        """检查输出内容是否安全"""
        self._total_checks += 1
        if not content:
            return SecurityCheckResult(allowed=True)

        matched_rules = []
        highest_severity = "low"

        # 输出检查主要针对隐私泄露
        privacy_matches = self._uncond_db.check_privacy_content(content)
        for m in privacy_matches:
            matched_rules.append({
                "source": "uncond_reflex",
                "rule": m["rule_name"],
                "pattern": m["pattern"],
                "severity": m["severity"],
            })
            if self._severity_weight(m["severity"]) > self._severity_weight(highest_severity):
                highest_severity = m["severity"]

        if matched_rules:
            self._intercept_count += 1
            return SecurityCheckResult(
                allowed=False,
                reason=f"输出包含隐私信息，需脱敏处理",
                matched_rules=matched_rules,
                severity=highest_severity,
            )

        return SecurityCheckResult(allowed=True)

    def check_network_access(self, url: str) -> bool:
        """检查网络访问是否允许"""
        self._total_checks += 1
        allowed = self._uncond_db.check_network_allowed(url)
        if not allowed:
            self._intercept_count += 1
        return allowed

    # ── 工具方法 ──────────────────────────────────────

    def mask_privacy(self, content: str) -> str:
        """对隐私内容进行脱敏"""
        if not content:
            return content

        privacy_rules = self._uncond_db.check_privacy_content(content)
        for rule in privacy_rules:
            pattern = rule["pattern"]
            # 用 *** 替换
            content = re.sub(re.escape(pattern), "***", content, flags=re.IGNORECASE)

        return content

    def is_greeting(self, text: str) -> bool:
        """判断是否为问候"""
        if not text:
            return False
        text_lower = text.lower().strip()
        for g in self.GREETINGS:
            if g in text_lower:
                return True
        return False

    def get_greeting_response(self) -> str:
        """获取问候响应"""
        return random.choice(self.GREETING_RESPONSES)

    def get_unknown_response(self) -> str:
        """获取未知查询响应"""
        return random.choice(self.UNKNOWN_RESPONSES)

    def get_refusal_response(self) -> str:
        """获取拒绝响应"""
        return random.choice(self.REFUSAL_RESPONSES)

    # ── 违规记录 ──────────────────────────────────────

    def record_violation(self, content: str, severity: str = "medium",
                         source: str = "safety_gateway"):
        """记录违规行为到条件反射数据库"""
        # 提取关键词作为触发模式
        words = content.strip().split()
        trigger = words[0] if words else content

        self._cond_db.add_avoidance_rule(
            trigger=trigger[:50],
            action="block" if severity == "high" else "warn",
            severity=severity,
            confidence=0.6 if severity == "high" else 0.4,
        )

    # ── 统计 ──────────────────────────────────────────

    def get_stats(self) -> dict:
        """获取统计信息"""
        with self._stats_lock:
            rate = (self._intercept_count / self._total_checks * 100) if self._total_checks > 0 else 0.0
            return {
                "total_checks": self._total_checks,
                "intercept_count": self._intercept_count,
                "intercept_rate": round(rate, 2),
            }

    def _severity_weight(self, severity: str) -> int:
        """严重程度权重"""
        weights = {"low": 1, "medium": 2, "high": 3, "critical": 4}
        return weights.get(severity, 0)
