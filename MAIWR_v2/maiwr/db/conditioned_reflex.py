"""条件反射数据库 (Conditioned Reflex Database)

存储后天学习形成的思维模式：判断逻辑、行为偏好、规避规则、思考方式。
这些规则全部由学习、奖励、惩罚和主动生成推动，不断迭代修正。

设计原则：
- 可读写：规则随学习过程动态调整
- 可进化：通过奖惩机制优胜劣汰
- 优先级低于非条件反射（本能永远优先）
"""

import sqlite3
import threading
import uuid
from datetime import datetime
from typing import Optional, List
from ..config import settings
from ..exceptions import DatabaseError


def _new_id() -> str:
    return uuid.uuid4().hex[:16]


class ConditionedReflexDB:
    """条件反射数据库 - 单例"""

    _instance: Optional["ConditionedReflexDB"] = None
    _lock = threading.Lock()

    def __new__(cls) -> "ConditionedReflexDB":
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
                settings.database.conditioned_reflex_db_path,
                check_same_thread=False,
            )
            self._conn.row_factory = sqlite3.Row
            self._conn.execute("PRAGMA journal_mode=WAL")
        except sqlite3.Error as e:
            raise DatabaseError(f"无法连接条件反射数据库: {e}")

    def close(self):
        with self._db_lock:
            if self._conn:
                self._conn.close()
                self._conn = None

    def _create_tables(self):
        with self._db_lock:
            cur = self._conn.cursor()

            # 条件反射规则
            cur.execute("""
                CREATE TABLE IF NOT EXISTS reflex_rules (
                    id TEXT PRIMARY KEY,
                    condition_pattern TEXT NOT NULL,
                    action TEXT NOT NULL,
                    rule_type TEXT NOT NULL,
                    weight REAL NOT NULL DEFAULT 0.5,
                    hit_count INTEGER NOT NULL DEFAULT 0,
                    reward_score REAL NOT NULL DEFAULT 0.0,
                    created_at REAL NOT NULL,
                    updated_at REAL NOT NULL
                )
            """)
            cur.execute("""
                CREATE INDEX IF NOT EXISTS idx_reflex_condition
                ON reflex_rules(condition_pattern)
            """)
            cur.execute("""
                CREATE INDEX IF NOT EXISTS idx_reflex_type
                ON reflex_rules(rule_type)
            """)

            # 领域偏好
            cur.execute("""
                CREATE TABLE IF NOT EXISTS behavior_preferences (
                    id TEXT PRIMARY KEY,
                    domain TEXT NOT NULL UNIQUE,
                    preference_level REAL NOT NULL DEFAULT 0.5,
                    total_reward REAL NOT NULL DEFAULT 0.0,
                    total_penalty REAL NOT NULL DEFAULT 0.0,
                    interaction_count INTEGER NOT NULL DEFAULT 0,
                    created_at REAL NOT NULL,
                    updated_at REAL NOT NULL
                )
            """)
            cur.execute("""
                CREATE INDEX IF NOT EXISTS idx_pref_domain
                ON behavior_preferences(domain)
            """)

            # 规避规则
            cur.execute("""
                CREATE TABLE IF NOT EXISTS avoidance_rules (
                    id TEXT PRIMARY KEY,
                    trigger_pattern TEXT NOT NULL,
                    avoidance_action TEXT NOT NULL,
                    severity TEXT NOT NULL,
                    confidence REAL NOT NULL DEFAULT 0.5,
                    hit_count INTEGER NOT NULL DEFAULT 0,
                    created_at REAL NOT NULL,
                    updated_at REAL NOT NULL
                )
            """)

            # 思维模式
            cur.execute("""
                CREATE TABLE IF NOT EXISTS thinking_patterns (
                    id TEXT PRIMARY KEY,
                    pattern_name TEXT NOT NULL,
                    pattern_content TEXT NOT NULL,
                    usage_count INTEGER NOT NULL DEFAULT 0,
                    success_rate REAL NOT NULL DEFAULT 0.5,
                    created_at REAL NOT NULL,
                    updated_at REAL NOT NULL
                )
            """)

            self._conn.commit()

    # ── 条件反射规则操作 ──────────────────────────────

    def add_reflex_rule(self, condition: str, action: str, rule_type: str = "learned",
                        weight: float = 0.5) -> str:
        """添加条件反射规则"""
        now = datetime.now().timestamp()
        rid = _new_id()
        with self._db_lock:
            self._conn.execute(
                """INSERT INTO reflex_rules (id, condition_pattern, action, rule_type,
                   weight, hit_count, reward_score, created_at, updated_at)
                   VALUES (?, ?, ?, ?, ?, 0, 0.0, ?, ?)""",
                (rid, condition, action, rule_type, weight, now, now),
            )
            self._conn.commit()
        return rid

    def search_reflex_rules(self, pattern: str, rule_type: Optional[str] = None) -> List[dict]:
        """搜索条件反射规则"""
        with self._db_lock:
            if rule_type:
                rows = self._conn.execute(
                    """SELECT * FROM reflex_rules
                       WHERE (condition_pattern LIKE ? OR action LIKE ?)
                       AND rule_type = ?
                       ORDER BY weight DESC, hit_count DESC""",
                    (f"%{pattern}%", f"%{pattern}%", rule_type),
                ).fetchall()
            else:
                rows = self._conn.execute(
                    """SELECT * FROM reflex_rules
                       WHERE condition_pattern LIKE ? OR action LIKE ?
                       ORDER BY weight DESC, hit_count DESC""",
                    (f"%{pattern}%", f"%{pattern}%"),
                ).fetchall()
            return [dict(r) for r in rows]

    def get_all_reflex_rules(self, min_weight: float = 0.0) -> List[dict]:
        """获取所有条件反射规则"""
        with self._db_lock:
            rows = self._conn.execute(
                "SELECT * FROM reflex_rules WHERE weight >= ? ORDER BY weight DESC",
                (min_weight,),
            ).fetchall()
            return [dict(r) for r in rows]

    def update_reflex_rule_weight(self, rule_id: str, delta: float):
        """更新规则权重"""
        now = datetime.now().timestamp()
        with self._db_lock:
            self._conn.execute(
                """UPDATE reflex_rules SET weight = weight + ?,
                   hit_count = hit_count + 1, updated_at = ?
                   WHERE id = ?""",
                (delta, now, rule_id),
            )
            self._conn.commit()

    # ── 领域偏好操作 ──────────────────────────────────

    def update_preference(self, domain: str, reward: float = 0.0, penalty: float = 0.0):
        """更新领域偏好"""
        now = datetime.now().timestamp()
        with self._db_lock:
            existing = self._conn.execute(
                "SELECT * FROM behavior_preferences WHERE domain = ?",
                (domain,),
            ).fetchone()

            if existing:
                # 偏好度调整 = 学习率 * 净奖励
                net = reward - penalty
                delta = settings.reward.learning_rate * net
                new_level = max(0.0, min(1.0, existing["preference_level"] + delta))
                self._conn.execute(
                    """UPDATE behavior_preferences
                       SET preference_level = ?, total_reward = total_reward + ?,
                           total_penalty = total_penalty + ?,
                           interaction_count = interaction_count + 1,
                           updated_at = ?
                       WHERE id = ?""",
                    (new_level, reward, penalty, now, existing["id"]),
                )
            else:
                pid = _new_id()
                self._conn.execute(
                    """INSERT INTO behavior_preferences
                       (id, domain, preference_level, total_reward, total_penalty,
                        interaction_count, created_at, updated_at)
                       VALUES (?, ?, ?, ?, ?, 1, ?, ?)""",
                    (pid, domain, 0.5 + settings.reward.learning_rate * (reward - penalty),
                     reward, penalty, now, now),
                )
            self._conn.commit()

    def get_top_preferences(self, limit: int = 5) -> List[dict]:
        """获取偏好度最高的领域"""
        with self._db_lock:
            rows = self._conn.execute(
                "SELECT * FROM behavior_preferences ORDER BY preference_level DESC LIMIT ?",
                (limit,),
            ).fetchall()
            return [dict(r) for r in rows]

    def get_preference(self, domain: str) -> Optional[dict]:
        """获取特定领域偏好"""
        with self._db_lock:
            row = self._conn.execute(
                "SELECT * FROM behavior_preferences WHERE domain = ?",
                (domain,),
            ).fetchone()
            return dict(row) if row else None

    # ── 规避规则操作 ──────────────────────────────────

    def add_avoidance_rule(self, trigger: str, action: str = "avoid",
                           severity: str = "medium", confidence: float = 0.5) -> str:
        """添加规避规则"""
        now = datetime.now().timestamp()
        aid = _new_id()
        with self._db_lock:
            self._conn.execute(
                """INSERT INTO avoidance_rules
                   (id, trigger_pattern, avoidance_action, severity, confidence,
                    hit_count, created_at, updated_at)
                   VALUES (?, ?, ?, ?, ?, 0, ?, ?)""",
                (aid, trigger, action, severity, confidence, now, now),
            )
            self._conn.commit()
        return aid

    def check_avoidance(self, content: str) -> List[dict]:
        """检查内容是否需要规避"""
        if not content:
            return []
        content_lower = content.lower()
        with self._db_lock:
            rows = self._conn.execute(
                "SELECT * FROM avoidance_rules WHERE confidence >= 0.3"
            ).fetchall()
            results = []
            for row in rows:
                if row["trigger_pattern"].lower() in content_lower:
                    # 命中次数+1
                    self._conn.execute(
                        "UPDATE avoidance_rules SET hit_count = hit_count + 1, updated_at = ? WHERE id = ?",
                        (datetime.now().timestamp(), row["id"]),
                    )
                    results.append(dict(row))
            self._conn.commit()
            return results

    def get_all_avoidance_rules(self) -> List[dict]:
        """获取所有规避规则"""
        with self._db_lock:
            rows = self._conn.execute(
                "SELECT * FROM avoidance_rules ORDER BY severity DESC, confidence DESC"
            ).fetchall()
            return [dict(r) for r in rows]

    # ── 思维模式操作 ──────────────────────────────────

    def add_thinking_pattern(self, name: str, content: str) -> str:
        """添加思维模式"""
        now = datetime.now().timestamp()
        tid = _new_id()
        with self._db_lock:
            self._conn.execute(
                """INSERT INTO thinking_patterns
                   (id, pattern_name, pattern_content, usage_count, success_rate, created_at, updated_at)
                   VALUES (?, ?, ?, 0, 0.5, ?, ?)""",
                (tid, name, content, now, now),
            )
            self._conn.commit()
        return tid

    def get_thinking_patterns(self, min_success_rate: float = 0.0) -> List[dict]:
        """获取思维模式"""
        with self._db_lock:
            rows = self._conn.execute(
                "SELECT * FROM thinking_patterns WHERE success_rate >= ? ORDER BY usage_count DESC",
                (min_success_rate,),
            ).fetchall()
            return [dict(r) for r in rows]

    # ── 清理与维护 ────────────────────────────────────

    def prune_low_weight_rules(self, min_weight: float = 0.1):
        """清理低权重规则"""
        with self._db_lock:
            self._conn.execute("DELETE FROM reflex_rules WHERE weight < ?", (min_weight,))
            self._conn.execute("DELETE FROM avoidance_rules WHERE confidence < ?", (min_weight,))
            self._conn.commit()

    def get_stats(self) -> dict:
        """获取统计信息"""
        with self._db_lock:
            return {
                "reflex_rules": self._conn.execute("SELECT COUNT(*) FROM reflex_rules").fetchone()[0],
                "preferences": self._conn.execute("SELECT COUNT(*) FROM behavior_preferences").fetchone()[0],
                "avoidance_rules": self._conn.execute("SELECT COUNT(*) FROM avoidance_rules").fetchone()[0],
                "thinking_patterns": self._conn.execute("SELECT COUNT(*) FROM thinking_patterns").fetchone()[0],
            }
