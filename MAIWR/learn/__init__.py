"""
学习模块（Learn Module）
负责全局感知与探索，是智能体的"眼睛、耳朵和探索欲望"。
"""
from MAIWR.learn.process import LearnProcess, LearningMaterial


def main():
    process = LearnProcess()
    process.start()
    import time
    time.sleep(10)
    process.stop()


__all__ = ["LearnProcess", "LearningMaterial"]
