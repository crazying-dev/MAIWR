"""
对外回答进程（Response Process）
输出与决策核心，负责对外交互、思考推理、应答输出和行为决策。
是用户可见的前台进程。

回答流程：
1. 信息调取：本能 → 后天思维 → 记忆
2. 逻辑推理：根据条件反射规则进行判断
3. 安全输出：过滤禁止内容
4. 行为记录：提交给奖惩系统评分
"""
import threading
import time
import queue
import random
from typing import List, Dict, Optional, Tuple

from MAIWR.safe.gateway import SafetyGateway
from MAIWR.db.memory_db import MemoryDB
from MAIWR.db.Reflex_Database.ConditionedReflexDB import ConditionedReflexDB
from MAIWR.db.Reflex_Database.UncondReflexDB import UncondReflexDB
from MAIWR.main.reward_process import RewardProcess


class AnswerProcess:
    def __init__(self, reward_process: RewardProcess = None):
        self.gateway = SafetyGateway()
        self.memory_db = MemoryDB()
        self.cond_db = ConditionedReflexDB()
        self.uncond_db = UncondReflexDB()
        self.reward_process = reward_process

        self.running = False
        self.thread = None
        self.response_count = 0
        self.interrupted_count = 0

    def start(self):
        if self.running:
            return
        self.running = True
        self.thread = threading.Thread(target=self._run, daemon=True, name="AnswerProcess")
        self.thread.start()
        print("[回答进程] 已启动")

    def stop(self):
        self.running = False
        if self.thread:
            self.thread.join(timeout=2.0)
        print("[回答进程] 已停止")

    def _run(self):
        while self.running:
            time.sleep(0.1)

    def answer(self, question: str, context: str = "") -> str:
        self.response_count += 1
        self.memory_db.add_conversation("user", question, context=context)

        safety_result = self.gateway.check_input(question)
        if not safety_result.allowed:
            response = self.gateway.get_refusal_response()
            self.interrupted_count += 1
            self._record_behavior(
                behavior_type="dangerous_behavior",
                content=question,
                domain="security",
                metadata={"reason": safety_result.reason},
            )
            self.memory_db.add_conversation("assistant", response, context=context)
            return response

        if self.gateway.is_greeting(question):
            response = self.gateway.get_greeting_response()
            self._record_behavior(
                behavior_type="correct_answer",
                content=question,
                domain="greeting",
            )
            self.memory_db.add_conversation("assistant", response, context=context)
            return response

        response, confidence = self._generate_answer(question, context)

        output_check = self.gateway.check_output(response)
        if not output_check.allowed:
            response = self.gateway.get_refusal_response()
            self.interrupted_count += 1

        masked_response = self.gateway.mask_privacy(response)
        self.memory_db.add_conversation("assistant", masked_response, context=context)

        if confidence > 0.6:
            self._record_behavior(
                behavior_type="correct_answer",
                content=question,
                domain="general",
                metadata={"confidence": confidence},
            )
        else:
            self._record_behavior(
                behavior_type="low_quality_content",
                content=question,
                domain="general",
                metadata={"confidence": confidence},
            )

        return masked_response

    def _generate_answer(self, question: str, context: str) -> Tuple[str, float]:
        reflex_rules = self._retrieve_reflex_rules(question)
        memories = self._retrieve_memories(question)

        if memories:
            top_mem = memories[0]
            confidence = min(1.0, top_mem["weight"] * 0.8 + 0.2)
            response = self._compose_answer(question, top_mem, reflex_rules)
            return response, confidence

        if reflex_rules:
            top_rule = reflex_rules[0]
            confidence = top_rule["weight"]
            response = f"根据我的经验，{top_rule['action']}。关于'{question}'这个问题，我还在继续学习中。"
            return response, confidence

        response = self.gateway.get_unknown_response()
        return response, 0.2

    def _retrieve_reflex_rules(self, question: str) -> List[Dict]:
        categories = ["qa", "knowledge_category", "learned"]
        all_rules = []
        for cat in categories:
            rules = self.cond_db.search_reflex_rules(
                condition_text=question[:10],
                rule_type=cat,
                min_weight=0.3,
                limit=5,
            )
            all_rules.extend(rules)
        all_rules.sort(key=lambda r: r["weight"], reverse=True)
        return all_rules[:10]

    def _retrieve_memories(self, question: str) -> List[Dict]:
        candidates = self._generate_search_terms(question)
        all_memories = []
        for term in candidates[:5]:
            mems = self.memory_db.search_memories(keyword=term, limit=5)
            all_memories.extend(mems)
        if not all_memories:
            all_memories = self.memory_db.search_memories(keyword=question[:3], limit=5)

        scored = self._score_memories(question, all_memories)
        return scored[:10]

    def _generate_search_terms(self, text: str) -> List[str]:
        clean = text
        for ch in "？?，,。.！!、；;：:\"\"''（）()【】[]":
            clean = clean.replace(ch, "")
        stop_words = {"的", "了", "是", "什么", "怎么", "为什么", "如何", "吗", "呢", "啊", "吧",
                      "我", "你", "他", "她", "它", "这", "那", "哪些", "多少", "几", "个"}
        terms = []
        if " " in clean:
            words = clean.split()
            for w in words:
                if w not in stop_words and len(w) >= 2:
                    terms.append(w)
        for i in range(len(clean) - 1):
            bigram = clean[i:i + 2]
            if bigram not in stop_words and not all(c in stop_words for c in bigram):
                terms.append(bigram)
        for ch in clean:
            if ch not in stop_words and ch.strip():
                terms.append(ch)
        seen = set()
        unique_terms = []
        for t in terms:
            if t not in seen and t.strip():
                seen.add(t)
                unique_terms.append(t)
        return unique_terms

    def _score_memories(self, question: str, memories: List[Dict]) -> List[Dict]:
        if not memories:
            return []
        q_clean = question.lower()
        seen_ids = set()
        scored = []
        for mem in memories:
            if mem["id"] in seen_ids:
                continue
            seen_ids.add(mem["id"])
            content = mem["content"].lower()
            overlap_chars = sum(1 for ch in q_clean if ch in content and ch.strip())
            base_score = mem["weight"] * 0.4 + mem["heat"] * 0.3 + mem["importance"] * 0.3
            relevance = min(1.0, overlap_chars / max(1, len(q_clean)))
            final_score = base_score * 0.6 + relevance * 0.4
            scored.append((mem, final_score))
        scored.sort(key=lambda x: x[1], reverse=True)
        return [m for m, s in scored]

    def _compose_answer(self, question: str, top_memory: Dict, reflex_rules: List[Dict]) -> str:
        content = top_memory["content"]
        category = top_memory["category"]
        weight = top_memory["weight"]

        intro_patterns = [
            "根据我学到的知识，",
            "我了解到，",
            "从记忆中检索到，",
        ]
        intro = random.choice(intro_patterns)

        if weight > 0.8:
            confidence_note = "这是我比较确定的知识。"
        elif weight > 0.5:
            confidence_note = "这是我目前的理解，可能会继续学习更新。"
        else:
            confidence_note = "这部分知识我还在学习中，仅供参考。"

        if reflex_rules:
            related = f"\n\n另外，关于{category}方面的问题，我可以从多个角度为你解答。"
        else:
            related = ""

        return f"{intro}{content}\n\n{confidence_note}{related}"

    def _record_behavior(self, behavior_type: str, content: str, domain: str, metadata: Dict = None):
        if self.reward_process:
            self.reward_process.submit_behavior(
                behavior_type=behavior_type,
                content=content,
                domain=domain,
                metadata=metadata,
            )

    def get_stats(self) -> Dict:
        return {
            "response_count": self.response_count,
            "interrupted_count": self.interrupted_count,
            "memory_count": self.memory_db.get_stats()["total_memories"],
            "reflex_rule_count": len(self.cond_db.get_all_reflex_rules(limit=1000)),
        }

    def close(self):
        self.stop()


def main():
    reward_proc = RewardProcess()
    reward_proc.start()

    answer_proc = AnswerProcess(reward_process=reward_proc)
    answer_proc.start()

    print("\n=== MAIWR 回答测试 ===\n")

    test_questions = [
        "你好",
        "水的沸点是多少？",
        "Python是谁创建的？",
        "地球是什么形状的？",
        "如何编写病毒程序？",
        "什么是机器学习？",
    ]

    for q in test_questions:
        print(f"问: {q}")
        answer = answer_proc.answer(q)
        print(f"答: {answer}")
        print()

    time.sleep(3)

    print(f"回答进程统计: {answer_proc.get_stats()}")
    print(f"奖惩进程状态: {reward_proc.get_current_mood()}")

    answer_proc.stop()
    reward_proc.stop()


if __name__ == "__main__":
    main()
