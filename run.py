#!/usr/bin/env python3
"""
MAIWR 启动入口
第一版原型 - 仿生全自主学习智能体
"""
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from MAIWR.core import MAIWRCore


def interactive_mode():
	print("\n进入交互模式，输入 'quit' 或 'exit' 退出，输入 'status' 查看状态")
	print("-" * 60)
	with MAIWRCore() as maiwr:
		import time
		time.sleep(2)
		print("\nMAIWR 已准备就绪！你可以开始对话了。\n")
		while True:
			try:
				user_input = input("你: ").strip()
				if not user_input:
					continue
				if user_input.lower() in ("quit", "exit", "退出"):
					print("MAIWR: 再见！期待下次交流。")
					break
				if user_input.lower() == "status":
					maiwr.print_status()
					continue
				response = maiwr.chat(user_input)
				print(f"MAIWR: {response}\n")
			except KeyboardInterrupt:
				print("\n\nMAIWR: 检测到中断，正在安全退出...")
				break
			except Exception as e:
				print(f"发生错误: {e}")


def demo_mode():
	print("\n运行演示模式...")
	from MAIWR.core import main as core_main
	core_main()


def main():
	print("\nMAIWR v0.1 - Make a Artificial Intelligence With Reflex")
	print("仿生全自主学习智能体 - 第一版原型")
	print()
	
	if len(sys.argv) > 1:
		mode = sys.argv[1]
	else:
		print("请选择运行模式:")
		print("  1. 交互模式 (interactive) - 与 MAIWR 对话")
		print("  2. 演示模式 (demo) - 自动运行演示")
		print()
		choice = input("请输入模式编号 (1/2) [默认1]: ").strip()
		mode = "interactive" if choice in ("", "1") else "demo"
	
	if mode in ("interactive", "1", "交互"):
		interactive_mode()
	elif mode in ("demo", "2", "演示"):
		demo_mode()
	else:
		print(f"未知模式: {mode}")
		sys.exit(1)


if __name__ == "__main__":
	main()
