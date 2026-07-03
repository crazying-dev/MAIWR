"""
记忆模块（Memory Module）
负责知识归纳、逻辑提炼、记忆存储、遗忘机制和知识迭代。
是智能体的"大脑皮层思考系统"。
"""
from MAIWR.memory.process import MemoryProcess


def main():
    process = MemoryProcess()
    process.start()
    import time
    time.sleep(10)
    process.stop()


__all__ = ["MemoryProcess"]
