# 存储芯片专家小芯 Agent 服务

基于 **Ollama + LangChain + FastAPI** 搭建的存储芯片料号解析 Agent 后端服务。

## 功能特性

- 🧠 **智能料号解析**：自动识别镁光、SPECTEK、三星等品牌的存储芯片料号
- 🔧 **工具调用（Tool Use）**：Agent 自动决定何时调用工具
- 🌐 **联网搜索**：支持 DuckDuckGo 联网搜索芯片信息和行业新闻
- 💬 **多轮对话**：支持会话管理，保持上下文
- 🔄 **流式输出**：支持 SSE 流式响应
- 📡 **REST API**：标准 HTTP API 接口

## 目录结构

```
本地模型服务/
├── app/
│   ├── __init__.py
│   ├── main.py           # FastAPI 入口 & API 路由
│   ├── config.py          # 配置管理
│   ├── agent.py           # Agent 核心逻辑
│   ├── prompts.py         # 系统提示词
│   └── tools/
│       ├── __init__.py
│       ├── part_number.py # 料号解析工具
│       └── web_search.py  # 联网搜索工具
├── .env                   # 环境变量配置
├── requirements.txt       # Python 依赖
├── run.sh                 # 启动脚本
└── README.md
```

## 快速开始

### 1. 前置条件

- Python 3.10+
- Ollama 已安装并运行
- 已拉取所需模型

```bash
# 安装 Ollama 后拉取模型
ollama pull qwen2.5:7b
ollama pull embeddinggemma
```

### 2. 安装依赖

```bash
pip install -r requirements.txt
```

### 3. 启动服务

```bash
# 方式一：使用启动脚本
./run.sh

# 方式二：直接启动
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

### 4. 访问服务

- API 文档：http://localhost:8000/docs
- 健康检查：http://localhost:8000/api/health

## API 接口

### POST /api/chat - 对话

```bash
# 普通对话
curl -X POST http://localhost:8000/api/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "你好，请介绍一下你自己"}'

# 解析料号
curl -X POST http://localhost:8000/api/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "请解析料号 FBMB47R8T0KLWAEM6-UT", "session_id": "test001"}'

# 流式响应
curl -X POST http://localhost:8000/api/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "镁光最新NAND产品有哪些？", "stream": true}'

# 联网搜索
curl -X POST http://localhost:8000/api/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "帮我搜索一下三星DDR5最新发布的产品"}'
```

### GET /api/health - 健康检查

```bash
curl http://localhost:8000/api/health
```

### GET /api/sessions/{session_id} - 获取会话历史

```bash
curl http://localhost:8000/api/sessions/test001
```

### DELETE /api/sessions/{session_id} - 清除会话

```bash
curl -X DELETE http://localhost:8000/api/sessions/test001
```

## 工具列表

| 工具名称 | 说明 |
|---------|------|
| `query_part_number` | 解析存储芯片料号，返回品牌、容量、制程等参数 |
| `search_chip_info` | 联网搜索芯片品牌规格、技术参数 |
| `search_chip_news` | 联网搜索芯片行业新闻、新品发布 |
| `web_search` | 通用联网搜索 |

## 配置说明

通过 `.env` 文件或环境变量配置：

| 配置项 | 默认值 | 说明 |
|-------|--------|------|
| `OLLAMA_HOST` | http://localhost:11434 | Ollama 服务地址 |
| `OLLAMA_LLM_MODEL` | qwen2.5:7b | LLM 模型名称 |
| `OLLAMA_TEMPERATURE` | 0.1 | 生成温度 |
| `OLLAMA_NUM_CTX` | 8192 | 上下文窗口大小 |
| `EMBEDDING_SERVICE` | ollama | embedding 服务 (ollama/openai) |
| `OLLAMA_EMBEDDING_MODEL` | embeddinggemma | Ollama embedding 模型 |
| `APP_PORT` | 8000 | 服务端口 |
| `SEARCH_MAX_RESULTS` | 5 | 搜索结果最大数量 |
