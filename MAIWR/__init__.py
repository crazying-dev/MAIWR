"""
MAIWR - Make a Artificial Intelligence With Reflex
仿生全自主学习智能体架构

核心架构：
- 四大进程：学习进程、记忆整理进程、奖惩机制进程、对外回答进程
- 三大数据库：记忆数据库、非条件反射数据库、条件反射数据库
- 安全网关：全局安全拦截
"""
from MAIWR.core import MAIWRCore
from MAIWR.config import *

__version__ = "0.1.0"
__all__ = ["MAIWRCore"]
