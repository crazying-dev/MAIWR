"""
记忆整理进程（Memory Organization Process）
思维结构化核心，负责知识归纳、逻辑提炼、记忆存储、遗忘机制和知识迭代。
是智能体的"大脑皮层思考系统"。
"""
import threading
import time
import queue
import random
from typing import List, Dict, Optional

from MAIWR.config import MEMORY_CYCLE_INTERVAL
from MAIWR.db.memory_db import MemoryDB
from MAIWR.db.Reflex_Database.ConditionedReflexDB import ConditionedReflexDB
from MAIWR.learn.process import LearningMaterial


class MemoryProcess:
    def __init__(self, material_queue: queue.Queue = None):
        self.memory_db = MemoryDB()
        self.cond_db = ConditionedReflexDB()
        self.material_queue = material_queue or queue.Queue()
        self.running = False
        self.thread = None
        self.memories_created = 0
        self.rules_extracted = 0
        self.forgetting_cycles = 0

    def start(self):
        if self.running:
            return
        self.running = True
        self.thread = threading.Thread(target=self._run, daemon=True, name="MemoryProcess")
        self.thread.start()
        print("[记忆整理进程] 已启动")

    def stop(self):
        self.running = False
        if self.thread:
            self.thread.join(timeout=2.0)
        print("[记忆整理进程] 已停止")

    def _run(self):
        while self.running:
            try:
                self._organize_cycle()
            except Exception as e:
                print(f"[记忆整理进程] 错误: {e}")
            time.sleep(MEMORY_CYCLE_INTERVAL)

    def _organize_cycle(self):
        materials = self._collect_pending_materials()
        if materials:
            for material in materials:
                self._process_material(material)

        if random.random() < 0.3:
            self._apply_forgetting()

        if random.random() < 0.2:
            self._extract_rules()

        if random.random() < 0.15:
            self._build_relations()

    def _collect_pending_materials(self) -> List[LearningMaterial]:
        materials = []
        while not self.material_queue.empty() and len(materials) < 5:
            try:
                material = self.material_queue.get_nowait()
                materials.append(material)
            except queue.Empty:
                break
        return materials

    def _process_material(self, material: LearningMaterial):
        weight = self._calculate_importance(material)
        mem_id = self.memory_db.add_memory(
            content=material.content,
            category=material.category,
            source=material.source,
            weight=weight,
            importance=weight,
        )
        self.memories_created += 1
        print(f"[记忆整理进程] 存储记忆: {material.title} (权重: {weight:.2f})")
        return mem_id

    def _calculate_importance(self, material: LearningMaterial) -> float:
        base_weight = 0.5
        prefs = self.cond_db.get_top_preferences(limit=10)
        for pref in prefs:
            if pref["domain"] == material.domain:
                base_weight += pref["preference_level"] * 0.3
                break
        category_bonus = {
            "science": 0.1,
            "technology": 0.1,
            "history": 0.05,
        }
        base_weight += category_bonus.get(material.category, 0.0)
        return min(1.0, max(0.1, base_weight))

    def _apply_forgetting(self):
        affected = self.memory_db.apply_forgetting()
        self.forgetting_cycles += 1
        if affected > 0:
            print(f"[记忆整理进程] 遗忘机制执行，影响 {affected} 条记忆")

    def _extract_rules(self):
        stats = self.memory_db.get_stats()
        categories = stats.get("by_category", {})
        for category, count in categories.items():
            if count >= 2 and random.random() < 0.3:
                memories = self.memory_db.search_memories(category=category, limit=5)
                if len(memories) >= 2:
                    condition = f"用户询问{category}相关问题"
                    action = f"从{category}类别记忆中检索相关知识并综合回答"
                    existing = self.cond_db.search_reflex_rules(condition_text=category, limit=3)
                    if not existing:
                        rule_id = self.cond_db.add_reflex_rule(
                            condition_pattern=condition,
                            action=action,
                            rule_type="knowledge_category",
                            weight=0.5,
                        )
                        self.rules_extracted += 1
                        print(f"[记忆整理进程] 提炼规则: {condition}")

    def _build_relations(self):
        stats = self.memory_db.get_stats()
        categories = stats.get("by_category", {})
        for category, count in categories.items():
            if count >= 2:
                memories = self.memory_db.search_memories(category=category, limit=5)
                if len(memories) >= 2:
                    for i in range(len(memories) - 1):
                        self.memory_db.add_relation(
                            source_id=memories[i]["id"],
                            target_id=memories[i + 1]["id"],
                            relation_type=f"same_{category}",
                            strength=0.4,
                        )

    def get_stats(self) -> Dict:
        mem_stats = self.memory_db.get_stats()
        return {
            "memories_created": self.memories_created,
            "rules_extracted": self.rules_extracted,
            "forgetting_cycles": self.forgetting_cycles,
            "pending_materials": self.material_queue.qsize(),
            **mem_stats,
        }

    def close(self):
        self.stop()


def main():
    from MAIWR.learn.process import LearningMaterial
    import time

    material_queue = queue.Queue()
    process = MemoryProcess(material_queue=material_queue)

    for i in range(5):
        mat = LearningMaterial(
            title=f"测试知识{i}",
            content=f"这是第{i}条测试知识内容",
            source="test",
            category="science",
            domain="物理",
        )
        material_queue.put(mat)

    process.start()
    time.sleep(10)
    print(f"\n记忆整理进程统计: {process.get_stats()}")
    process.stop()


if __name__ == "__main__":
    main()
