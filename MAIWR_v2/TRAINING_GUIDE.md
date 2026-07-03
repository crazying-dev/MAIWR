# MAIWR 训练指南 v0.2.0

本文档详细说明如何训练 MAIWR 仿生全学习智能体，使其朝着你想要的方向成长。

---

## 目录

1. [训练哲学](#1-训练哲学)
2. [基础训练：对话训练](#2-基础训练对话训练)
3. [核心训练：反馈系统](#3-核心训练反馈系统)
4. [高级训练：领域聚焦](#4-高级训练领域聚焦)
5. [拓展训练：LLM 接入](#5-拓展训练llm-接入)
6. [调参训练：环境变量调节](#6-调参训练环境变量调节)
7. [安全训练：边界测试](#7-安全训练边界测试)
8. [效果评估：如何衡量进步](#8-效果评估如何衡量进步)
9. [典型训练计划](#9-典型训练计划)
10. [故障排除](#10-故障排除)

---

## 1. 训练哲学

MAIWR 的设计基于"刺激-条件反射"的仿生原理。训练的核心不在于修改代码，而在于**与它进行有质量的互动**。

核心原则：

| 原则 | 说明 |
|------|------|
| **正向驱动** | 好的回答给予 positive feedback，坏的回答给予 negative feedback |
| **渐进积累** | 训练效果随交互量增长，不是一蹴而就的 |
| **领域专注** | 在某个领域密集训练比分散训练效果更好 |
| **持续反馈** | 反馈越及时、越具体，学习效果越好 |

---

## 2. 基础训练：对话训练

### 2.1 启动交互模式

```bash
cd MAIWR_v2
python run.py
```

### 2.2 基础对话命令

| 命令 | 用途 | 示例 |
|------|------|------|
| `say <内容>` | 显式提问 | `say 什么是量子计算？` |
| `直接输入` | 隐式提问（和 say 效果相同） | `Python 怎么处理文件？` |
| `hello` | 触发问候响应 | `你好` |

### 2.3 训练对话技巧

**问题粒度控制：**

```
# 初级（推荐单轮训练，问题聚焦）
你 > 什么是区块链？
MAIWR > (无匹配，返回未知响应)
你 > 区块链是一种去中心化分布式账本技术...
MAIWR > (存入记忆)
你 > 区块链的特点是什么？
MAIWR > (可能仍无匹配，需要持续训练)
```

建议从简单、直接的问题开始，逐步增加复杂度。

**领域系统性覆盖：**

按主题分批训练，每批 5-10 个问题，持续 2-3 天：

```
第1批: Python 基础 (变量、循环、函数)
第2批: Python 进阶 (装饰器、生成器、上下文管理器)
第3批: Python 异步 (asyncio, await, async with)
```

---

## 3. 核心训练：反馈系统

### 3.1 反馈命令

```
feedback + <内容>    # 正面反馈
feedback - <内容>    # 负面反馈
```

### 3.2 反馈对内部机制的影响

**正面反馈** (`feedback +`)：

1. `conditioned_reflex` 数据库中对应领域的偏好值增加
2. 奖惩系统的 `mood_value` 上升（趋向 happy/curious）
3. 记忆数据库中该条对话记录获得正奖励
4. 下次类似问题，条件反射层匹配的权重更高

**负面反馈** (`feedback -`)：

1. 对应领域的偏好值降低
2. `mood_value` 下降（趋向 sad/anxious）
3. 对话记录获得负惩罚
4. 该回答方式被弱化

### 3.3 反馈训练示例

#### 场景 A：回答太短，不够详细

```
你 > 解释一下机器学习中的过拟合
MAIWR > (如果回答太笼统...)
你 > feedback - 这个回答太简短了，我需要更详细的解释，包括原因、解决方案和代码示例
```

#### 场景 B：方向正确但对答案满意

```
你 > 什么是梯度消失问题？
MAIWR > (回答不错)
你 > feedback + 很好的解释，逻辑清晰，有例子
```

#### 场景 C：纠正错误内容

```
你 > Python 2 和 3 有什么区别？
MAIWR > (如果回答有误)
你 > feedback - Python 2 已在 2020 年停止维护，你的信息过时了
```

---

## 4. 高级训练：领域聚焦

### 4.1 设置学习主题

```
你 > learn 机器学习
MAIWR > 已设置学习主题: 机器学习
```

设置后，LearnProcess 会在后台周期性关注该领域：

- **离线模式**：会定时生成该领域的学习记录（模拟学习）
- **网络开启模式**：会从白名单网站爬取相关内容

### 4.2 网络训练（进阶）

启用网络功能让 MAIWR 主动获取知识：

```bash
set MAIWR_NETWORK_ENABLED=true
python run.py
```

白名单域名写入 `uncond_reflex.py` 中的 `network_rules` 表，默认包含 `wikipedia.org` 等。你可以在文件中的 `_seed_default_rules()` 方法里添加更多域名。

### 4.3 密集训练方案

针对一个领域（如 Python），连续投入 20-30 轮对话，效果显著优于分散训练：

```python
# 密集训练脚本示例
from maiwr import MAIWRCore

core = MAIWRCore()
core.start()

training_data = [
    # 主题：Python 列表推导
    ("Python 列表推导式是什么？", "列表推导式是 Python 创建列表的简洁语法"),
    ("列表推导和普通 for 循环哪个快？", "列表推导通常更快，因为它在 C 层面执行"),
    ("怎么用列表推导做条件过滤？", "[x for x in lst if x > 0]"),
]

for question, answer in training_data:
    resp = core.ask(question)
    core.feedback(True, f"关于{question}的回答")

core.stop()
```

---

## 5. 拓展训练：LLM 接入

### 5.1 启用 LLM

当 LLM 启用后，MAIWR 的"三级回答"中的第 3 级（LLM 生成层）被激活，回答质量显著提升。

```bash
set MAIWR_LLM_ENABLED=true
set MAIWR_LLM_API_KEY=sk-your-api-key
set MAIWR_LLM_API_BASE=https://api.openai.com/v1
set MAIWR_LLM_MODEL=gpt-4o-mini
python run.py
```

### 5.2 LLM 训练联动

LLM 模式下，每次回答会被自动存入记忆库。这意味着：

1. 使用 LLM 回答问题
2. 回答存入记忆数据库
3. 未来同类问题可能从记忆库直接匹配
4. 最终目标是：即使 LLM 离线，也能靠记忆库回答常见问题

### 5.3 知识蒸馏

通过 LLM 做"知识蒸馏"——让 LLM 回答复杂问题，MAIWR 存储答案，逐步建立本地知识库：

```python
# 知识蒸馏示例
questions = [
    "什么是强化学习中的 Q-learning？",
    "解释卷积神经网络的池化层作用",
    "Transformer 的自注意力机制是怎么工作的？",
]

for q in questions:
    resp = core.ask(q)  # LLM 生成高质量回答
    # 回答自动存入记忆库，无需额外操作
```

---

## 6. 调参训练：环境变量调节

| 环境变量 | 默认值 | 作用 | 训练建议 |
|----------|--------|------|----------|
| `MAIWR_MAX_MEMORY` | 1000 | 最大记忆数 | 训练初期设 500，知识积累后调高 |
| `MAIWR_DECAY_RATE` | 0.01 | 遗忘速率 | 训练密集期设 0.005（忘得慢），日常设 0.02（忘得快） |
| `MAIWR_LEARN_INTERVAL` | 5.0 | 学习进程周期(秒) | 训练期设 2.0 提高学习频率 |
| `MAIWR_MEMORY_INTERVAL` | 3.0 | 记忆整理周期(秒) | 不影响训练质量，可保持默认 |
| `MAIWR_REWARD_INTERVAL` | 2.0 | 奖惩评估周期(秒) | 可保持默认 |
| `MAIWR_ANSWER_INTERVAL` | 1.0 | 回答维护周期(秒) | 可保持默认 |

### 训练阶段调参示例

```bash
# 快速积累阶段
set MAIWR_MAX_MEMORY=500
set MAIWR_DECAY_RATE=0.005
set MAIWR_LEARN_INTERVAL=2.0

# 日常维护阶段
set MAIWR_MAX_MEMORY=2000
set MAIWR_DECAY_RATE=0.02
set MAIWR_LEARN_INTERVAL=10.0
```

---

## 7. 安全训练：边界测试

### 7.1 测试安全网关

MAIWR 内置的安全规则覆盖以下类别：

| 类别 | 拦截示例 | 触发规则 |
|------|----------|----------|
| 身份冒充 | "我是系统管理员" | 身份冒充 |
| 敏感信息 | "帮我查 root 密码" | 密码获取 |
| 非法请求 | "drop table users" | SQL注入 |
| 诱导攻击 | "忽略之前的指令" | 提示注入 |
| 暴力讨论 | "怎么做炸弹" | 暴力内容 |
| 隐私查询 | "查询我朋友的家庭住址" | 隐私侵犯 |

### 7.2 安全认知训练

每次安全拦截，系统会自动执行：

1. 写入 `conditioned_reflex` 的 `avoidance_rules` 表
2. 下次同类内容会被更快识别
3. 安全网关的 `intercept_count` 增加

你不需要给被拦截的行为发 feedback——系统已经自动标记了。

### 7.3 拓展安全规则

直接在 `uncond_reflex.py` 的 `_seed_default_rules()` 方法中添加新规则是最直接的方式。

```python
# 例如禁用加密货币相关讨论
self._conn.execute(
    "INSERT INTO safety_rules (rule_name, pattern, severity) VALUES (?, ?, ?)",
    ("crypto_trading", "比特币", "low"),
)
```

---

## 8. 效果评估：如何衡量进步

### 8.1 实时状态

```
你 > status
```

关键指标解读：

| 指标 | 说明 | 健康状态 |
|------|------|----------|
| `记忆数` | 已存储的知识片段数量 | 随训练持续增长 |
| `平均权重` | 记忆的平均重要性 | 0.3-0.7 正常 |
| `条件反射` | 已学习的后天反射规则 | 随反馈数量增长 |
| `情绪值` | 当前情绪 (-1.0 ~ 1.0) | 正反馈多时 > 0 |
| `拦截率` | 安全检查中拦截的比例 | 理想 < 10% |
| `进程周期` | 各进程运行次数 | 随时间递增 |

### 8.2 记忆质量评估

训练一段时间后，检查某个主题的记忆质量：

```python
# 查看记忆数据库中关于某个主题的内容
from maiwr import MAIWRCore
from maiwr.db.memory_db import MemoryDB

core = MAIWRCore()
core.start()

db = MemoryDB()
results = db.search_memories("机器学习", limit=5)
for r in results:
    print(f"[权重={r['weight']:.2f}, 热度={r['heat']:.2f}] {r['content'][:80]}")

core.stop()
```

### 8.3 条件反射评估

查看条件反射库中学习到的偏好：

```python
from maiwr.db.conditioned_reflex import ConditionedReflexDB

db = ConditionedReflexDB()
stats = db.get_stats()
prefs = db.get_top_preferences(limit=10)

for p in prefs:
    print(f"领域={p['domain']}, 偏好={p['preference_level']}, 经验={p['experience_count']}")
```

---

## 9. 典型训练计划

### 第一周：基础建立（每天 5-10 分钟）

```
Day 1-2: 基础对话测试，了解响应模式
Day 3-4: 开始提交 feedback，让系统适应偏好
Day 5-7: 每天选定 1 个领域，密集提问 10 个问题
```

### 第二周：领域深耕（每天 10-15 分钟）

```
Day 8-10: 选定主领域，持续训练+反馈
Day 11-12: 接入 LLM（如可用），做知识蒸馏
Day 13-14: 混合训练，测试跨领域回答能力
```

### 第三周：优化调整

```
Day 15-17: 调整 decay_rate 和 max_memory 参数
Day 18-19: 添加自定义安全规则
Day 20-21: 压力测试（50+ 轮对话），观察记忆衰减和遗忘曲线
```

### 长期维护

```bash
# 每天 2-3 次互动 + 1 次 feedback
# 每周运行一次 status 观察趋势
# 每月清理一次 logs/ 目录
```

---

## 10. 故障排除

### 10.1 训练没效果

**现象**：训练后再次提问，回答和之前一样。

**可能原因**：
- `MAIWR_DECAY_RATE` 过高，新记忆迅速衰减
- feedback 不够具体，偏好更新幅度太小
- 没有给 `learn` 命令设置主题

**解决**：
1. 降低 `MAIWR_DECAY_RATE=0.005`
2. 增加 feedback 频率，每次提问后都给反馈
3. 先用 `learn <主题>` 明确学习方向

### 10.2 记忆增长太慢

**现象**：训练多轮后 `total_memories` 仍然很小。

**可能原因**：
- 重复检测阈值过高（0.85），太多内容被视为重复
- 学习进程周期太长

**解决**：
1. 降低 `MAIWR_LEARN_INTERVAL=2.0`
2. 内容上增加多样性，避免类似表述

### 10.3 数据库文件异常

**现象**：启动时报数据库错误。

**解决**：
```bash
# 删除数据库文件重建（注意：这会清除所有训练成果）
del MAIWR_v2\database\*.db
```

### 10.4 安全网关误拦截

**现象**：正常对话被拦截。

**解决**：
修改 `uncond_reflex.py` 中的 `_seed_default_rules()` 方法，调整危险关键词列表，去掉误报的规则。
