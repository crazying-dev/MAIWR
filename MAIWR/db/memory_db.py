"""
记忆数据库（Memory Database）
长期知识库，存储事实知识、经验、案例、对话历史、学习历史等。
具备知识分类、权重、热度、访问次数、遗忘机制等特性。
"""
import sqlite3
import uuid
import time
import threading

from MAIWR.config import MEMORY_DB_PATH, MAX_MEMORY_ENTRIES, MEMORY_DECAY_RATE


class MemoryDB:
    _instance = None
    _lock = threading.Lock()

    def __new__(cls, db_path=None):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    cls._instance._initialized = False
        return cls._instance

    def __init__(self, db_path=None):
        if self._initialized:
            return
        self._initialized = True
        self.db_path = db_path or MEMORY_DB_PATH
        self.conn = sqlite3.connect(self.db_path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self.cursor = self.conn.cursor()
        self._lock = threading.Lock()
        self._init_tables()

    def _init_tables(self):
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS memories (
                id TEXT PRIMARY KEY,
                content TEXT NOT NULL,
                category TEXT NOT NULL,
                source TEXT,
                weight REAL NOT NULL DEFAULT 0.5,
                heat REAL NOT NULL DEFAULT 0.0,
                access_count INTEGER NOT NULL DEFAULT 0,
                importance REAL NOT NULL DEFAULT 0.5,
                created_at REAL NOT NULL,
                updated_at REAL NOT NULL,
                last_accessed_at REAL NOT NULL
            )
        ''')
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS knowledge_relations (
                id TEXT PRIMARY KEY,
                source_memory_id TEXT NOT NULL,
                target_memory_id TEXT NOT NULL,
                relation_type TEXT NOT NULL,
                strength REAL NOT NULL DEFAULT 0.5,
                created_at REAL NOT NULL
            )
        ''')
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS conversation_history (
                id TEXT PRIMARY KEY,
                role TEXT NOT NULL,
                content TEXT NOT NULL,
                context TEXT,
                reward REAL NOT NULL DEFAULT 0.0,
                created_at REAL NOT NULL
            )
        ''')
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS learning_history (
                id TEXT PRIMARY KEY,
                topic TEXT NOT NULL,
                source TEXT,
                content_summary TEXT,
                knowledge_gained TEXT,
                duration REAL NOT NULL DEFAULT 0.0,
                reward REAL NOT NULL DEFAULT 0.0,
                created_at REAL NOT NULL
            )
        ''')
        self.cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_mem_category ON memories(category)
        ''')
        self.cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_mem_weight ON memories(weight)
        ''')
        self.cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_mem_heat ON memories(heat)
        ''')
        self.cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_conv_time ON conversation_history(created_at)
        ''')
        self.conn.commit()

    def add_memory(self, content, category="fact", source=None, weight=0.5, importance=0.5):
        with self._lock:
            now = time.time()
            mem_id = str(uuid.uuid4())
            self.cursor.execute(
                """INSERT INTO memories 
                   (id, content, category, source, weight, heat, access_count, importance, created_at, updated_at, last_accessed_at)
                   VALUES (?, ?, ?, ?, ?, 0.0, 0, ?, ?, ?, ?)""",
                (mem_id, content, category, source, weight, importance, now, now, now),
            )
            self.conn.commit()
            self._check_and_prune()
            return mem_id

    def get_memory(self, mem_id):
        with self._lock:
            self.cursor.execute("SELECT * FROM memories WHERE id = ?", (mem_id,))
            row = self.cursor.fetchone()
            if row:
                self._increment_access(mem_id)
                return dict(row)
            return None

    def search_memories(self, keyword=None, category=None, min_weight=0.0, limit=20):
        with self._lock:
            query = "SELECT * FROM memories WHERE 1=1"
            params = []
            if keyword:
                query += " AND content LIKE ?"
                params.append(f"%{keyword}%")
            if category:
                query += " AND category = ?"
                params.append(category)
            query += " AND weight >= ?"
            params.append(min_weight)
            query += " ORDER BY weight * 0.4 + heat * 0.3 + importance * 0.3 DESC LIMIT ?"
            params.append(limit)
            self.cursor.execute(query, params)
            results = [dict(row) for row in self.cursor.fetchall()]
            for mem in results:
                self._increment_access(mem["id"])
            return results

    def _increment_access(self, mem_id):
        now = time.time()
        self.cursor.execute(
            """UPDATE memories 
               SET access_count = access_count + 1, heat = heat + 0.1, last_accessed_at = ?
               WHERE id = ?""",
            (now, mem_id),
        )
        self.conn.commit()

    def update_memory_weight(self, mem_id, weight_delta):
        with self._lock:
            now = time.time()
            self.cursor.execute("SELECT weight FROM memories WHERE id = ?", (mem_id,))
            row = self.cursor.fetchone()
            if not row:
                return False
            new_weight = max(0.0, min(1.0, row["weight"] + weight_delta))
            self.cursor.execute(
                "UPDATE memories SET weight = ?, updated_at = ? WHERE id = ?",
                (new_weight, now, mem_id),
            )
            self.conn.commit()
            return True

    def apply_forgetting(self):
        with self._lock:
            self.cursor.execute(
                """UPDATE memories 
                   SET weight = MAX(0.0, weight - ?),
                       heat = MAX(0.0, heat - ? * 0.5)
                   WHERE access_count = 0 OR weight < 0.3""",
                (MEMORY_DECAY_RATE, MEMORY_DECAY_RATE),
            )
            self.conn.commit()
            return self.cursor.rowcount

    def _check_and_prune(self):
        self.cursor.execute("SELECT COUNT(*) FROM memories")
        count = self.cursor.fetchone()[0]
        if count > MAX_MEMORY_ENTRIES:
            to_remove = count - MAX_MEMORY_ENTRIES
            self.cursor.execute(
                """DELETE FROM memories WHERE id IN (
                    SELECT id FROM memories ORDER BY weight ASC, access_count ASC LIMIT ?
                )""",
                (to_remove,),
            )
            self.conn.commit()

    def get_stats(self):
        with self._lock:
            self.cursor.execute("SELECT COUNT(*) as count FROM memories")
            total = self.cursor.fetchone()["count"]
            self.cursor.execute("SELECT category, COUNT(*) as cnt FROM memories GROUP BY category")
            by_category = {row["category"]: row["cnt"] for row in self.cursor.fetchall()}
            self.cursor.execute("SELECT AVG(weight) as avg_w FROM memories")
            avg_weight = self.cursor.fetchone()["avg_w"] or 0.0
            return {
                "total_memories": total,
                "by_category": by_category,
                "average_weight": round(avg_weight, 4),
            }

    def add_conversation(self, role, content, context=None, reward=0.0):
        with self._lock:
            now = time.time()
            conv_id = str(uuid.uuid4())
            self.cursor.execute(
                """INSERT INTO conversation_history 
                   (id, role, content, context, reward, created_at)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (conv_id, role, content, context, reward, now),
            )
            self.conn.commit()
            return conv_id

    def get_recent_conversations(self, limit=20):
        with self._lock:
            self.cursor.execute(
                "SELECT * FROM conversation_history ORDER BY created_at DESC LIMIT ?",
                (limit,),
            )
            return [dict(row) for row in self.cursor.fetchall()]

    def add_learning_record(self, topic, source=None, content_summary=None, knowledge_gained=None, duration=0.0, reward=0.0):
        with self._lock:
            now = time.time()
            learn_id = str(uuid.uuid4())
            self.cursor.execute(
                """INSERT INTO learning_history 
                   (id, topic, source, content_summary, knowledge_gained, duration, reward, created_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                (learn_id, topic, source, content_summary, knowledge_gained, duration, reward, now),
            )
            self.conn.commit()
            return learn_id

    def add_relation(self, source_id, target_id, relation_type="related", strength=0.5):
        with self._lock:
            now = time.time()
            rel_id = str(uuid.uuid4())
            self.cursor.execute(
                """INSERT INTO knowledge_relations 
                   (id, source_memory_id, target_memory_id, relation_type, strength, created_at)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (rel_id, source_id, target_id, relation_type, strength, now),
            )
            self.conn.commit()
            return rel_id

    def get_related_memories(self, mem_id, limit=10):
        with self._lock:
            self.cursor.execute(
                """SELECT m.*, r.strength as rel_strength, r.relation_type as rel_type
                   FROM knowledge_relations r
                   JOIN memories m ON r.target_memory_id = m.id
                   WHERE r.source_memory_id = ?
                   ORDER BY r.strength DESC LIMIT ?""",
                (mem_id, limit),
            )
            return [dict(row) for row in self.cursor.fetchall()]

    def close(self):
        with self._lock:
            self.conn.close()


def main():
    db = MemoryDB()
    print("记忆数据库初始化完成")
    print(f"统计信息: {db.get_stats()}")

    mem_id1 = db.add_memory("水的化学式是H2O", category="fact", source="education", weight=0.8, importance=0.7)
    mem_id2 = db.add_memory("Python是一种解释型编程语言", category="technology", source="tech", weight=0.75, importance=0.6)
    mem_id3 = db.add_memory("地球绕太阳公转一周约365天", category="fact", source="science", weight=0.9, importance=0.8)
    print(f"\n添加了3条记忆")
    print(f"统计信息: {db.get_stats()}")

    results = db.search_memories(keyword="Python")
    print(f"\n搜索'Python'结果: {len(results)}条")
    for r in results:
        print(f"  - {r['content'][:50]} (权重: {r['weight']})")

    db.add_relation(mem_id1, mem_id3, "both_science", 0.6)
    related = db.get_related_memories(mem_id1)
    print(f"\n关联记忆数: {len(related)}")

    db.add_conversation("user", "你好", context="greeting")
    db.add_conversation("assistant", "你好！我是MAIWR。", context="greeting")
    recent = db.get_recent_conversations(limit=5)
    print(f"最近对话数: {len(recent)}")

    db.apply_forgetting()
    print(f"\n遗忘机制执行完成")

    db.close()


if __name__ == "__main__":
    main()
