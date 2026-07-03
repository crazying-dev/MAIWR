"""
主模块（Main Module）
包含奖惩机制进程和对外回答进程，
负责动机驱动和用户交互。
"""
from MAIWR.main.reward_process import RewardProcess, BehaviorRecord
from MAIWR.main.answer_process import AnswerProcess


def main():
    reward_proc = RewardProcess()
    answer_proc = AnswerProcess(reward_process=reward_proc)
    reward_proc.start()
    answer_proc.start()
    import time
    time.sleep(5)
    answer_proc.stop()
    reward_proc.stop()


__all__ = ["RewardProcess", "BehaviorRecord", "AnswerProcess"]
