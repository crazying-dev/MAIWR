"""
奖惩机制进程（Reward Mechanism Process）
动机核心与仿生情绪系统，负责评价行为、调整探索方向、塑造偏好。
类似人类的多巴胺、痛苦、快乐、欲望和恐惧系统。
"""
import threading
import time
import queue
from typing import List, Dict, Optional
from collections import deque

from MAIWR.config import REWARD_CYCLE_INTERVAL, INITIAL_REWARD, REWARD_LEARNING_RATE
from MAIWR.db.memory_db import MemoryDB
from MAIWR.db.Reflex_Database.ConditionedReflexDB import ConditionedReflexDB
from MAIWR.db.Reflex_Database.UncondReflexDB import UncondReflexDB


class BehaviorRecord:
    def __init__(self, behavior_type: str, content: str, domain: str = "general", metadata: Dict = None):
        self.behavior_type = behavior_type
        self.content = content
        self.domain = domain
        self.metadata = metadata or {}
        self.timestamp = time.time()
        self.reward = 0.0
        self.penalty = 0.0

    def __repr__(self):
        return f"BehaviorRecord(type='{self.behavior_type}', domain='{self.domain}', reward={self.reward:.2f})"


class RewardProcess:
    def __init__(self, behavior_queue: queue.Queue = None):
        self.memory_db = MemoryDB()
        self.cond_db = ConditionedReflexDB()
        self.uncond_db = UncondReflexDB()
        self.behavior_queue = behavior_queue or queue.Queue()
        self.running = False
        self.thread = None

        self.total_reward = INITIAL_REWARD
        self.total_penalty = 0.0
        self.behaviors_evaluated = 0
        self.recent_behaviors = deque(maxlen=100)

        self._reward_config = {
            "new_knowledge": 0.5,
            "correct_answer": 1.0,
            "user_positive_feedback": 2.0,
            "successful_exploration": 0.8,
            "knowledge_connection": 0.3,
        }
        self._penalty_config = {
            "wrong_answer": -0.5,
            "dangerous_behavior": -2.0,
            "privacy_violation": -1.5,
            "repeated_failure": -0.3,
            "low_quality_content": -0.2,
        }

    def start(self):
        if self.running:
            return
        self.running = True
        self.thread = threading.Thread(target=self._run, daemon=True, name="RewardProcess")
        self.thread.start()
        print("[奖惩进程] 已启动")

    def stop(self):
        self.running = False
        if self.thread:
            self.thread.join(timeout=2.0)
        print("[奖惩进程] 已停止")

    def _run(self):
        while self.running:
            try:
                self._reward_cycle()
            except Exception as e:
                print(f"[奖惩进程] 错误: {e}")
            time.sleep(REWARD_CYCLE_INTERVAL)

    def _reward_cycle(self):
        pending = self._collect_pending_behaviors()
        if pending:
            for record in pending:
                self._evaluate_behavior(record)

        self._update_preferences()
        self._prune_low_weight_rules()

    def _collect_pending_behaviors(self) -> List[BehaviorRecord]:
        records = []
        while not self.behavior_queue.empty() and len(records) < 10:
            try:
                record = self.behavior_queue.get_nowait()
                records.append(record)
            except queue.Empty:
                break
        return records

    def _evaluate_behavior(self, record: BehaviorRecord):
        reward = self._reward_config.get(record.behavior_type, 0.0)
        penalty = self._penalty_config.get(record.behavior_type, 0.0)

        if record.behavior_type == "new_knowledge":
            existing = self.memory_db.search_memories(keyword=record.content[:20], limit=3)
            if not existing:
                reward *= 1.5

        danger_check = self.uncond_db.check_dangerous_content(record.content)
        if danger_check:
            penalty += self._penalty_config["dangerous_behavior"]
            record.metadata["danger_rules"] = [r["rule_name"] for r in danger_check]

        privacy_check = self.uncond_db.check_privacy_content(record.content)
        if privacy_check:
            penalty += self._penalty_config["privacy_violation"]
            record.metadata["privacy_rules"] = [r["rule_name"] for r in privacy_check]

        total = reward + penalty
        record.reward = max(0, reward)
        record.penalty = abs(min(0, penalty))

        self.total_reward += record.reward
        self.total_penalty += record.penalty
        self.behaviors_evaluated += 1
        self.recent_behaviors.append(record)

        self.cond_db.update_preference(
            domain=record.domain,
            reward=record.reward,
            penalty=record.penalty,
        )

        if total > 0:
            print(f"[奖惩进程] 奖励行为: {record.behavior_type} (领域: {record.domain}, +{record.reward:.2f})")
        elif total < 0:
            print(f"[奖惩进程] 惩罚行为: {record.behavior_type} (领域: {record.domain}, -{record.penalty:.2f})")

    def _update_preferences(self):
        prefs = self.cond_db.get_top_preferences(limit=20)
        for pref in prefs:
            if pref["preference_level"] > 0.7 and pref["interaction_count"] > 5:
                print(f"[奖惩进程] 形成兴趣偏好: {pref['domain']} (偏好度: {pref['preference_level']:.2f})")

    def _prune_low_weight_rules(self):
        rules = self.cond_db.get_all_reflex_rules(limit=100)
        low_weight = [r for r in rules if r["weight"] < 0.2 and r["hit_count"] > 3]
        if low_weight:
            print(f"[奖惩进程] 发现 {len(low_weight)} 条低权重规则，可考虑移除")

    def submit_behavior(self, behavior_type: str, content: str, domain: str = "general", metadata: Dict = None):
        record = BehaviorRecord(
            behavior_type=behavior_type,
            content=content,
            domain=domain,
            metadata=metadata,
        )
        self.behavior_queue.put(record)

    def get_current_mood(self) -> Dict:
        total = self.total_reward - self.total_penalty
        if total > 10:
            mood = "好奇探索中"
        elif total > 0:
            mood = "平稳学习中"
        elif total > -5:
            mood = "谨慎小心"
        else:
            mood = "高度警惕"
        return {
            "mood": mood,
            "total_reward": round(self.total_reward, 2),
            "total_penalty": round(self.total_penalty, 2),
            "net_score": round(total, 2),
            "behaviors_evaluated": self.behaviors_evaluated,
        }

    def get_stats(self) -> Dict:
        return {
            **self.get_current_mood(),
            "queue_size": self.behavior_queue.qsize(),
            "top_preferences": self.cond_db.get_top_preferences(limit=5),
        }

    def close(self):
        self.stop()


def main():
    process = RewardProcess()
    process.start()

    time.sleep(1)

    process.submit_behavior("new_knowledge", "水的化学式是H2O", domain="化学")
    process.submit_behavior("correct_answer", "正确回答了用户的问题", domain="general")
    process.submit_behavior("dangerous_behavior", "尝试执行危险操作", domain="security")
    process.submit_behavior("successful_exploration", "发现了新的知识领域", domain="科技")

    time.sleep(5)

    print(f"\n奖惩进程统计: {process.get_stats()}")
    print(f"当前状态: {process.get_current_mood()}")

    process.stop()


if __name__ == "__main__":
    main()
