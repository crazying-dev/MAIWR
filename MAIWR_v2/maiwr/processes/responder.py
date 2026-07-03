"""对外回答进程 (Answer Process)

负责对外部查询做出响应，采用三级响应策略：
1. 本能检查 → 安全网关拦截（危险/问候/隐私）
2. 条件反射匹配 → 直接从条件反射库中检索
3. 记忆检索 → 从记忆数据库中搜索相关知识
4. LLM 生成 → 启用 LLM 时利用语言模型生成回答

综合所有层的输出，生成最终响应。
"""

import logging
from typing import Optional

from ..config import settings
from ..db.memory_db import MemoryDB
from ..db.conditioned_reflex import ConditionedReflexDB
from ..safe.gateway import SafetyGateway
from ..models import SecurityCheckResult
from .base import BaseProcess


logger = logging.getLogger("MAIWR.AnswerProcess")


class AnswerProcess(BaseProcess):
    """对外回答进程：生成用户响应"""

    def __init__(self):
        super().__init__(name="AnswerProcess", cycle_interval=settings.answer_process.cycle_interval)
        self._memory_db = MemoryDB()
        self._cond_db = ConditionedReflexDB()
        self._gateway = SafetyGateway()
        self._pending_queries = []
        self._last_response: Optional[str] = None
        self._last_reasoning: Optional[str] = None

    def submit_query(self, query: str) -> str:
        """提交用户查询并返回响应"""
        self._logger.info(f"收到查询: {query[:80]}")

        # 1. 安全检查
        check = self._gateway.check_input(query)
        if not check.allowed:
            response = self._gateway.get_refusal_response()
            # 记录违规行为
            self._gateway.record_violation(query, severity=check.severity)
            self._last_response = response
            self._last_reasoning = f"安全拦截: {check.reason}"
            return response

        # 2. 问候检测
        if self._gateway.is_greeting(query):
            response = self._gateway.get_greeting_response()
            self._last_response = response
            self._last_reasoning = "问候响应"
            # 记录对话
            self._memory_db.add_conversation("user", query, reward=0.1)
            self._memory_db.add_conversation("assistant", response)
            return response

        # 3. 三级回答生成
        response, reasoning = self._generate_response(query)
        self._last_response = response
        self._last_reasoning = reasoning

        # 4. 安全检查输出
        output_check = self._gateway.check_output(response)
        if not output_check.allowed:
            response = self._gateway.mask_privacy(response)

        # 5. 记录对话
        self._memory_db.add_conversation("user", query)
        self._memory_db.add_conversation("assistant", response)

        return response

    def _cycle(self):
        """后台维护周期"""
        # 回答进程的后台任务：清理和优化
        self._logger.debug("回答进程维护周期")
        # 目前沉淀，主要响应通过 submit_query 处理
        pass

    # ── 三级回答生成 ──────────────────────────────────

    def _generate_response(self, query: str) -> tuple:
        """三级响应生成"""
        reasoning_parts = []

        # ── Level 1: 条件反射匹配 ──
        reflex_results = self._cond_db.search_reflex_rules(query)
        if reflex_results:
            best = reflex_results[0]
            reasoning_parts.append(f"条件反射匹配: {best['action'][:50]}")
            # 更新命中次数
            self._cond_db.update_reflex_rule_weight(best["id"], 0.05)

        # ── Level 2: 记忆检索 ──
        memory_results = self._memory_db.search_memories(query, limit=5)
        if memory_results:
            best_memory = memory_results[0]
            reasoning_parts.append(f"记忆检索: {best_memory['content'][:50]} (相关度={best_memory['relevance']:.2f})")

        # ── Level 3: LLM 生成 ──
        llm_response = None
        if settings.llm.enabled:
            llm_response = self._call_llm(query, memory_results)
            if llm_response:
                reasoning_parts.append("LLM生成回答")

        # ── 组装最终回答 ──
        if llm_response:
            response = llm_response
        elif memory_results:
            # 基于记忆生成回答
            response = self._build_response_from_memories(query, memory_results)
        elif reflex_results:
            response = reflex_results[0]["action"]
        else:
            response = self._gateway.get_unknown_response()

        reasoning = "; ".join(reasoning_parts) if reasoning_parts else "无匹配规则"
        return response, reasoning

    # ── LLM 调用 ──────────────────────────────────────

    def _call_llm(self, query: str, context: list) -> Optional[str]:
        """调用大语言模型"""
        if not settings.llm.enabled or not settings.llm.api_key:
            return None

        try:
            from openai import OpenAI

            client = OpenAI(
                api_key=settings.llm.api_key,
                base_url=settings.llm.api_base,
            )

            messages = [
                {
                    "role": "system",
                    "content": "你是一个名为 MAIWR 的仿生全自主学习智能体助手。"
                               "你拥有自己的记忆、反射机制和情感系统。"
                               "回答应该自然、友好、有深度。"
                               "注意：你正在与你的用户对话，不是作为 ChatGPT。"
                               f"当前情绪状态: {self._get_mood_context()}"
                }
            ]

            # 添加上下文记忆
            for mem in context[:3]:
                messages.append({
                    "role": "assistant",
                    "content": f"[我的记忆] {mem['content'][:200]}"
                })

            messages.append({"role": "user", "content": query})

            response = client.chat.completions.create(
                model=settings.llm.model,
                messages=messages,
                max_tokens=settings.llm.max_tokens,
                temperature=settings.llm.temperature,
            )

            return response.choices[0].message.content

        except Exception as e:
            self._logger.error(f"LLM 调用失败: {e}")
            return None

    # ── 辅助方法 ──────────────────────────────────────

    def _build_response_from_memories(self, query: str, memories: list) -> str:
        """基于记忆构建响应"""
        if not memories:
            return self._gateway.get_unknown_response()

        # 提取最相关的记忆内容
        top = memories[0]
        content = top["content"]

        # 如果有多个相关记忆，组合
        if len(memories) >= 2:
            for mem in memories[1:3]:
                if mem["relevance"] > 0.3:
                    content += f"\n另外，我还了解到：{mem['content'][:100]}"

        # 安全检查
        check = self._gateway.check_output(content)
        if not check.allowed:
            content = self._gateway.mask_privacy(content)

        return content

    def _get_mood_context(self) -> str:
        """获取情绪上下文描述"""
        # 从 reward_process 获取情绪状态
        try:
            from .rewarder import RewardProcess
            rp = RewardProcess()
            return f"情绪={rp.mood}, 情绪值={rp.mood_value:.2f}"
        except Exception:
            return "情绪=neutral"

    def get_stats(self) -> dict:
        stats = super().get_stats()
        stats.update({
            "last_reasoning": self._last_reasoning,
        })
        return stats
