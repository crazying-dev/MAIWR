"""奖惩机制进程 (Reward Process)

模拟生物体的"多巴胺系统"，负责：
- 监控所有进程的行为结果
- 根据行为结果计算奖惩值
- 更新条件反射中的偏好度
- 驱动智能体的自主学习方向

核心逻辑：好的行为 → 奖励 → 增强相关条件反射 → 更倾向于该行为
"""

import logging
import threading
from collections import defaultdict, deque
from datetime import datetime
from typing import Dict, List, Optional, Tuple

from ..config import settings
from ..db.memory_db import MemoryDB
from ..db.conditioned_reflex import ConditionedReflexDB
from .base import BaseProcess

logger = logging.getLogger("MAIWR.RewardProcess")


class RewardProcess(BaseProcess):
    """奖惩机制进程：驱动学习方向的动力系统"""

    def __init__(self):
        super().__init__(name="RewardProcess", cycle_interval=settings.reward_process.cycle_interval)
        self._memory_db = MemoryDB()
        self._cond_db = ConditionedReflexDB()
        self._behavior_queue = deque(maxlen=100)
        self._queue_lock = threading.Lock()
        self._mood: str = "neutral"  # happy / sad / curious / anxious / neutral
        self._mood_value: float = 0.0  # -1.0 ~ 1.0
        self._mood_history = deque(maxlen=50)

    # ── 行为反馈 ──────────────────────────────────────

    def submit_behavior(self, behavior_type: str, content: str,
                        domain: str = "general", metadata: dict = None):
        """提交行为供奖惩系统评估"""
        with self._queue_lock:
            self._behavior_queue.append({
                "type": behavior_type,
                "content": content,
                "domain": domain,
                "metadata": metadata or {},
                "timestamp": datetime.now().timestamp(),
            })

    def _cycle(self):
        """每个周期处理的奖惩任务"""
        self._logger.debug("奖惩周期开始")

        # 获取待处理的行为
        behaviors = self._get_queued_behaviors()
        if not behaviors:
            # 即使没有行为，也做一些日常维护
            self._update_mood()
            return

        for behavior in behaviors:
            try:
                self._evaluate_behavior(behavior)
            except Exception as e:
                self._logger.error(f"行为评估失败: {behavior['type']}: {e}")

        # 更新情绪状态
        self._update_mood()

    def _get_queued_behaviors(self) -> List[dict]:
        """获取待处理行为"""
        with self._queue_lock:
            behaviors = list(self._behavior_queue)
            self._behavior_queue.clear()
        return behaviors

    # ── 行为评估 ──────────────────────────────────────

    def _evaluate_behavior(self, behavior: dict):
        """评估单个行为"""
        btype = behavior["type"]
        domain = behavior["domain"]

        # 查找对应的奖惩值
        reward_values = settings.reward.reward_values
        if btype in reward_values:
            reward = reward_values[btype]
        else:
            reward = settings.reward.initial_reward

        # 分离奖惩
        if reward > 0:
            actual_reward = reward
            actual_penalty = 0.0
        else:
            actual_reward = 0.0
            actual_penalty = abs(reward)

        # 更新条件反射数据库中的偏好
        self._cond_db.update_preference(
            domain=domain,
            reward=actual_reward,
            penalty=actual_penalty,
        )

        # 影响情绪
        self._mood_value += reward * 0.1
        self._mood_value = max(-1.0, min(1.0, self._mood_value))

        self._logger.debug(
            f"行为评估: type={btype}, domain={domain}, "
            f"reward={actual_reward}, penalty={actual_penalty}"
        )

        # 记录行为到记忆
        self._memory_db.add_memory(
            content=f"[行为记录] {btype}: {behavior['content'][:100]}",
            category=f"behavior_{domain}",
            source="reward_process",
            weight=0.2,
            importance=abs(reward) * 0.5,
        )

    # ── 情绪系统 ──────────────────────────────────────

    def _update_mood(self):
        """更新情绪状态（自然衰减）"""
        # 情绪自然回归中性
        decay = 0.02
        if self._mood_value > 0:
            self._mood_value = max(0, self._mood_value - decay)
        elif self._mood_value < 0:
            self._mood_value = min(0, self._mood_value + decay)

        # 映射到情绪名称
        if self._mood_value > 0.5:
            new_mood = "happy"
        elif self._mood_value > 0.2:
            new_mood = "curious"
        elif self._mood_value < -0.5:
            new_mood = "anxious"
        elif self._mood_value < -0.2:
            new_mood = "sad"
        else:
            new_mood = "neutral"

        if new_mood != self._mood:
            self._mood = new_mood
            self._mood_history.append({
                "mood": new_mood,
                "value": self._mood_value,
                "timestamp": datetime.now().timestamp(),
            })
            self._logger.debug(f"情绪变化: {new_mood} ({self._mood_value:.2f})")

    # ── 公开接口 ──────────────────────────────────────

    @property
    def mood(self) -> str:
        return self._mood

    @property
    def mood_value(self) -> float:
        return self._mood_value

    def get_mood_history(self) -> List[dict]:
        return list(self._mood_history)

    def get_stats(self) -> dict:
        stats = super().get_stats()
        stats.update({
            "mood": self._mood,
            "mood_value": round(self._mood_value, 2),
            "pending_behaviors": len(self._behavior_queue),
        })
        return stats
