"""学习进程 (Learn Process)

负责自主从外部世界获取新知识：
- 定时爬取白名单网站获取新信息
- 读取本地文件内容
- 将新知识存储到记忆数据库
- 记录学习历史

如果 LLM 和网络功能启用，可以自动进行更高层次的语义学习。
"""

import logging
import random
from datetime import datetime
from typing import List, Optional

from ..config import settings
from ..db.memory_db import MemoryDB
from ..db.conditioned_reflex import ConditionedReflexDB
from ..safe.gateway import SafetyGateway
from .base import BaseProcess

logger = logging.getLogger("MAIWR.LearnProcess")


class LearnProcess(BaseProcess):
    """学习进程：负责获取新知识"""

    def __init__(self):
        super().__init__(name="LearnProcess", cycle_interval=settings.learn_process.cycle_interval)
        self._memory_db = MemoryDB()
        self._cond_db = ConditionedReflexDB()
        self._gateway = SafetyGateway()
        self._exploration_topics = []

    def _cycle(self):
        """每个周期执行的学习任务"""
        self._logger.debug("学习周期开始")

        # 1. 自主探索新知识
        self._explore_new_knowledge()

        # 2. 如果网络启用，尝试网络爬取
        if settings.network.enabled:
            self._web_crawl()

        # 3. 记录学习
        self._record_learning_progress()

    # ── 自主探索 ──────────────────────────────────────

    def _explore_new_knowledge(self):
        """自主探索新知识"""
        try:
            # 从条件反射中获取偏好领域
            preferences = self._cond_db.get_top_preferences(limit=3)
            domains = [p["domain"] for p in preferences]

            # 随机选择领域进行探索
            if domains:
                domain = random.choice(domains)
            else:
                domain = random.choice(["general", "science", "technology", "history"])

            # 如果有 LLM 支持，可以生成学习内容
            if settings.llm.enabled:
                # 留空给 LLM 学习（由外部集成触发）
                pass
            else:
                # 离线模式：生成简单的模拟学习内容
                self._generate_synthetic_knowledge(domain)

        except Exception as e:
            self._logger.error(f"自主探索失败: {e}")

    def _generate_synthetic_knowledge(self, domain: str):
        """离线模式下生成模拟学习内容"""
        # 这些在真实场景中应由网络爬取或 LLM 提供
        # 这里仅作为架构演示
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        content = f"[离线学习记录] 在领域 '{domain}' 中的探索时间戳: {timestamp}"

        memory_id = self._memory_db.add_memory(
            content=content,
            category=domain,
            source="self_exploration",
            weight=0.3,
            importance=0.2,
        )

        self._logger.debug(f"新增知识 (id={memory_id}): {content[:60]}")

    # ── 网络爬取 ──────────────────────────────────────

    def _web_crawl(self):
        """网络爬取新知识"""
        # 检查网络访问是否允许
        if not settings.network.enabled:
            return

        domains = settings.network.whitelist_domains
        if not domains:
            return

        try:
            domain = random.choice(domains)
            url = f"https://www.{domain}"

            # 安全检查
            if not self._gateway.check_network_access(url):
                self._logger.warning(f"网络访问被拦截: {url}")
                return

            # 实际的网络爬取（使用 requests + BeautifulSoup）
            # 这里导入依赖，避免强制安装
            try:
                import requests
                from bs4 import BeautifulSoup

                response = requests.get(
                    url,
                    timeout=settings.network.request_timeout,
                    headers={
                        "User-Agent": settings.network.user_agent,
                    },
                )

                if response.status_code == 200:
                    soup = BeautifulSoup(response.text, "lxml")
                    # 提取标题和文本
                    title = soup.title.string if soup.title else url
                    text = soup.get_text(separator=" ", strip=True)[:500]

                    # 安全检查输出
                    check = self._gateway.check_output(text)
                    if not check.allowed:
                        text = self._gateway.mask_privacy(text)

                    # 存入记忆
                    memory_id = self._memory_db.add_memory(
                        content=text,
                        category="web_crawled",
                        source=url,
                        weight=0.6,
                        importance=0.4,
                    )
                    self._logger.info(f"网络爬取成功: {title[:50]} -> id={memory_id}")
                else:
                    self._logger.warning(f"网络请求失败: {url} (HTTP {response.status_code})")

            except ImportError:
                self._logger.warning("缺少网络爬取依赖 (requests/beautifulsoup4)，跳过网络学习")
            except Exception as e:
                self._logger.error(f"网络爬取出错: {e}")

        except Exception as e:
            self._logger.error(f"网络访问出错: {e}")

    # ── 学习记录 ──────────────────────────────────────

    def _record_learning_progress(self):
        """记录学习进度"""
        try:
            stats = self._memory_db.get_stats()
            cond_stats = self._cond_db.get_stats()
            self._logger.debug(
                f"学习状态: 记忆数={stats['total_memories']}, "
                f"条件反射数={cond_stats['reflex_rules']}"
            )
        except Exception as e:
            self._logger.error(f"记录学习进度失败: {e}")

    def set_exploration_topics(self, topics: List[str]):
        """设置探索主题"""
        self._exploration_topics = topics
        self._logger.info(f"探索主题已设置: {topics}")
