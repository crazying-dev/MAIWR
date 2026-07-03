"""记忆数据库 (Memory Database)

存储智能体积累的长期知识与交互经验：
- 事实知识、经验、案例、数据与资料
- 对话历史与学习历史
- 知识权重、热度和访问次数

特点：可增长、可遗忘、可迭代，持续存储"知识内容"。
"""

import sqlite3
import threading
import uuid
from datetime import datetime
from typing import Optional, List, Tuple
from ..config import settings
from ..exceptions import DatabaseError
from ..models import KnowledgeRelation


def _new_id() -> str:
    return uuid.uuid4().hex[:16]


class MemoryDB:
    """记忆数据库 - 单例"""

    _instance: Optional["MemoryDB"] = None
    _lock = threading.Lock()

    def __new__(cls) -> "MemoryDB":
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return
        self._initialized = True
        self._db_lock = threading.Lock()
        self._conn: Optional[sqlite3.Connection] = None
        self._connect()
        self._create_tables()

    def _connect(self):
        try:
            self._conn = sqlite3.connect(
                settings.database.memory_db_path,
                check_same_thread=False,
            )
            self._conn.row_factory = sqlite3.Row
            self._conn.execute("PRAGMA journal_mode=WAL")
        except sqlite3.Error as e:
            raise DatabaseError(f"无法连接记忆数据库: {e}")

    def close(self):
        with self._db_lock:
            if self._conn:
                self._conn.close()
                self._conn = None

    def _create_tables(self):
        with self._db_lock:
            cur = self._conn.cursor()

            # 核心记忆表
            cur.execute("""
                CREATE TABLE IF NOT EXISTS memories (
                    id TEXT PRIMARY KEY,
                    content TEXT NOT NULL,
                    category TEXT NOT NULL DEFAULT 'general',
                    source TEXT DEFAULT 'unknown',
                    weight REAL NOT NULL DEFAULT 0.5,
                    heat REAL NOT NULL DEFAULT 0.0,
                    access_count INTEGER NOT NULL DEFAULT 0,
                    importance REAL NOT NULL DEFAULT 0.5,
                    created_at REAL NOT NULL,
                    updated_at REAL NOT NULL,
                    last_accessed_at REAL NOT NULL
                )
            """)
            cur.execute("""
                CREATE INDEX IF NOT EXISTS idx_mem_category
                ON memories(category)
            """)
            cur.execute("""
                CREATE INDEX IF NOT EXISTS idx_mem_weight
                ON memories(weight DESC)
            """)
            cur.execute("""
                CREATE INDEX IF NOT EXISTS idx_mem_heat
                ON memories(heat DESC)
            """)

            # 知识关联表
            cur.execute("""
                CREATE TABLE IF NOT EXISTS knowledge_relations (
                    id TEXT PRIMARY KEY,
                    source_memory_id TEXT NOT NULL,
                    target_memory_id TEXT NOT NULL,
                    relation_type TEXT NOT NULL,
                    strength REAL NOT NULL DEFAULT 0.5,
                    created_at REAL NOT NULL,
                    FOREIGN KEY (source_memory_id) REFERENCES memories(id),
                    FOREIGN KEY (target_memory_id) REFERENCES memories(id)
                )
            """)

            # 对话历史表
            cur.execute("""
                CREATE TABLE IF NOT EXISTS conversation_history (
                    id TEXT PRIMARY KEY,
                    role TEXT NOT NULL,
                    content TEXT NOT NULL,
                    context TEXT,
                    reward REAL NOT NULL DEFAULT 0.0,
                    created_at REAL NOT NULL
                )
            """)
            cur.execute("""
                CREATE INDEX IF NOT EXISTS idx_conv_time
                ON conversation_history(created_at DESC)
            """)

            # 学习历史表
            cur.execute("""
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
            """)

            self._conn.commit()

    # ── 记忆 CRUD ─────────────────────────────────────

    def add_memory(self, content: str, category: str = "general",
                   source: str = "unknown", weight: float = 0.5,
                   importance: float = 0.5) -> str:
        """添加一条记忆"""
        now = datetime.now().timestamp()
        mid = _new_id()

        # 检查重复
        existing = self._find_similar(content)
        if existing:
            # 更新权重和热度
            self._update_existing_memory(existing["id"], weight)
            return existing["id"]

        with self._db_lock:
            self._conn.execute(
                """INSERT INTO memories (id, content, category, source, weight, heat,
                   access_count, importance, created_at, updated_at, last_accessed_at)
                   VALUES (?, ?, ?, ?, ?, 0.0, 0, ?, ?, ?, ?)""",
                (mid, content, category, source, weight, importance, now, now, now),
            )
            self._conn.commit()
        return mid

    def _find_similar(self, content: str, threshold: float = 0.85) -> Optional[dict]:
        """查找高度相似的内容（简单字符重叠率）"""
        if not content:
            return None
        words = set(content.lower().split())
        if not words:
            return None

        with self._db_lock:
            memories = self._conn.execute(
                "SELECT * FROM memories"
            ).fetchall()
            for mem in memories:
                mem_words = set(mem["content"].lower().split())
                if not mem_words:
                    continue
                overlap = len(words & mem_words) / max(len(words), len(mem_words))
                if overlap >= threshold:
                    return dict(mem)
        return None

    def _update_existing_memory(self, mid: str, weight_delta: float):
        """更新已有记忆的权重"""
        now = datetime.now().timestamp()
        with self._db_lock:
            self._conn.execute(
                """UPDATE memories SET weight = weight + ?,
                   heat = heat + 0.1, access_count = access_count + 1,
                   updated_at = ?, last_accessed_at = ?
                   WHERE id = ?""",
                (weight_delta, now, now, mid),
            )
            self._conn.commit()

    def get_memory(self, mid: str) -> Optional[dict]:
        """获取单条记忆"""
        with self._db_lock:
            row = self._conn.execute(
                "SELECT * FROM memories WHERE id = ?", (mid,)
            ).fetchone()
            if row:
                now = datetime.now().timestamp()
                self._conn.execute(
                    """UPDATE memories SET access_count = access_count + 1,
                       heat = heat + 0.05, last_accessed_at = ? WHERE id = ?""",
                    (now, mid),
                )
                self._conn.commit()
                return dict(row)
            return None

    def search_memories(self, query: str, limit: int = 10) -> List[dict]:
        """搜索记忆"""
        if not query:
            return []

        # 生成搜索词（分词 + 二元组 + 单字）
        terms = self._generate_search_terms(query)
        if not terms:
            return []

        with self._db_lock:
            # 用 LIKE 搜索
            conditions = " OR ".join(["content LIKE ?" for _ in terms])
            params = [f"%{t}%" for t in terms]
            rows = self._conn.execute(
                f"SELECT * FROM memories WHERE {conditions} ORDER BY weight DESC, heat DESC LIMIT ?",
                (*params, limit),
            ).fetchall()

            results = []
            for row in rows:
                mem = dict(row)
                # 计算相关性得分
                relevance = self._calc_relevance(query, mem["content"])
                mem["relevance"] = relevance
                # 综合分数
                mem["score"] = (
                    relevance * 0.4 +
                    mem["weight"] * 0.3 +
                    mem["heat"] * 0.15 +
                    mem["importance"] * 0.15
                )
                results.append(mem)

            # 按综合分数排序
            results.sort(key=lambda x: x["score"], reverse=True)
            return results[:limit]

    def _generate_search_terms(self, text: str) -> List[str]:
        """生成搜索词列表"""
        text = text.strip().lower()
        if not text:
            return []

        # 分词
        words = text.split()
        terms = set(words)

        # 二元组
        for i in range(len(words) - 1):
            terms.add(f"{words[i]} {words[i + 1]}")

        # 过滤停用词后的单个中文字符
        stop_words = {"的", "了", "是", "在", "和", "就", "都", "而", "及", "与",
                      "着", "或", "一个", "没有", "我们", "你们", "他们", "它们",
                      "这个", "那个", "什么", "怎么", "如何", "为什么", "可以"}
        for w in words:
            if len(w) == 1 and w not in stop_words:
                terms.add(w)

        return list(terms)

    def _calc_relevance(self, query: str, content: str) -> float:
        """计算查询与记忆内容的相关性"""
        q_words = set(query.lower().split())
        c_words = set(content.lower().split())
        if not q_words or not c_words:
            return 0.0
        intersection = q_words & c_words
        if not intersection:
            return 0.0
        # 综合精确率和召回率
        precision = len(intersection) / len(q_words)
        recall = len(intersection) / len(c_words)
        if precision + recall == 0:
            return 0.0
        return 2 * (precision * recall) / (precision + recall)

    # ── 记忆维护 ──────────────────────────────────────

    def apply_forgetting(self, decay_rate: Optional[float] = None):
        """应用遗忘机制"""
        rate = decay_rate or settings.database.memory_decay_rate
        threshold = 0.3
        now = datetime.now().timestamp()

        with self._db_lock:
            # 低权重记忆衰减
            self._conn.execute(
                """UPDATE memories SET weight = weight - ?
                   WHERE weight < ? AND weight > 0.01""",
                (rate, threshold),
            )
            # 低热度记忆衰减
            self._conn.execute(
                """UPDATE memories SET heat = heat - ? / 2
                   WHERE heat > 0.01""",
                (rate,),
            )
            # 重置零权重
            self._conn.execute(
                "UPDATE memories SET weight = 0.01 WHERE weight <= 0.01 AND access_count > 0"
            )
            # 清理长时间未访问的低价值记忆
            cutoff = now - 86400 * 30  # 30天
            self._conn.execute(
                "DELETE FROM memories WHERE last_accessed_at < ? AND weight < 0.1",
                (cutoff,),
            )
            self._conn.commit()

    def prune_excess_memories(self):
        """清理超出上限的记忆"""
        max_entries = settings.database.max_memory_entries
        with self._db_lock:
            count = self._conn.execute("SELECT COUNT(*) FROM memories").fetchone()[0]
            if count <= max_entries:
                return

            # 删除最低权重 + 最低访问的记忆
            excess = count - max_entries + 100  # 多删一些保留缓冲
            self._conn.execute(
                """DELETE FROM memories WHERE id IN (
                    SELECT id FROM memories ORDER BY weight ASC, access_count ASC LIMIT ?
                )""",
                (excess,),
            )
            self._conn.commit()

    # ── 对话历史 ──────────────────────────────────────

    def add_conversation(self, role: str, content: str, context: Optional[str] = None,
                         reward: float = 0.0) -> str:
        """添加对话记录"""
        now = datetime.now().timestamp()
        cid = _new_id()
        with self._db_lock:
            self._conn.execute(
                "INSERT INTO conversation_history VALUES (?, ?, ?, ?, ?, ?)",
                (cid, role, content, context, reward, now),
            )
            self._conn.commit()
        return cid

    def get_recent_conversations(self, limit: int = 10) -> List[dict]:
        """获取最近的对话"""
        with self._db_lock:
            rows = self._conn.execute(
                "SELECT * FROM conversation_history ORDER BY created_at DESC LIMIT ?",
                (limit,),
            ).fetchall()
            return [dict(r) for r in reversed(rows)]

    # ── 学习历史 ──────────────────────────────────────

    def add_learning_record(self, topic: str, source: str, summary: str,
                            knowledge: str, duration: float = 0.0,
                            reward: float = 0.0) -> str:
        """添加学习记录"""
        now = datetime.now().timestamp()
        lid = _new_id()
        with self._db_lock:
            self._conn.execute(
                """INSERT INTO learning_history
                   (id, topic, source, content_summary, knowledge_gained,
                    duration, reward, created_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                (lid, topic, source, summary, knowledge, duration, reward, now),
            )
            self._conn.commit()
        return lid

    # ── 知识关联 ──────────────────────────────────────

    def add_relation(self, source_id: str, target_id: str, rel_type: str,
                     strength: float = 0.5) -> str:
        """添加知识关联"""
        now = datetime.now().timestamp()
        rid = _new_id()
        with self._db_lock:
            self._conn.execute(
                "INSERT INTO knowledge_relations VALUES (?, ?, ?, ?, ?, ?)",
                (rid, source_id, target_id, rel_type, strength, now),
            )
            self._conn.commit()
        return rid

    def get_related_memories(self, mid: str) -> List[dict]:
        """获取与某记忆关联的其他记忆"""
        with self._db_lock:
            rows = self._conn.execute(
                """SELECT m.*, r.relation_type, r.strength
                   FROM memories m
                   JOIN knowledge_relations r ON m.id = r.target_memory_id
                   WHERE r.source_memory_id = ?
                   UNION
                   SELECT m.*, r.relation_type, r.strength
                   FROM memories m
                   JOIN knowledge_relations r ON m.id = r.source_memory_id
                   WHERE r.target_memory_id = ?
                   ORDER BY r.strength DESC""",
                (mid, mid),
            ).fetchall()
            return [dict(r) for r in rows]

    # ── 统计 ──────────────────────────────────────────

    def get_stats(self) -> dict:
        """获取数据库统计"""
        with self._db_lock:
            total = self._conn.execute("SELECT COUNT(*) FROM memories").fetchone()[0]
            avg_weight = self._conn.execute(
                "SELECT COALESCE(AVG(weight), 0) FROM memories"
            ).fetchone()[0]
            avg_heat = self._conn.execute(
                "SELECT COALESCE(AVG(heat), 0) FROM memories"
            ).fetchone()[0]
            conversations = self._conn.execute(
                "SELECT COUNT(*) FROM conversation_history"
            ).fetchone()[0]
            relations = self._conn.execute(
                "SELECT COUNT(*) FROM knowledge_relations"
            ).fetchone()[0]
            learning = self._conn.execute(
                "SELECT COUNT(*) FROM learning_history"
            ).fetchone()[0]
            return {
                "total_memories": total,
                "avg_weight": round(avg_weight, 4),
                "avg_heat": round(avg_heat, 4),
                "conversations": conversations,
                "relations": relations,
                "learning_records": learning,
            }
