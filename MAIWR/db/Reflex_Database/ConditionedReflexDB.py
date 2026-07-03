"""
条件反射数据库（Conditioned Reflex Database）
后天思维库，存放智能体通过学习、反馈、试错和奖惩机制形成的行为模式。
存储学习形成的判断逻辑、试错得到的决策规则、行为偏好与规避规则等。
本数据库可读写，由学习和奖惩进程动态更新。
"""
import sqlite3
import uuid
import time
import threading

from MAIWR.config import CONDITIONED_REFLEX_DB_PATH


class ConditionedReflexDB:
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
        self.db_path = db_path or CONDITIONED_REFLEX_DB_PATH
        self.conn = sqlite3.connect(self.db_path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self.cursor = self.conn.cursor()
        self._lock = threading.Lock()
        self._init_tables()

    def _init_tables(self):
        self.cursor.execute('''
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
        ''')
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS behavior_preferences (
                id TEXT PRIMARY KEY,
                domain TEXT NOT NULL,
                preference_level REAL NOT NULL DEFAULT 0.5,
                total_reward REAL NOT NULL DEFAULT 0.0,
                total_penalty REAL NOT NULL DEFAULT 0.0,
                interaction_count INTEGER NOT NULL DEFAULT 0,
                created_at REAL NOT NULL,
                updated_at REAL NOT NULL
            )
        ''')
        self.cursor.execute('''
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
        ''')
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS thinking_patterns (
                id TEXT PRIMARY KEY,
                pattern_name TEXT NOT NULL,
                pattern_content TEXT NOT NULL,
                usage_count INTEGER NOT NULL DEFAULT 0,
                success_rate REAL NOT NULL DEFAULT 0.5,
                created_at REAL NOT NULL,
                updated_at REAL NOT NULL
            )
        ''')
        self.cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_reflex_condition ON reflex_rules(condition_pattern)
        ''')
        self.cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_reflex_type ON reflex_rules(rule_type)
        ''')
        self.cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_pref_domain ON behavior_preferences(domain)
        ''')
        self.conn.commit()

    def add_reflex_rule(self, condition_pattern, action, rule_type="learned", weight=0.5):
        with self._lock:
            now = time.time()
            rule_id = str(uuid.uuid4())
            self.cursor.execute(
                """INSERT INTO reflex_rules 
                   (id, condition_pattern, action, rule_type, weight, hit_count, reward_score, created_at, updated_at) 
                   VALUES (?, ?, ?, ?, ?, 0, 0.0, ?, ?)""",
                (rule_id, condition_pattern, action, rule_type, weight, now, now),
            )
            self.conn.commit()
            return rule_id

    def update_reflex_rule(self, rule_id, reward_delta=0.0, hit=False):
        with self._lock:
            now = time.time()
            self.cursor.execute("SELECT * FROM reflex_rules WHERE id = ?", (rule_id,))
            row = self.cursor.fetchone()
            if not row:
                return False
            new_score = row["reward_score"] + reward_delta
            new_hits = row["hit_count"] + (1 if hit else 0)
            new_weight = max(0.0, min(1.0, 0.5 + new_score * 0.1))
            self.cursor.execute(
                """UPDATE reflex_rules 
                   SET reward_score = ?, hit_count = ?, weight = ?, updated_at = ?
                   WHERE id = ?""",
                (new_score, new_hits, new_weight, now, rule_id),
            )
            self.conn.commit()
            return True

    def search_reflex_rules(self, condition_text=None, rule_type=None, min_weight=0.0, limit=20):
        with self._lock:
            query = "SELECT * FROM reflex_rules WHERE 1=1"
            params = []
            if condition_text:
                query += " AND condition_pattern LIKE ?"
                params.append(f"%{condition_text}%")
            if rule_type:
                query += " AND rule_type = ?"
                params.append(rule_type)
            query += " AND weight >= ?"
            params.append(min_weight)
            query += " ORDER BY weight DESC, hit_count DESC LIMIT ?"
            params.append(limit)
            self.cursor.execute(query, params)
            return [dict(row) for row in self.cursor.fetchall()]

    def get_all_reflex_rules(self, limit=100):
        with self._lock:
            self.cursor.execute(
                "SELECT * FROM reflex_rules ORDER BY weight DESC, hit_count DESC LIMIT ?",
                (limit,),
            )
            return [dict(row) for row in self.cursor.fetchall()]

    def update_preference(self, domain, reward=0.0, penalty=0.0):
        with self._lock:
            now = time.time()
            self.cursor.execute("SELECT * FROM behavior_preferences WHERE domain = ?", (domain,))
            row = self.cursor.fetchone()
            if row:
                new_reward = row["total_reward"] + reward
                new_penalty = row["total_penalty"] + penalty
                new_count = row["interaction_count"] + 1
                total = new_reward + new_penalty
                pref_level = new_reward / total if total > 0 else 0.5
                self.cursor.execute(
                    """UPDATE behavior_preferences 
                       SET total_reward = ?, total_penalty = ?, interaction_count = ?, 
                           preference_level = ?, updated_at = ?
                       WHERE domain = ?""",
                    (new_reward, new_penalty, new_count, pref_level, now, domain),
                )
            else:
                pref_id = str(uuid.uuid4())
                total = reward + penalty
                pref_level = reward / total if total > 0 else 0.5
                self.cursor.execute(
                    """INSERT INTO behavior_preferences 
                       (id, domain, preference_level, total_reward, total_penalty, interaction_count, created_at, updated_at)
                       VALUES (?, ?, ?, ?, ?, 1, ?, ?)""",
                    (pref_id, domain, pref_level, reward, penalty, now, now),
                )
            self.conn.commit()

    def get_top_preferences(self, limit=10):
        with self._lock:
            self.cursor.execute(
                "SELECT * FROM behavior_preferences ORDER BY preference_level DESC, interaction_count DESC LIMIT ?",
                (limit,),
            )
            return [dict(row) for row in self.cursor.fetchall()]

    def add_avoidance_rule(self, trigger_pattern, avoidance_action, severity="medium", confidence=0.5):
        with self._lock:
            now = time.time()
            rule_id = str(uuid.uuid4())
            self.cursor.execute(
                """INSERT INTO avoidance_rules 
                   (id, trigger_pattern, avoidance_action, severity, confidence, hit_count, created_at, updated_at)
                   VALUES (?, ?, ?, ?, ?, 0, ?, ?)""",
                (rule_id, trigger_pattern, avoidance_action, severity, confidence, now, now),
            )
            self.conn.commit()
            return rule_id

    def check_avoidance(self, content):
        with self._lock:
            content_lower = content.lower()
            self.cursor.execute("SELECT * FROM avoidance_rules ORDER BY confidence DESC")
            rules = [dict(row) for row in self.cursor.fetchall()]
            matched = []
            for rule in rules:
                if rule["trigger_pattern"].lower() in content_lower:
                    matched.append(rule)
            return matched

    def add_thinking_pattern(self, pattern_name, pattern_content):
        with self._lock:
            now = time.time()
            pattern_id = str(uuid.uuid4())
            self.cursor.execute(
                """INSERT INTO thinking_patterns 
                   (id, pattern_name, pattern_content, usage_count, success_rate, created_at, updated_at)
                   VALUES (?, ?, ?, 0, 0.5, ?, ?)""",
                (pattern_id, pattern_name, pattern_content, now, now),
            )
            self.conn.commit()
            return pattern_id

    def get_thinking_patterns(self, limit=20):
        with self._lock:
            self.cursor.execute(
                "SELECT * FROM thinking_patterns ORDER BY success_rate DESC, usage_count DESC LIMIT ?",
                (limit,),
            )
            return [dict(row) for row in self.cursor.fetchall()]

    def close(self):
        with self._lock:
            self.conn.close()


def main():
    db = ConditionedReflexDB()
    print("条件反射数据库初始化完成")
    print(f"反射规则数: {len(db.get_all_reflex_rules())}")
    print(f"偏好记录数: {len(db.get_top_preferences())}")
    print(f"规避规则数: {len(db.check_avoidance('test'))}")
    print(f"思维模式数: {len(db.get_thinking_patterns())}")

    rule_id = db.add_reflex_rule("用户问天气", "查询天气预报并回答", "qa", weight=0.7)
    print(f"\n新增反射规则: {rule_id}")
    db.update_reflex_rule(rule_id, reward_delta=0.5, hit=True)
    print(f"规则数: {len(db.get_all_reflex_rules())}")

    db.update_preference("科技", reward=1.0, penalty=0.0)
    db.update_preference("科技", reward=0.8, penalty=0.2)
    print(f"\nTop 偏好: {db.get_top_preferences()}")

    db.add_avoidance_rule("涉及隐私", "拒绝回答并说明原因", "high", confidence=0.9)
    print(f"规避检查结果: {db.check_avoidance('涉及隐私的内容')}")

    db.close()


if __name__ == "__main__":
    main()
