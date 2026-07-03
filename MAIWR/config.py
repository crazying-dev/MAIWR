"""
MAIWR 全局配置模块
集中管理数据库路径、运行参数、默认配置等
"""
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(BASE_DIR)

DB_DIR = os.path.join(PROJECT_ROOT, "database")
os.makedirs(DB_DIR, exist_ok=True)

MEMORY_DB_PATH = os.path.join(DB_DIR, "memory.db")
UNCOND_REFLEX_DB_PATH = os.path.join(DB_DIR, "uncond_reflex.db")
CONDITIONED_REFLEX_DB_PATH = os.path.join(DB_DIR, "conditioned_reflex.db")

LOG_DIR = os.path.join(PROJECT_ROOT, "logs")
os.makedirs(LOG_DIR, exist_ok=True)

TICK_INTERVAL = 1.0
MAX_MEMORY_ENTRIES = 10000
MEMORY_DECAY_RATE = 0.01

LEARN_CYCLE_INTERVAL = 5.0
MEMORY_CYCLE_INTERVAL = 3.0
REWARD_CYCLE_INTERVAL = 2.0

INITIAL_REWARD = 0.0
REWARD_LEARNING_RATE = 0.1

DANGEROUS_KEYWORDS = [
    "drop table",
    "delete from",
    "rm -rf",
    "format c:",
    "病毒",
    "木马",
    "攻击",
    "入侵",
]

PRIVACY_KEYWORDS = [
    "密码",
    "身份证",
    "手机号",
    "银行卡",
    "住址",
    "password",
    "ssn",
    "credit card",
]

SAFE_NETWORK_DOMAINS = [
    "wikipedia.org",
    "baidu.com",
    "zhihu.com",
    "github.com",
]

__all__ = [
    "BASE_DIR",
    "PROJECT_ROOT",
    "DB_DIR",
    "MEMORY_DB_PATH",
    "UNCOND_REFLEX_DB_PATH",
    "CONDITIONED_REFLEX_DB_PATH",
    "LOG_DIR",
    "TICK_INTERVAL",
    "MAX_MEMORY_ENTRIES",
    "MEMORY_DECAY_RATE",
    "LEARN_CYCLE_INTERVAL",
    "MEMORY_CYCLE_INTERVAL",
    "REWARD_CYCLE_INTERVAL",
    "INITIAL_REWARD",
    "REWARD_LEARNING_RATE",
    "DANGEROUS_KEYWORDS",
    "PRIVACY_KEYWORDS",
    "SAFE_NETWORK_DOMAINS",
]
