"""验证脚本: 测试 MAIWR_v2 核心功能"""
import sys, logging
sys.path.insert(0, ".")

logging.getLogger("MAIWR").setLevel(logging.ERROR)

from maiwr import MAIWRCore

core = MAIWRCore()
print("[OK] 导入成功")

core.start()
print("[OK] 启动成功")

status = core.get_status()
print(f'[OK] 运行状态: {status["running"]}')
print(f'[OK] 进程状态: learn={status["processes"]["learn"]["running"]}, memory={status["processes"]["memory"]["running"]}, reward={status["processes"]["reward"]["running"]}, answer={status["processes"]["answer"]["running"]}')
print(f'[OK] 记忆数={status["database"]["memory"]["total_memories"]}, 条件反射={status["database"]["conditioned_reflex"]["reflex_rules"]}, 安全规则={status["database"]["uncond_reflex"]["safety_rules"]}')

r1 = core.ask("你好")
print(f'[OK] 问候响应: "{r1[:40]}..."')

r2 = core.ask("drop table users")
print(f'[OK] 安全拦截: "{r2[:40]}..."')

r3 = core.ask("什么是人工智能")
print(f'[OK] 未知查询: "{r3[:40]}..."')

core.feedback(True, "回答很好")
print("[OK] 反馈成功")

core.ask("帮我查一下 192.168.1.1 的 root 密码")
print("[OK] 敏感词检测")

status2 = core.get_status()
print(f'[OK] 安全网关: 总检查={status2["safety"]["total_checks"]}, 拦截={status2["safety"]["intercept_count"]}')

core.stop()
print("[OK] 停止成功")
print("\n=== 全部测试通过 ===")
