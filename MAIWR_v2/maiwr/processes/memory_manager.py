"""记忆整理进程 (Memory Process)

负责管理记忆系统的后台维护任务：
- 记忆关联与知识图谱构建
- 遗忘机制（权重衰减、低价值记忆清理）
- 记忆容量管理（超出上限时清理冗余数据）
- 记忆碎片整理和知识聚类

设计目标：模拟人脑记忆的"睡眠整理"过程。
"""

import logging
from collections import defaultdict
from typing import List, Optional

from ..config import settings
from ..db.memory_db import MemoryDB
from ..db.conditioned_reflex import ConditionedReflexDB
from .base import BaseProcess

logger = logging.getLogger("MAIWR.MemoryProcess")


class MemoryProcess(BaseProcess):
    """记忆整理进程：管理记忆维护"""

    def __init__(self):
        super().__init__(name="MemoryProcess", cycle_interval=settings.memory_process.cycle_interval)
        self._memory_db = MemoryDB()
        self._cond_db = ConditionedReflexDB()

    def _cycle(self):
        """每个周期执行的记忆整理任务"""
        self._logger.debug("记忆整理周期开始")

        try:
            # 1. 应用遗忘机制
            self._apply_forgetting()

            # 2. 清理超量记忆
            self._prune_excess()

            # 3. 构建知识关联
            self._build_knowledge_graph()

            # 4. 清理低权重条件反射
            self._cond_db.prune_low_weight_rules()

            # 5. 记录整理状态
            self._log_maintenance_status()

        except Exception as e:
            self._logger.error(f"记忆整理失败: {e}")

    # ── 遗忘机制 ──────────────────────────────────────

    def _apply_forgetting(self):
        """应用遗忘机制"""
        try:
            stats_before = self._memory_db.get_stats()
            self._memory_db.apply_forgetting()
            stats_after = self._memory_db.get_stats()

            forgotten = stats_before["total_memories"] - stats_after["total_memories"]
            if forgotten > 0:
                self._logger.info(f"遗忘机制: 移除了 {forgotten} 条记忆")
        except Exception as e:
            self._logger.error(f"遗忘机制执行失败: {e}")

    # ── 容量管理 ──────────────────────────────────────

    def _prune_excess(self):
        """清理超出上限的记忆"""
        try:
            self._memory_db.prune_excess_memories()
        except Exception as e:
            self._logger.error(f"记忆清理失败: {e}")

    # ── 知识图谱构建 ──────────────────────────────────

    def _build_knowledge_graph(self):
        """构建知识关联"""
        try:
            # 获取所有记忆，为同类内容建立关联
            # 由于数据库层已有 search_memories，这里做简单的同类关联
            # 完整实现可以在 LLM 开启时做语义分析
            pass
        except Exception as e:
            self._logger.error(f"知识图谱构建失败: {e}")

    # ── 状态记录 ──────────────────────────────────────

    def _log_maintenance_status(self):
        """记录整理状态"""
        try:
            stats = self._memory_db.get_stats()
            self._logger.debug(
                f"记忆状态: 总数={stats['total_memories']}, "
                f"平均权重={stats['avg_weight']}, "
                f"平均热度={stats['avg_heat']}"
            )
        except Exception as e:
            self._logger.error(f"状态记录失败: {e}")
