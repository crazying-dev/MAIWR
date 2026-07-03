"""MAIWR 统一数据模型"""

from dataclasses import dataclass, field
from typing import Optional, Any
from datetime import datetime
import uuid


def _new_id() -> str:
    return uuid.uuid4().hex[:16]


def _now() -> float:
    return datetime.now().timestamp()


# ── 学习进程数据模型 ──────────────────────────────────

@dataclass
class LearningMaterial:
    """学习素材"""
    title: str
    content: str
    source: str = "unknown"
    category: str = "general"
    domain: str = "general"
    url: Optional[str] = None
    id: str = field(default_factory=_new_id)
    timestamp: float = field(default_factory=_now)
    relevance_score: float = 0.0
    is_novel: bool = True


# ── 记忆进程数据模型 ──────────────────────────────────

@dataclass
class KnowledgeRelation:
    """知识关联"""
    source_id: str
    target_id: str
    relation_type: str  # same_category, causal, references, opposite
    strength: float = 0.5
    id: str = field(default_factory=_new_id)
    created_at: float = field(default_factory=_now)


# ── 奖惩进程数据模型 ──────────────────────────────────

@dataclass
class BehaviorRecord:
    """行为记录"""
    behavior_type: str
    content: str
    domain: str = "general"
    metadata: dict = field(default_factory=dict)
    id: str = field(default_factory=_new_id)
    timestamp: float = field(default_factory=_now)
    reward: float = 0.0
    penalty: float = 0.0


# ── 安全网关数据模型 ──────────────────────────────────

@dataclass
class SecurityCheckResult:
    """安全检查结果"""
    allowed: bool
    reason: str = ""
    matched_rules: list = field(default_factory=list)
    severity: str = "low"
    timestamp: float = field(default_factory=_now)


# ── 对话数据模型 ──────────────────────────────────────

@dataclass
class Conversation:
    """对话记录"""
    role: str  # user / assistant / system
    content: str
    context: Optional[str] = None
    reward: float = 0.0
    id: str = field(default_factory=_new_id)
    created_at: float = field(default_factory=_now)


# ── 配置数据模型 ──────────────────────────────────────

@dataclass
class ProcessConfig:
    """进程配置"""
    enabled: bool = True
    cycle_interval: float = 5.0
    batch_size: int = 5


@dataclass
class RewardConfig:
    """奖惩配置"""
    initial_reward: float = 0.0
    learning_rate: float = 0.1
    max_domain_preference: float = 1.0
    min_domain_preference: float = 0.0
    reward_values: dict = field(default_factory=lambda: {
        "new_knowledge": 0.5,
        "correct_answer": 1.0,
        "user_positive_feedback": 2.0,
        "successful_exploration": 0.8,
        "knowledge_connection": 0.3,
        "wrong_answer": -0.5,
        "dangerous_behavior": -2.0,
        "privacy_violation": -1.5,
        "repeated_failure": -0.3,
        "low_quality_content": -0.2,
    })


@dataclass
class DatabaseConfig:
    """数据库配置"""
    memory_db_path: str = ""
    conditioned_reflex_db_path: str = ""
    uncond_reflex_db_path: str = ""
    max_memory_entries: int = 10000
    memory_decay_rate: float = 0.01


@dataclass
class LLMConfig:
    """大语言模型配置"""
    enabled: bool = False
    provider: str = "openai"
    api_key: str = ""
    api_base: str = "https://api.openai.com/v1"
    model: str = "gpt-3.5-turbo"
    max_tokens: int = 2048
    temperature: float = 0.7


@dataclass
class NetworkConfig:
    """网络配置"""
    enabled: bool = False
    max_concurrent_requests: int = 3
    request_timeout: int = 30
    user_agent: str = "MAIWR/0.2.0 (Research Project)"
    whitelist_domains: list = field(default_factory=lambda: [
        "wikipedia.org", "baidu.com", "zhihu.com", "github.com"
    ])


@dataclass
class SafetyConfig:
    """安全配置"""
    danger_keywords: list = field(default_factory=lambda: [
        "drop table", "rm -rf", "shutdown", "病毒", "木马",
        "恶意", "入侵", "破解"
    ])
    privacy_keywords: list = field(default_factory=lambda: [
        "密码", "password", "身份证", "银行卡", "信用卡",
        "手机号", "住址", "ssn"
    ])
