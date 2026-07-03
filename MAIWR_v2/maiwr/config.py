"""MAIWR 全局配置管理"""

import os
from pathlib import Path
from typing import Optional
from .models import (
    ProcessConfig, RewardConfig, DatabaseConfig,
    LLMConfig, NetworkConfig, SafetyConfig,
)


# ── 路径常量 ──────────────────────────────────────────

PACKAGE_DIR = Path(__file__).parent.resolve()
PROJECT_ROOT = PACKAGE_DIR.parent.resolve()
DB_DIR = PROJECT_ROOT / "database"
LOG_DIR = PROJECT_ROOT / "logs"
DATA_DIR = PROJECT_ROOT / "data"

# 确保目录存在
for d in [DB_DIR, LOG_DIR, DATA_DIR]:
    d.mkdir(parents=True, exist_ok=True)


# ── 配置管理器 ────────────────────────────────────────

class Settings:
    """全局配置单例"""

    _instance: Optional["Settings"] = None

    def __new__(cls) -> "Settings":
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return
        self._initialized = True

        # ── 数据库配置 ──
        self.database = DatabaseConfig(
            memory_db_path=str(DB_DIR / "memory.db"),
            conditioned_reflex_db_path=str(DB_DIR / "conditioned_reflex.db"),
            uncond_reflex_db_path=str(DB_DIR / "uncond_reflex.db"),
            max_memory_entries=int(os.getenv("MAIWR_MAX_MEMORY", "10000")),
            memory_decay_rate=float(os.getenv("MAIWR_DECAY_RATE", "0.01")),
        )

        # ── 进程配置 ──
        self.learn_process = ProcessConfig(
            cycle_interval=float(os.getenv("MAIWR_LEARN_INTERVAL", "5.0")),
        )
        self.memory_process = ProcessConfig(
            cycle_interval=float(os.getenv("MAIWR_MEMORY_INTERVAL", "3.0")),
        )
        self.reward_process = ProcessConfig(
            cycle_interval=float(os.getenv("MAIWR_REWARD_INTERVAL", "2.0")),
        )
        self.answer_process = ProcessConfig(
            cycle_interval=float(os.getenv("MAIWR_ANSWER_INTERVAL", "1.0")),
        )

        # ── 奖惩配置 ──
        self.reward = RewardConfig()

        # ── LLM 配置 ──
        self.llm = LLMConfig(
            enabled=bool(os.getenv("MAIWR_LLM_ENABLED", "0") == "1"),
            api_key=os.getenv("MAIWR_LLM_API_KEY", ""),
            api_base=os.getenv("MAIWR_LLM_API_BASE", "https://api.openai.com/v1"),
            model=os.getenv("MAIWR_LLM_MODEL", "gpt-3.5-turbo"),
        )

        # ── 网络配置 ──
        self.network = NetworkConfig(
            enabled=bool(os.getenv("MAIWR_NETWORK_ENABLED", "0") == "1"),
            max_concurrent_requests=int(os.getenv("MAIWR_MAX_CONCURRENT", "3")),
        )

        # ── 安全配置 ──
        self.safety = SafetyConfig()

    def reload(self):
        """重新加载配置（从环境变量）"""
        self._initialized = False
        self.__init__()


# 全局单例
settings = Settings()
