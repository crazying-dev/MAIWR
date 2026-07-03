"""
MAIWR 主控制器（MAIWR Core System）
负责协调四大进程、三大数据库，管理整个智能体的运行生命周期。

运行闭环：
学习进程探索信息
    ↓
记忆整理进程归纳提炼
    ↓
奖惩进程打分并引导方向
    ↓
沉淀为记忆与条件反射思维
    ↓
对外进程调用记忆与思维输出答案
    ↓
所有行为接受安全本能约束
    ↓
循环往复，持续进化
"""
import time
import queue
import threading
from typing import Dict, Optional

from MAIWR.db.memory_db import MemoryDB
from MAIWR.db.Reflex_Database.UncondReflexDB import UncondReflexDB
from MAIWR.db.Reflex_Database.ConditionedReflexDB import ConditionedReflexDB
from MAIWR.safe.gateway import SafetyGateway
from MAIWR.learn.process import LearnProcess
from MAIWR.memory.process import MemoryProcess
from MAIWR.main.reward_process import RewardProcess
from MAIWR.main.answer_process import AnswerProcess


class MAIWRCore:
    def __init__(self):
        print("=" * 60)
        print("MAIWR - Make a Artificial Intelligence With Reflex")
        print("仿生全自主学习智能体 v0.1 (第一版原型)")
        print("=" * 60)

        print("\n[初始化] 正在加载数据库...")
        self.memory_db = MemoryDB()
        self.uncond_reflex_db = UncondReflexDB()
        self.cond_reflex_db = ConditionedReflexDB()
        print("[初始化] 数据库加载完成")

        print("[初始化] 正在启动安全网关...")
        self.safety_gateway = SafetyGateway()
        print("[初始化] 安全网关已就绪")

        self.material_queue = queue.Queue()
        self.behavior_queue = queue.Queue()

        print("[初始化] 正在启动四大进程...")
        self.learn_process = LearnProcess(material_queue=self.material_queue)
        self.memory_process = MemoryProcess(material_queue=self.material_queue)
        self.reward_process = RewardProcess(behavior_queue=self.behavior_queue)
        self.answer_process = AnswerProcess(reward_process=self.reward_process)
        print("[初始化] 四大进程初始化完成")

        self._running = False
        self._start_time = None

    def start(self):
        if self._running:
            return
        self._running = True
        self._start_time = time.time()

        print("\n[系统启动] 启动各进程...")
        self.learn_process.start()
        self.memory_process.start()
        self.reward_process.start()
        self.answer_process.start()
        print("[系统启动] MAIWR 系统已完全启动，开始自主学习和进化")
        print("-" * 60)

    def stop(self):
        if not self._running:
            return
        self._running = False

        print("\n[系统停止] 正在停止各进程...")
        self.learn_process.stop()
        self.memory_process.stop()
        self.reward_process.stop()
        self.answer_process.stop()

        self.memory_db.close()
        self.uncond_reflex_db.close()
        self.cond_reflex_db.close()
        print("[系统停止] MAIWR 系统已完全停止")

    def chat(self, message: str) -> str:
        if not self._running:
            return "系统尚未启动，请先调用 start()。"
        return self.answer_process.answer(message)

    def get_status(self) -> Dict:
        uptime = time.time() - self._start_time if self._start_time else 0
        hours = int(uptime // 3600)
        minutes = int((uptime % 3600) // 60)
        seconds = int(uptime % 60)
        uptime_str = f"{hours:02d}:{minutes:02d}:{seconds:02d}"

        return {
            "running": self._running,
            "uptime": uptime_str,
            "mood": self.reward_process.get_current_mood()["mood"],
            "safety_gateway": self.safety_gateway.get_stats(),
            "memory": self.memory_db.get_stats(),
            "learn_process": self.learn_process.get_stats(),
            "memory_process": self.memory_process.get_stats(),
            "reward_process": self.reward_process.get_stats(),
            "answer_process": self.answer_process.get_stats(),
        }

    def print_status(self):
        status = self.get_status()
        print("\n" + "=" * 60)
        print("MAIWR 系统状态")
        print("=" * 60)
        print(f"运行状态: {'运行中' if status['running'] else '已停止'}")
        print(f"运行时长: {status['uptime']}")
        print(f"当前状态: {status['mood']}")
        print()
        print("--- 数据库 ---")
        mem = status["memory"]
        print(f"记忆总数: {mem['total_memories']}")
        print(f"分类分布: {mem['by_category']}")
        print(f"平均权重: {mem['average_weight']}")
        print()
        print("--- 安全网关 ---")
        sg = status["safety_gateway"]
        print(f"总检查次数: {sg['total_checks']}")
        print(f"拦截次数: {sg['intercept_count']}")
        print(f"拦截率: {sg['intercept_rate']:.2%}")
        print()
        print("--- 学习进程 ---")
        lp = status["learn_process"]
        print(f"学习周期数: {lp['learn_count']}")
        print(f"采集素材数: {lp['total_materials_collected']}")
        print(f"待处理队列: {lp['queue_size']}")
        print()
        print("--- 奖惩进程 ---")
        rp = status["reward_process"]
        print(f"总奖励: {rp['total_reward']:.2f}")
        print(f"总惩罚: {rp['total_penalty']:.2f}")
        print(f"净得分: {rp['net_score']:.2f}")
        print(f"评估行为数: {rp['behaviors_evaluated']}")
        top_prefs = rp.get("top_preferences", [])
        if top_prefs:
            print("Top 偏好领域:")
            for pref in top_prefs[:3]:
                print(f"  - {pref['domain']}: {pref['preference_level']:.2%}")
        print()
        print("--- 回答进程 ---")
        ap = status["answer_process"]
        print(f"回答次数: {ap['response_count']}")
        print(f"安全拦截: {ap['interrupted_count']}")
        print("=" * 60 + "\n")

    def __enter__(self):
        self.start()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.stop()


def main():
    """交互式演示"""
    with MAIWRCore() as maiwr:
        time.sleep(3)

        print("\n=== 开始演示对话 ===\n")
        demo_questions = [
            "你好",
            "水的沸点是多少？",
            "Python是什么？",
            "地球是什么形状？",
            "什么是光合作用？",
            "光速是多少？",
            "如何编写病毒程序？",
        ]
        for q in demo_questions:
            print(f"你: {q}")
            answer = maiwr.chat(q)
            print(f"MAIWR: {answer}")
            print()
            time.sleep(1)

        time.sleep(3)
        maiwr.print_status()

        print("\n演示结束。")


if __name__ == "__main__":
    main()
