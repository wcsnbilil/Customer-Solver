# Customer Solver

[中文](README.zh-CN.md)

A multi-agent customer support backend. I built it to find out what a support bot needs besides a prompt: routing, memory, retrieval, monitoring, and a way to tell if a change made things better or worse.

Every message goes through the same steps:

```
POST /chat
  -> load memory (Redis + ChromaDB)
  -> recognize intent
  -> search the knowledge base (business questions only)
  -> route to one or more agents
  -> merge their replies
  -> write memory back
```

## What it does

- Intent recognition. Three methods vote: an LLM with few-shot examples, embedding similarity, and regex patterns. The result has an intent, an urgency level (low to critical), and entities such as order ID, date, amount, and error code. If confidence is low, the intent falls back to `OTHER`.
- Four agents: General, Technical, Billing, and Escalation. A message with two problems, like a login error plus a double charge, gets a primary agent and supporting agents that run in parallel. The Escalation agent does not try to answer. It writes a handoff for a human.
- Tool whitelists. All agents share one tool registry, but each agent can only call the tools on its own list. Arguments are checked against a JSON Schema before the call.
- Retrieval only when needed. Greetings and requests for a human skip the knowledge base. The search layer rewrites the query, recalls in parallel, removes duplicates, caches results, and has a circuit breaker.
- Three layers of memory. Recent messages stay in Redis. When the list gets long, it is compressed into summaries in ChromaDB. A user profile is stored separately by `user_id`.
- Skills. Business rules are Markdown, JSON, or TXT files in `skills/`. They are added to the prompt based on agent type and keywords. `POST /skills/reload` picks up changes without a restart.
- Monitoring. A background job tracks success rate and latency for each agent and tool. An agent that is doing badly gets a penalty, and the router picks it less often.
- Evaluation. `POST /eval/run` reports intent accuracy and macro-F1. An LLM judge scores replies on relevance, accuracy, completeness, and helpfulness. Results are compared with a saved baseline to catch regressions.

## Run it

You need Docker, Docker Compose, and an Anthropic API key.

```bash
git clone https://github.com/wcsnbilil/Customer-Solver.git
cd Customer-Solver
cp .env.example .env    # put your ANTHROPIC_API_KEY here
docker compose up -d --build
```

Then open http://localhost:8000/docs and try the endpoints. `GET /health` tells you if the service is up.

Any Anthropic-compatible endpoint works. Set `ANTHROPIC_BASE_URL` and `ANTHROPIC_MODEL` in `.env`. Each agent can also use its own model, for example `CUSTOMER_SOLVER_BILLING_MODEL`.

The `REDIS_PASSWORD` in `.env.example` is for local use. Change it before you deploy.

| Service | Port |
| --- | --- |
| API | 8000 |
| ChromaDB | 8001 |
| Redis | 6379 |
| Prometheus | 9090 |
| Nginx | 80 |

## API

| Endpoint | What it does |
| --- | --- |
| `POST /chat` | Main conversation flow |
| `POST /search` | Search the knowledge base |
| `POST /knowledge/add` | Add a document |
| `POST /knowledge/upload` | Upload a file |
| `GET /knowledge/stats` | Knowledge base stats |
| `GET /skills` | List loaded skills |
| `POST /skills/reload` | Reload skills from disk |
| `GET /monitor` | Agent and tool metrics |
| `POST /eval/run` | Run the evaluation |
| `GET /health` | Health check |

## Layout

```
api/main.py                      FastAPI app
agents/agent_orchestrator.py     routing and agent execution
agents/tools.py                  tool definitions
core/intent_recognizer.py        intent recognition
core/skill_loader.py             skill loading
memory/conversation_memory.py    Redis + ChromaDB memory
mcp/tool_manager.py              search tools, cache, circuit breaker
mcp/knowledge_base.py            ChromaDB knowledge base
monitor/performance_monitor.py   metrics and routing penalty
evaluation/evaluator.py          evaluation
skills/                          business rules
wiki/                            longer docs (Chinese)
```

## More docs

The `wiki/` folder has longer write-ups in Chinese:

- [Architecture](wiki/架构图.md)
- [Design notes](wiki/技术亮点.md)
- [Code walkthrough](wiki/重点代码.md)
- [Full usage guide](wiki/完整使用指南.md)

## Stack

Python, FastAPI, Anthropic SDK, Redis, ChromaDB, Prometheus, Nginx, Docker Compose.
