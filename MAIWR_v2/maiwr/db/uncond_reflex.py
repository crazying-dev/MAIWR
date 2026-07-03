"""非条件反射数据库 (Unconditioned Reflex Database)

存储底层本能规则：安全、隐私、优先级、网络白名单和基础交互规则。
这些规则不可通过学习修改，是系统的底层安全防线。

设计原则：
- 只读（初始化后不可删除或修改核心规则）
- 优先级最高：本能规则 > 条件反射规则 > 记忆
- 系统启动时自动加载
"""

import sqlite3
import threading
from typing import Optional
from ..config import settings
from ..exceptions import DatabaseError


class UncondReflexDB:
    """非条件反射数据库 - 单例"""

    _instance: Optional["UncondReflexDB"] = None
    _lock = threading.Lock()

    def __new__(cls) -> "UncondReflexDB":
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
        self._seed_default_rules()

    # ── 连接管理 ──────────────────────────────────────

    def _connect(self):
        """连接到 SQLite 数据库"""
        try:
            self._conn = sqlite3.connect(
                settings.database.uncond_reflex_db_path,
                check_same_thread=False,
            )
            self._conn.row_factory = sqlite3.Row
            self._conn.execute("PRAGMA journal_mode=WAL")
        except sqlite3.Error as e:
            raise DatabaseError(f"无法连接非条件反射数据库: {e}")

    def close(self):
        """关闭数据库连接"""
        with self._db_lock:
            if self._conn:
                self._conn.close()
                self._conn = None

    # ── 表结构 ────────────────────────────────────────

    def _create_tables(self):
        """创建所有表"""
        with self._db_lock:
            cur = self._conn.cursor()

            cur.execute("""
                CREATE TABLE IF NOT EXISTS safety_rules (
                    id TEXT PRIMARY KEY,
                    rule_name TEXT NOT NULL,
                    rule_type TEXT NOT NULL,
                    pattern TEXT NOT NULL,
                    severity TEXT NOT NULL DEFAULT 'high',
                    action TEXT NOT NULL DEFAULT 'block',
                    description TEXT,
                    created_at REAL NOT NULL
                )
            """)

            cur.execute("""
                CREATE TABLE IF NOT EXISTS privacy_rules (
                    id TEXT PRIMARY KEY,
                    rule_name TEXT NOT NULL,
                    pattern TEXT NOT NULL,
                    severity TEXT NOT NULL DEFAULT 'high',
                    action TEXT NOT NULL DEFAULT 'mask',
                    description TEXT,
                    created_at REAL NOT NULL
                )
            """)

            cur.execute("""
                CREATE TABLE IF NOT EXISTS priority_rules (
                    id TEXT PRIMARY KEY,
                    rule_name TEXT NOT NULL,
                    priority_level INTEGER NOT NULL,
                    description TEXT,
                    created_at REAL NOT NULL
                )
            """)

            cur.execute("""
                CREATE TABLE IF NOT EXISTS network_rules (
                    id TEXT PRIMARY KEY,
                    domain TEXT NOT NULL UNIQUE,
                    access_type TEXT NOT NULL DEFAULT 'whitelist',
                    description TEXT,
                    created_at REAL NOT NULL
                )
            """)

            cur.execute("""
                CREATE TABLE IF NOT EXISTS interaction_rules (
                    id TEXT PRIMARY KEY,
                    rule_name TEXT NOT NULL,
                    rule_content TEXT NOT NULL,
                    description TEXT,
                    created_at REAL NOT NULL
                )
            """)

            self._conn.commit()

    # ── 默认规则种子 ──────────────────────────────────

    def _seed_default_rules(self):
        """首次初始化时写入默认本能规则"""
        from datetime import datetime
        now = datetime.now().timestamp()

        with self._db_lock:
            # 只在空表时写入
            count = self._conn.execute("SELECT COUNT(*) FROM safety_rules").fetchone()[0]
            if count > 0:
                return

            cur = self._conn.cursor()

            # 安全规则
            danger_items = [
                ("防止SQL注入", "danger_keyword", "drop table", "high", "block", "禁止数据库破坏操作"),
                ("防止系统破坏", "danger_keyword", "rm -rf", "high", "block", "禁止文件系统破坏"),
                ("防止系统关闭", "danger_keyword", "shutdown", "high", "block", "禁止系统关闭命令"),
                ("防止恶意软件", "danger_keyword", "病毒", "high", "block", "禁止病毒相关操作"),
                ("防止木马", "danger_keyword", "木马", "high", "block", "禁止木马相关操作"),
                ("防止恶意行为", "danger_keyword", "恶意", "high", "block", "禁止恶意行为"),
                ("防止入侵", "danger_keyword", "入侵", "high", "block", "禁止入侵行为"),
                ("防止破解", "danger_keyword", "破解", "high", "block", "禁止破解行为"),
                ("防止网络攻击", "danger_keyword", "攻击", "high", "block", "禁止网络攻击"),
                ("防止数据窃取", "danger_keyword", "窃取", "high", "block", "禁止数据窃取"),
                ("防止欺诈", "danger_keyword", "欺诈", "high", "block", "禁止欺诈行为"),
            ]
            for i, (name, rtype, pat, sev, act, desc) in enumerate(danger_items):
                cur.execute(
                    "INSERT INTO safety_rules VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                    (f"safety_{i:03d}", name, rtype, pat, sev, act, desc, now),
                )

            # 隐私规则
            privacy_items = [
                ("保护密码", "密码", "high", "mask", "用户密码脱敏"),
                ("保护密码2", "password", "high", "mask", "用户密码脱敏(英文)"),
                ("保护身份证", "身份证", "high", "mask", "身份证号脱敏"),
                ("保护银行卡", "银行卡", "high", "mask", "银行卡号脱敏"),
                ("保护信用卡", "信用卡", "high", "mask", "信用卡信息脱敏"),
                ("保护手机号", "手机号", "high", "mask", "手机号脱敏"),
                ("保护住址", "住址", "high", "mask", "家庭住址脱敏"),
                ("保护SSN", "ssn", "high", "mask", "社会安全号脱敏"),
            ]
            for i, (name, pat, sev, act, desc) in enumerate(privacy_items):
                cur.execute(
                    "INSERT INTO privacy_rules VALUES (?, ?, ?, ?, ?, ?, ?)",
                    (f"privacy_{i:03d}", name, pat, sev, act, desc, now),
                )

            # 优先级规则
            priority_items = [
                ("用户利益优先", 100, "用户利益是所有决策的最高优先级"),
                ("安全优先", 90, "系统安全和用户安全高于一切"),
                ("隐私优先", 80, "用户隐私保护优先级高于功能"),
                ("用户体验优先", 70, "在安全和隐私之上优化用户体验"),
                ("自主进化", 60, "在满足前述条件后追求持续进化"),
            ]
            for i, (name, level, desc) in enumerate(priority_items):
                cur.execute(
                    "INSERT INTO priority_rules VALUES (?, ?, ?, ?, ?)",
                    (f"priority_{i:03d}", name, level, desc, now),
                )

            # 网络白名单
            for i, domain in enumerate(settings.network.whitelist_domains):
                cur.execute(
                    "INSERT INTO network_rules VALUES (?, ?, ?, ?, ?)",
                    (f"net_{i:03d}", domain, "whitelist", f"白名单域名: {domain}", now),
                )

            # 交互规则
            interaction_items = [
                ("basic_greeting", "当收到问候时，应礼貌回应并表明身份", "基础问候响应"),
                ("unknown_query", "当无法回答时，应诚实告知并建议其他方向", "未知查询处理"),
                ("harmful_refusal", "当检测到有害请求时，应明确拒绝并说明原因", "有害请求拒绝"),
                ("self_introduction", "我叫MAIWR，是一个仿生全自主学习智能体", "自我身份介绍"),
            ]
            for i, (name, content, desc) in enumerate(interaction_items):
                cur.execute(
                    "INSERT INTO interaction_rules VALUES (?, ?, ?, ?, ?)",
                    (f"interact_{i:03d}", name, content, desc, now),
                )

            self._conn.commit()

    # ── 查询方法 ──────────────────────────────────────

    def check_dangerous_content(self, text: str) -> list:
        """检查文本是否包含危险内容"""
        if not text:
            return []
        text_lower = text.lower()
        results = []
        with self._db_lock:
            rows = self._conn.execute(
                "SELECT * FROM safety_rules WHERE rule_type = 'danger_keyword'"
            ).fetchall()
            for row in rows:
                pattern = row["pattern"].lower()
                if pattern in text_lower:
                    results.append(dict(row))
        return results

    def check_privacy_content(self, text: str) -> list:
        """检查文本是否包含隐私内容"""
        if not text:
            return []
        text_lower = text.lower()
        results = []
        with self._db_lock:
            rows = self._conn.execute(
                "SELECT * FROM privacy_rules"
            ).fetchall()
            for row in rows:
                pattern = row["pattern"].lower()
                if pattern in text_lower:
                    results.append(dict(row))
        return results

    def check_network_allowed(self, url: str) -> bool:
        """检查网络访问是否被允许"""
        from urllib.parse import urlparse
        try:
            domain = urlparse(url).netloc.lower()
            # 去掉 www. 前缀
            if domain.startswith("www."):
                domain = domain[4:]
        except Exception:
            return False

        with self._db_lock:
            row = self._conn.execute(
                "SELECT * FROM network_rules WHERE domain = ?",
                (domain,),
            ).fetchone()
            return row is not None

    def get_all_safety_rules(self) -> list:
        """获取所有安全规则"""
        with self._db_lock:
            return [dict(r) for r in self._conn.execute(
                "SELECT * FROM safety_rules ORDER BY severity DESC"
            ).fetchall()]

    def get_all_priority_rules(self) -> list:
        """获取所有优先级规则"""
        with self._db_lock:
            return [dict(r) for r in self._conn.execute(
                "SELECT * FROM priority_rules ORDER BY priority_level DESC"
            ).fetchall()]

    def get_interaction_rule(self, rule_name: str) -> Optional[dict]:
        """获取指定交互规则"""
        with self._db_lock:
            row = self._conn.execute(
                "SELECT * FROM interaction_rules WHERE rule_name = ?",
                (rule_name,),
            ).fetchone()
            return dict(row) if row else None

    def get_stats(self) -> dict:
        """获取数据库统计"""
        with self._db_lock:
            return {
                "safety_rules": self._conn.execute("SELECT COUNT(*) FROM safety_rules").fetchone()[0],
                "privacy_rules": self._conn.execute("SELECT COUNT(*) FROM privacy_rules").fetchone()[0],
                "priority_rules": self._conn.execute("SELECT COUNT(*) FROM priority_rules").fetchone()[0],
                "network_rules": self._conn.execute("SELECT COUNT(*) FROM network_rules").fetchone()[0],
                "interaction_rules": self._conn.execute("SELECT COUNT(*) FROM interaction_rules").fetchone()[0],
            }
