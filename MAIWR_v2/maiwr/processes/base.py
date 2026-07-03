"""进程基类 (Base Process)

所有 MAIWR 后台进程的抽象基类，提供统一的：
- 生命周期管理（start / stop / running 状态）
- 日志记录
- 异常处理
"""

import abc
import logging
import threading
import time
from typing import Optional
from ..exceptions import ProcessError


class BaseProcess(abc.ABC):
    """所有进程的抽象基类"""

    def __init__(self, name: str, cycle_interval: float = 5.0):
        self.name = name
        self.cycle_interval = cycle_interval
        self._thread: Optional[threading.Thread] = None
        self._stop_event = threading.Event()
        self._running = False
        self._cycle_count = 0
        self._logger = logging.getLogger(f"MAIWR.{name}")

    # ── 生命周期 ──────────────────────────────────────

    def start(self):
        """启动进程（以守护线程运行）"""
        if self._running:
            self._logger.warning(f"{self.name} 已在运行中")
            return

        self._stop_event.clear()
        self._thread = threading.Thread(
            target=self._run_loop,
            name=self.name,
            daemon=True,
        )
        self._thread.start()
        self._running = True
        self._logger.info(f"{self.name} 已启动 (周期={self.cycle_interval}s)")

    def stop(self):
        """停止进程"""
        if not self._running:
            return
        self._stop_event.set()
        self._running = False
        self._logger.info(f"{self.name} 已停止 (共运行 {self._cycle_count} 个周期)")

    @property
    def running(self) -> bool:
        return self._running

    @property
    def cycle_count(self) -> int:
        return self._cycle_count

    # ── 内部循环 ──────────────────────────────────────

    def _run_loop(self):
        """主循环"""
        while not self._stop_event.is_set():
            try:
                self._cycle()
                self._cycle_count += 1
            except Exception as e:
                self._logger.error(f"{self.name} 周期执行出错: {e}", exc_info=True)
            # 等待下一个周期（支持提前终止）
            self._stop_event.wait(self.cycle_interval)

    @abc.abstractmethod
    def _cycle(self):
        """每个周期的执行逻辑 - 子类必须实现"""
        raise NotImplementedError

    # ── 统计 ──────────────────────────────────────────

    def get_stats(self) -> dict:
        """获取进程统计"""
        return {
            "name": self.name,
            "running": self._running,
            "cycle_count": self._cycle_count,
            "cycle_interval": self.cycle_interval,
        }
