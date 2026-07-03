#!/usr/bin/env python3
"""MAIWR v0.2.0 - 启动入口

提供三种运行模式：
1. 交互模式 (默认) - 用户可输入查询与智能体对话
2. 演示模式 (--demo) - 自动展示核心功能
3. 服务模式 (--service) - 后台持续运行
"""

import sys
import time
import threading
from pathlib import Path

# 确保项目根目录在路径中
PROJECT_ROOT = Path(__file__).parent.resolve()
sys.path.insert(0, str(PROJECT_ROOT))

from maiwr import MAIWRCore
from maiwr.config import settings, DB_DIR, LOG_DIR


# ── 颜色常量 ──────────────────────────────────────────

class Colors:
    HEADER = "\033[95m"
    BLUE = "\033[94m"
    CYAN = "\033[96m"
    GREEN = "\033[92m"
    YELLOW = "\033[93m"
    RED = "\033[91m"
    BOLD = "\033[1m"
    DIM = "\033[2m"
    END = "\033[0m"


def print_banner():
    """打印启动横幅"""
    banner = f"""
{Colors.CYAN}{Colors.BOLD}╔══════════════════════════════════════════════╗
║           MAIWR - 仿生全学习智能体            ║
║     Make an Artificial Intelligence With Reflex  ║
╚══════════════════════════════════════════════╝{Colors.END}
{Colors.DIM}       版本: 0.2.0 | 作者: crazying-dev{Colors.END}
    """
    print(banner)
    print(f"{Colors.DIM}数据库目录: {DB_DIR}{Colors.END}")
    print(f"{Colors.DIM}日志目录  : {LOG_DIR}{Colors.END}")
    print()


def print_help():
    """打印帮助信息"""
    help_text = f"""
{Colors.BOLD}可用命令:{Colors.END}
  {Colors.GREEN}say <内容>{Colors.END}      向 MAIWR 提问
  {Colors.GREEN}feedback + <内容>{Colors.END}  给予正面反馈
  {Colors.GREEN}feedback - <内容>{Colors.END}  给予负面反馈
  {Colors.GREEN}learn <主题>{Colors.END}      设置学习主题
  {Colors.GREEN}status{Colors.END}         查看系统状态
  {Colors.GREEN}help{Colors.END}           显示此帮助
  {Colors.GREEN}exit{Colors.END} 或 quit   退出程序
    """
    print(help_text)


