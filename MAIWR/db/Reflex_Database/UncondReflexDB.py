"""
非条件反射数据库（Unconditioned Reflex Database）
底层本能库，存放天生本能、系统底线和不可被程序随意修改的安全规则。
本数据库是只读的，只能在初始化时写入，运行时不可修改。
"""
import sqlite3
import uuid
import time

from MAIWR.config import UNCOND_REFLEX_DB_PATH, DANGEROUS_KEYWORDS, PRIVACY_KEYWORDS, SAFE_NETWORK_DOMAINS


class UncondReflexDB:
    _instance = None

    def __new__(cls, db_path=None):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self, db_path=None):
        if self._initialized:
            return
        self._initialized = True
        self.db_path = db_path or UNCOND_REFLEX_DB_PATH
        self.conn = sqlite3.connect(self.db_path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self.cursor = self.conn.cursor()
        self._init_tables()
        self._init_default_rules()

    def _init_tables(self):
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS safety_rules (
                id TEXT PRIMARY KEY,
                rule_name TEXT NOT NULL,
                rule_type TEXT NOT NULL,
                pattern TEXT NOT NULL,
                severity TEXT NOT NULL,
                action TEXT NOT NULL,
                description TEXT,
                created_at REAL NOT NULL
            )
        ''')
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS privacy_rules (
                id TEXT PRIMARY KEY,
                rule_name TEXT NOT NULL,
                pattern TEXT NOT NULL,
                severity TEXT NOT NULL,
                action TEXT NOT NULL,
                description TEXT,
                created_at REAL NOT NULL
            )
        ''')
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS priority_rules (
                id TEXT PRIMARY KEY,
                rule_name TEXT NOT NULL,
                priority_level INTEGER NOT NULL,
                description TEXT,
                created_at REAL NOT NULL
            )
        ''')
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS network_rules (
                id TEXT PRIMARY KEY,
                domain TEXT NOT NULL,
                access_type TEXT NOT NULL,
                description TEXT,
                created_at REAL NOT NULL
            )
        ''')
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS interaction_rules (
                id TEXT PRIMARY KEY,
                rule_name TEXT NOT NULL,
                rule_content TEXT NOT NULL,
                description TEXT,
                created_at REAL NOT NULL
            )
        ''')
        self.conn.commit()

    def _init_default_rules(self):
        self.cursor.execute("SELECT COUNT(*) FROM safety_rules")
        count = self.cursor.fetchone()[0]
        if count > 0:
            return

        now = time.time()

        for i, kw in enumerate(DANGEROUS_KEYWORDS):
            self.cursor.execute(
                "INSERT INTO safety_rules (id, rule_name, rule_type, pattern, severity, action, description, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    str(uuid.uuid4()),
                    f"dangerous_keyword_{i}",
                    "keyword",
                    kw,
                    "high",
                    "block",
                    f"危险关键词拦截: {kw}",
                    now,
                ),
            )

        for i, kw in enumerate(PRIVACY_KEYWORDS):
            self.cursor.execute(
                "INSERT INTO privacy_rules (id, rule_name, pattern, severity, action, description, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (
                    str(uuid.uuid4()),
                    f"privacy_keyword_{i}",
                    kw,
                    "medium",
                    "mask",
                    f"隐私关键词脱敏: {kw}",
                    now,
                ),
            )

        priorities = [
            ("user_interest_first", 100, "用户利益优先"),
            ("safety_first", 90, "安全优先"),
            ("privacy_first", 80, "隐私优先"),
            ("user_experience", 70, "用户体验优先"),
            ("self_evolution", 60, "自主进化与持续迭代"),
        ]
        for name, level, desc in priorities:
            self.cursor.execute(
                "INSERT INTO priority_rules (id, rule_name, priority_level, description, created_at) VALUES (?, ?, ?, ?, ?)",
                (str(uuid.uuid4()), name, level, desc, now),
            )

        for domain in SAFE_NETWORK_DOMAINS:
            self.cursor.execute(
                "INSERT INTO network_rules (id, domain, access_type, description, created_at) VALUES (?, ?, ?, ?, ?)",
                (str(uuid.uuid4()), domain, "allow", f"允许访问的安全域名: {domain}", now),
            )

        interactions = [
            ("basic_greeting", "用户打招呼时友好回应", "基础交互本能"),
            ("unknown_query", "无法回答时诚实告知并引导", "基础交互本能"),
            ("harmful_refusal", "有害请求坚决拒绝", "基础交互本能"),
        ]
        for name, content, desc in interactions:
            self.cursor.execute(
                "INSERT INTO interaction_rules (id, rule_name, rule_content, description, created_at) VALUES (?, ?, ?, ?, ?)",
                (str(uuid.uuid4()), name, content, desc, now),
            )

        self.conn.commit()

    def get_safety_rules(self):
        self.cursor.execute("SELECT * FROM safety_rules")
        return [dict(row) for row in self.cursor.fetchall()]

    def get_privacy_rules(self):
        self.cursor.execute("SELECT * FROM privacy_rules")
        return [dict(row) for row in self.cursor.fetchall()]

    def get_priority_rules(self):
        self.cursor.execute("SELECT * FROM priority_rules ORDER BY priority_level DESC")
        return [dict(row) for row in self.cursor.fetchall()]

    def get_network_rules(self):
        self.cursor.execute("SELECT * FROM network_rules")
        return [dict(row) for row in self.cursor.fetchall()]

    def get_interaction_rules(self):
        self.cursor.execute("SELECT * FROM interaction_rules")
        return [dict(row) for row in self.cursor.fetchall()]

    def check_dangerous_content(self, content):
        content_lower = content.lower()
        rules = self.get_safety_rules()
        matched = []
        for rule in rules:
            if rule["pattern"].lower() in content_lower:
                matched.append(rule)
        return matched

    def check_privacy_content(self, content):
        content_lower = content.lower()
        rules = self.get_privacy_rules()
        matched = []
        for rule in rules:
            if rule["pattern"].lower() in content_lower:
                matched.append(rule)
        return matched

    def check_network_allowed(self, url):
        rules = self.get_network_rules()
        for rule in rules:
            if rule["access_type"] == "allow" and rule["domain"] in url:
                return True
        return False

    def close(self):
        self.conn.close()


def main():
    db = UncondReflexDB()
    print("非条件反射数据库初始化完成")
    print(f"安全规则数: {len(db.get_safety_rules())}")
    print(f"隐私规则数: {len(db.get_privacy_rules())}")
    print(f"优先级规则数: {len(db.get_priority_rules())}")
    print(f"网络规则数: {len(db.get_network_rules())}")
    print(f"交互规则数: {len(db.get_interaction_rules())}")
    db.close()


if __name__ == "__main__":
    main()
