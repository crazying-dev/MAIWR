"""MAIWR 主控制器

负责编排所有核心组件：
1. 启动/停止四大进程
2. 提供统一的外部接口（查询、反馈、状态）
3. 使用安全网关监控所有进程活动
"""

import logging
import signal
import sys
from typing import Optional

from .config import settings, PROJECT_ROOT
from .safe.gateway import SafetyGateway
from .db.memory_db import MemoryDB
from .db.conditioned_reflex import ConditionedReflexDB
from .db.uncond_reflex import UncondReflexDB
from .processes.learner import LearnProcess
from .processes.memory_manager import MemoryProcess
from .processes.rewarder import RewardProcess
from .processes.responder import AnswerProcess


class MAIWRCore:
    """MAIWR 核心控制器"""

    def __init__(self):
        self._running = False

        # 初始化数据库（单例）
        self._memory_db = MemoryDB()
        self._cond_db = ConditionedReflexDB()
        self._uncond_db = UncondReflexDB()

        # 初始化安全网关（单例）
        self._gateway = SafetyGateway()

        # 初始化四大进程
        self._learn_process = LearnProcess()
        self._memory_process = MemoryProcess()
        self._reward_process = RewardProcess()
        self._answer_process = AnswerProcess()

        # 设置日志
        self._setup_logging()

    def _setup_logging(self):
        """配置日志"""
        log_dir = PROJECT_ROOT / "logs"
        log_dir.mkdir(parents=True, exist_ok=True)

        log_format = logging.Formatter(
            "%(asctime)s [%(levelname)s] %(name)s: %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )

        # 文件处理器
        file_handler = logging.FileHandler(
            log_dir / "maiwr.log",
            encoding="utf-8",
        )
        file_handler.setLevel(logging.DEBUG)
        file_handler.setFormatter(log_format)

        # 控制台处理器
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(logging.INFO)
        console_handler.setFormatter(log_format)

        # 根日志器
        root_logger = logging.getLogger("MAIWR")
        root_logger.setLevel(logging.DEBUG)
        root_logger.addHandler(file_handler)
        root_logger.addHandler(console_handler)

    # ── 生命周期 ──────────────────────────────────────

    def start(self):
        """启动所有进程"""
        if self._running:
            self._logger.warning("MAIWR 已在运行")
            return

        self._logger.info("=" * 50)
        self._logger.info("MAIWR v0.2.0 启动中...")
        self._logger.info("=" * 50)

        # 打印数据库统计
        db_stats = self._get_db_stats()
        self._logger.info(f"数据库状态: {db_stats}")

        # 启动四大进程
        self._learn_process.start()
        self._memory_process.start()
        self._reward_process.start()
        self._answer_process.start()

        self._running = True
        self._logger.info("所有进程已启动，MAIWR 运行中...")

    def stop(self):
        """停止所有进程"""
        if not self._running:
            return

        self._logger.info("正在停止 MAIWR...")

        self._learn_process.stop()
        self._memory_process.stop()
        self._reward_process.stop()
        self._answer_process.stop()

        self._running = False
        self._logger.info("MAIWR 已停止")
        self._logger.info("=" * 50)

    # ── 对外接口 ──────────────────────────────────────

    def ask(self, query: str) -> str:
        """处理用户查询"""
        if not self._running:
            return "MAIWR 未启动，请先调用 start()"

        # 记录查询行为到奖惩系统
        self._reward_process.submit_behavior(
            behavior_type="user_query",
            content=query,
            domain=self._detect_domain(query),
        )

        # 交给回答进程处理
        response = self._answer_process.submit_query(query)

        return response

    def feedback(self, positive: bool, detail: str = ""):
        """给智能体反馈"""
        if positive:
            behavior_type = "user_positive_feedback"
        else:
            behavior_type = "user_negative_feedback"

        self._reward_process.submit_behavior(
            behavior_type=behavior_type,
            content=detail or ("positive" if positive else "negative"),
            domain="feedback",
        )

        return "已收到反馈，谢谢！"

    def set_learning_topic(self, topic: str):
        """设置学习主题"""
        self._learn_process.set_exploration_topics([topic])
        return f"已设置学习主题: {topic}"

    # ── 状态查询 ──────────────────────────────────────

    def get_status(self) -> dict:
        """获取整体状态"""
        return {
            "running": self._running,
            "version": "0.2.0",
            "llm_enabled": settings.llm.enabled,
            "network_enabled": settings.network.enabled,
            "database": self._get_db_stats(),
            "processes": {
                "learn": self._learn_process.get_stats(),
                "memory": self._memory_process.get_stats(),
                "reward": self._reward_process.get_stats(),
                "answer": self._answer_process.get_stats(),
            },
            "safety": self._gateway.get_stats(),
        }

    def _get_db_stats(self) -> dict:
        """获取数据库统计"""
        return {
            "memory": self._memory_db.get_stats(),
            "conditioned_reflex": self._cond_db.get_stats(),
            "uncond_reflex": self._uncond_db.get_stats(),
        }

    def _detect_domain(self, text: str) -> str:
        """简单检测查询领域"""
        text_lower = text.lower()
        domains = {
            "科技": ["计算机", "编程", "python", "代码", "程序", "科技", "ai", "人工智能"],
            "科学": ["物理", "化学", "生物", "数学", "科学", "实验", "发现"],
            "历史": ["历史", "古代", "近代", "战争", "文明", "朝代"],
            "文学": ["文学", "小说", "诗歌", "散文", "作家", "作品"],
            "生活": ["生活", "健康", "美食", "旅游", "电影", "音乐"],
        }
        for domain, keywords in domains.items():
            if any(kw in text_lower for kw in keywords):
                return domain
        return "general"

    @property
    def _logger(self):
        return logging.getLogger("MAIWR.Core")
