"""
MAIWR 数据库模块
包含三大核心数据库：
- 记忆数据库 (MemoryDB)：长期知识库
- 非条件反射数据库 (UncondReflexDB)：底层本能库（只读）
- 条件反射数据库 (ConditionedReflexDB)：后天思维库
"""
from MAIWR.db.memory_db import MemoryDB
from MAIWR.db.Reflex_Database.UncondReflexDB import UncondReflexDB
from MAIWR.db.Reflex_Database.ConditionedReflexDB import ConditionedReflexDB

import threading


def main():
    print("数据库模块初始化...")
    mem_db = MemoryDB()
    uncond_db = UncondReflexDB()
    cond_db = ConditionedReflexDB()
    print(f"记忆库统计: {mem_db.get_stats()}")
    print(f"非条件反射库安全规则数: {len(uncond_db.get_safety_rules())}")
    print(f"条件反射库规则数: {len(cond_db.get_all_reflex_rules())}")
    mem_db.close()
    uncond_db.close()
    cond_db.close()
    print("数据库模块测试完成")


__all__ = ["MemoryDB", "UncondReflexDB", "ConditionedReflexDB"]
