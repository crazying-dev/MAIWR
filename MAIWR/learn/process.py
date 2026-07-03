"""
学习进程（Learning Process）
全局感知与探索核心，负责外部信息获取、自主探索、信息采集。
是智能体的"眼睛、耳朵和探索欲望"。

第一版使用模拟数据来演示学习流程，
后续可以扩展真实的网络搜索、网页抓取等功能。
"""
import threading
import time
import random
import queue
from typing import List, Dict, Optional

from MAIWR.config import LEARN_CYCLE_INTERVAL
from MAIWR.safe.gateway import SafetyGateway
from MAIWR.db.memory_db import MemoryDB
from MAIWR.db.Reflex_Database.ConditionedReflexDB import ConditionedReflexDB


class LearningMaterial:
    def __init__(self, title: str, content: str, source: str, category: str = "fact", domain: str = "general"):
        self.title = title
        self.content = content
        self.source = source
        self.category = category
        self.domain = domain
        self.timestamp = time.time()

    def __repr__(self):
        return f"LearningMaterial(title='{self.title}', category='{self.category}', domain='{self.domain}')"


class LearnProcess:
    def __init__(self, material_queue: queue.Queue = None):
        self.gateway = SafetyGateway()
        self.memory_db = MemoryDB()
        self.cond_db = ConditionedReflexDB()
        self.material_queue = material_queue or queue.Queue()
        self.running = False
        self.thread = None
        self.learn_count = 0
        self.total_materials_collected = 0

        self._knowledge_base = [
            {"title": "水的沸点", "content": "在标准大气压下，水的沸点是100摄氏度", "category": "science", "domain": "物理", "weight": 0.8, "importance": 0.6},
            {"title": "Python创始人", "content": "Python编程语言由Guido van Rossum于1991年创建", "category": "technology", "domain": "编程", "weight": 0.75, "importance": 0.5},
            {"title": "地球形状", "content": "地球是一个两极稍扁、赤道略鼓的不规则球体", "category": "science", "domain": "地理", "weight": 0.85, "importance": 0.7},
            {"title": "光合作用", "content": "植物通过光合作用将二氧化碳和水转化为葡萄糖和氧气", "category": "science", "domain": "生物", "weight": 0.8, "importance": 0.7},
            {"title": "光速", "content": "真空中的光速约为每秒30万公里", "category": "science", "domain": "物理", "weight": 0.9, "importance": 0.8},
            {"title": "人工智能定义", "content": "人工智能是研究、开发用于模拟、延伸和扩展人的智能的理论、方法、技术及应用系统", "category": "technology", "domain": "AI", "weight": 0.7, "importance": 0.6},
            {"title": "万有引力", "content": "牛顿万有引力定律描述了物体之间的引力相互作用", "category": "science", "domain": "物理", "weight": 0.85, "importance": 0.75},
            {"title": "DNA结构", "content": "DNA是双螺旋结构，由脱氧核糖、磷酸和碱基组成", "category": "science", "domain": "生物", "weight": 0.8, "importance": 0.7},
            {"title": "太阳系行星", "content": "太阳系有八大行星：水星、金星、地球、火星、木星、土星、天王星、海王星", "category": "science", "domain": "天文", "weight": 0.85, "importance": 0.65},
            {"title": "机器学习", "content": "机器学习是人工智能的一个分支，使计算机能够从数据中学习", "category": "technology", "domain": "AI", "weight": 0.75, "importance": 0.6},
            {"title": "长城", "content": "中国的万里长城是世界上最长的人造建筑", "category": "history", "domain": "历史", "weight": 0.7, "importance": 0.5},
            {"title": "相对论", "content": "爱因斯坦的相对论包括狭义相对论和广义相对论", "category": "science", "domain": "物理", "weight": 0.8, "importance": 0.7},
        ]

    def start(self):
        if self.running:
            return
        self.running = True
        self.thread = threading.Thread(target=self._run, daemon=True, name="LearnProcess")
        self.thread.start()
        print("[学习进程] 已启动")

    def stop(self):
        self.running = False
        if self.thread:
            self.thread.join(timeout=2.0)
        print("[学习进程] 已停止")

    def _run(self):
        while self.running:
            try:
                self._learn_cycle()
            except Exception as e:
                print(f"[学习进程] 错误: {e}")
            time.sleep(LEARN_CYCLE_INTERVAL)

    def _learn_cycle(self):
        material = self._collect_material()
        if material:
            filtered = self._filter_material(material)
            if filtered:
                self.material_queue.put(filtered)
                self.total_materials_collected += 1
                self.learn_count += 1
                print(f"[学习进程] 采集到新素材: {material.title} (领域: {material.domain})")

    def _collect_material(self) -> Optional[LearningMaterial]:
        prefs = self.cond_db.get_top_preferences(limit=5)

        if prefs and random.random() < 0.6:
            preferred_domains = [p["domain"] for p in prefs]
            matching = [k for k in self._knowledge_base if k["domain"] in preferred_domains]
            if matching:
                item = random.choice(matching)
                return LearningMaterial(
                    title=item["title"],
                    content=item["content"],
                    source="simulated_web",
                    category=item["category"],
                    domain=item["domain"],
                )

        item = random.choice(self._knowledge_base)
        return LearningMaterial(
            title=item["title"],
            content=item["content"],
            source="simulated_web",
            category=item["category"],
            domain=item["domain"],
        )

    def _filter_material(self, material: LearningMaterial) -> Optional[LearningMaterial]:
        check = self.gateway.check_input(material.content)
        if not check.allowed:
            print(f"[学习进程] 素材被安全网关拦截: {material.title}, 原因: {check.reason}")
            return None

        existing = self.memory_db.search_memories(keyword=material.title[:10], limit=5)
        for mem in existing:
            if material.content in mem["content"] or mem["content"] in material.content:
                self.memory_db.update_memory_weight(mem["id"], 0.02)
                return None

        return material

    def get_stats(self) -> Dict:
        return {
            "learn_count": self.learn_count,
            "total_materials_collected": self.total_materials_collected,
            "queue_size": self.material_queue.qsize(),
        }

    def close(self):
        self.stop()


def main():
    process = LearnProcess()
    process.start()
    time.sleep(15)
    print(f"\n学习进程统计: {process.get_stats()}")
    process.stop()


if __name__ == "__main__":
    main()