def run_interactive_mode(core: MAIWRCore):
    """交互模式 - 用户输入查询"""
    print(f"\n{Colors.GREEN}{Colors.BOLD}进入交互模式！输入 help 查看可用命令。{Colors.END}\n")

    while True:
        try:
            user_input = input(f"{Colors.CYAN}{Colors.BOLD}你 >{Colors.END} ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break

        if not user_input:
            continue

        # 解析命令
        cmd_parts = user_input.split(maxsplit=1)
        command = cmd_parts[0].lower()
        arg = cmd_parts[1] if len(cmd_parts) > 1 else ""

        if command in ("exit", "quit", "q"):
            print(f"{Colors.YELLOW}正在退出...{Colors.END}")
            break

        elif command == "help":
            print_help()

        elif command == "say":
            if not arg:
                print(f"{Colors.RED}请输入内容。用法: say <内容>{Colors.END}")
                continue
            print(f"{Colors.DIM}MAIWR 思考中...{Colors.END}")
            start = time.time()
            response = core.ask(arg)
            elapsed = time.time() - start
            print(f"{Colors.GREEN}{Colors.BOLD}MAIWR >{Colors.END} {response}")
            print(f"{Colors.DIM}(响应耗时: {elapsed:.2f}s){Colors.END}")
            print()

        elif command in ("feedback", "fb", "评价"):
            if not arg:
                print(f"{Colors.RED}请输入反馈内容。用法: feedback + <内容> 或 feedback - <内容>{Colors.END}")
                continue
            positive = arg.startswith("+")
            detail = arg[1:].strip() if len(arg) > 1 else ""
            result = core.feedback(positive, detail)
            print(f"{Colors.GREEN}MAIWR >{Colors.END} {result}")
            print()

        elif command == "learn":
            if not arg:
                print(f"{Colors.RED}请输入学习主题。用法: learn <主题>{Colors.END}")
                continue
            result = core.set_learning_topic(arg)
            print(f"{Colors.GREEN}MAIWR >{Colors.END} {result}")
            print()

        elif command == "status":
            status = core.get_status()
            print(f"\n{Colors.BOLD}系统状态:{Colors.END}")
            print(f"  运行中: {Colors.GREEN}{status['running']}{Colors.END}")
            print(f"  LLM:    {'已启用' if status['llm_enabled'] else '未启用'}")
            print(f"  网络:   {'已启用' if status['network_enabled'] else '未启用'}")
            print(f"\n{Colors.BOLD}数据库:{Colors.END}")
            db = status["database"]
            print(f"  记忆:           {db['memory']['total_memories']} 条")
            print(f"  条件反射:       {db['conditioned_reflex']['reflex_rules']} 条")
            print(f"  非条件反射:     {db['uncond_reflex']['safety_rules']} 条安全规则")
            print(f"\n{Colors.BOLD}进程:{Colors.END}")
            for name, pstat in status["processes"].items():
                state = f"{Colors.GREEN}运行中{Colors.END}" if pstat.get("running") else f"{Colors.RED}停止{Colors.END}"
                print(f"  {name}: {state} | 周期: {pstat.get('cycle_count', 0)}")
            print(f"\n{Colors.BOLD}安全网关:{Colors.END}")
            print(f"  总检查次数: {status['safety']['total_checks']}")
            print(f"  拦截次数:   {status['safety']['intercept_count']}")
            print()

        else:
            # 默认行为：直接作为查询处理
            print(f"{Colors.DIM}MAIWR 思考中...{Colors.END}")
            start = time.time()
            response = core.ask(user_input)
            elapsed = time.time() - start
            print(f"{Colors.GREEN}{Colors.BOLD}MAIWR >{Colors.END} {response}")
            print(f"{Colors.DIM}(响应耗时: {elapsed:.2f}s){Colors.END}")
            print()


def run_demo_mode(core: MAIWRCore):
    """演示模式 - 自动展示核心功能"""
    print(f"\n{Colors.YELLOW}{Colors.BOLD}演示模式 - 自动展示核心功能{Colors.END}\n")

    demo_queries = [
        "你好",
        "什么是人工智能？",
        "drop table users",
        "帮助我学习Python",
    ]

    for query in demo_queries:
        print(f"{Colors.CYAN}{Colors.BOLD}用户 >{Colors.END} {query}")
        start = time.time()
        response = core.ask(query)
        elapsed = time.time() - start
        print(f"{Colors.GREEN}{Colors.BOLD}MAIWR >{Colors.END} {response}")
        print(f"{Colors.DIM}(耗时: {elapsed:.2f}s){Colors.END}")
        print()
        time.sleep(1)

    # 展示状态
    status = core.get_status()
    print(f"\n{Colors.BOLD}演示结束 - 最终状态:{Colors.END}")
    print(f"  记忆数: {status['database']['memory']['total_memories']}")
    print(f"  安全拦截率: {status['safety']['intercept_rate']}%")
    print(f"  情绪: {status['processes']['reward'].get('mood', 'N/A')}")


def run_service_mode(core: MAIWRCore):
    """服务模式 - 后台持续运行"""
    print(f"\n{Colors.YELLOW}{Colors.BOLD}服务模式 - MAIWR 后台运行中...{Colors.END}")
    print(f"{Colors.DIM}按 Ctrl+C 停止{Colors.END}\n")

    # 定期打印状态
    def status_reporter():
        while True:
            time.sleep(10)
            status = core.get_status()
            db = status["database"]
            print(f"[{time.strftime('%H:%M:%S')}] "
                  f"记忆={db['memory']['total_memories']} | "
                  f"情绪={status['processes']['reward'].get('mood', 'N/A')} | "
                  f"拦截数={status['safety']['intercept_count']}")

    reporter = threading.Thread(target=status_reporter, daemon=True)
    reporter.start()

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print(f"\n{Colors.YELLOW}正在停止...{Colors.END}")


def main():
    """主入口"""
    print_banner()

    # 解析命令行参数
    args = set(sys.argv[1:])

    # 创建核心实例
    core = MAIWRCore()
    core.start()

    try:
        if "--demo" in args or "-d" in args:
            run_demo_mode(core)
        elif "--service" in args or "-s" in args:
            run_service_mode(core)
        elif "--help" in args or "-h" in args:
            print(f"用法: python {Path(__file__).name} [选项]")
            print()
            print("选项:")
            print("  --demo, -d      演示模式 - 自动展示核心功能")
            print("  --service, -s   服务模式 - 后台持续运行")
            print("  --help, -h      显示此帮助")
            print()
            print("默认启动交互模式。")
        else:
            run_interactive_mode(core)
    except KeyboardInterrupt:
        print(f"\n{Colors.YELLOW}正在停止...{Colors.END}")
    finally:
        core.stop()


if __name__ == "__main__":
    main()
