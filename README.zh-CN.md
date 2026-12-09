# Customer Solver

[English](README.md)

一个多 Agent 的客服后端。我做它是想弄清楚，客服机器人除了一段 prompt 还需要什么：路由、记忆、检索、监控，还有怎么判断一次改动是变好了还是变差了。

每条消息都走同样的流程：

```
POST /chat
  -> 读记忆（Redis + ChromaDB）
  -> 识别意图
  -> 查知识库（只有业务问题才查）
  -> 路由到一个或多个 Agent
  -> 合并回复
  -> 写回记忆
```

## 功能

- 意图识别。三种方法一起投票：LLM few-shot、Embedding 相似度、正则规则。输出有意图、紧急度（从 low 到 critical 四级）和实体，比如订单号、日期、金额、错误码。置信度太低就归到 `OTHER`。
- 四个 Agent：General、Technical、Billing、Escalation。一条消息里有两个问题时，比如登录报错加重复扣款，会分一个主 Agent 和几个辅助 Agent，并行跑。Escalation 不回答问题，只写一份给人工的交接。
- 工具白名单。所有 Agent 共用一套工具，但每个 Agent 只能调自己名单里的。调用前用 JSON Schema 检查参数。
- 按需检索。打招呼和转人工不查知识库。检索层会改写查询、并行召回、去重、缓存，还有熔断。
- 三层记忆。最近的消息放 Redis。消息多了就压缩成摘要，存进 ChromaDB。用户画像按 `user_id` 单独存。
- Skills。业务规则写成 Markdown、JSON 或 TXT，放在 `skills/` 里，按 Agent 类型和关键词加进 prompt。改完调 `POST /skills/reload` 就生效，不用重启。
- 监控。后台任务定时统计每个 Agent 和工具的成功率、延迟。表现差的 Agent 会被扣分，路由选它的次数变少。
- 评测。`POST /eval/run` 会算意图识别的 Accuracy 和 Macro-F1，再让 LLM 从相关性、准确性、完整性、有用性四个方面给回复打分。结果会和存好的基线比，看有没有退步。

## 运行

需要 Docker、Docker Compose 和一个 Anthropic API key。

```bash
git clone https://github.com/wcsnbilil/Customer-Solver.git
cd Customer-Solver
cp .env.example .env    # 填上 ANTHROPIC_API_KEY
docker compose up -d --build
```

然后打开 http://localhost:8000/docs 试接口。`GET /health` 可以看服务起没起来。

兼容 Anthropic 协议的服务都能用，在 `.env` 里设 `ANTHROPIC_BASE_URL` 和 `ANTHROPIC_MODEL`。每个 Agent 也可以单独配模型，比如 `CUSTOMER_SOLVER_BILLING_MODEL`。

`.env.example` 里的 `REDIS_PASSWORD` 只适合本地用，部署前要换掉。

| 服务 | 端口 |
| --- | --- |
| API | 8000 |
| ChromaDB | 8001 |
| Redis | 6379 |
| Prometheus | 9090 |
| Nginx | 80 |

## 接口

| 接口 | 作用 |
| --- | --- |
| `POST /chat` | 对话主流程 |
| `POST /search` | 搜知识库 |
| `POST /knowledge/add` | 加一篇文档 |
| `POST /knowledge/upload` | 上传文件 |
| `GET /knowledge/stats` | 知识库统计 |
| `GET /skills` | 看已加载的 Skills |
| `POST /skills/reload` | 重新加载 Skills |
| `GET /monitor` | Agent 和工具的指标 |
| `POST /eval/run` | 跑评测 |
| `GET /health` | 健康检查 |

## 目录

```
api/main.py                      FastAPI 入口
agents/agent_orchestrator.py     路由和 Agent 执行
agents/tools.py                  工具定义
core/intent_recognizer.py        意图识别
core/skill_loader.py             Skills 加载
memory/conversation_memory.py    Redis + ChromaDB 记忆
mcp/tool_manager.py              检索工具、缓存、熔断
mcp/knowledge_base.py            ChromaDB 知识库
monitor/performance_monitor.py   指标和路由扣分
evaluation/evaluator.py          评测
skills/                          业务规则
wiki/                            详细文档
```

## 更多文档

- [架构图](wiki/架构图.md)
- [技术亮点](wiki/技术亮点.md)
- [重点代码](wiki/重点代码.md)
- [完整使用指南](wiki/完整使用指南.md)

## 技术栈

Python、FastAPI、Anthropic SDK、Redis、ChromaDB、Prometheus、Nginx、Docker Compose。
