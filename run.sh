#!/bin/bash
# 启动存储芯片专家小芯 Agent 服务

set -e

echo "============================================"
echo "  存储芯片专家小芯 Agent 服务"
echo "============================================"

# 检查 Python 版本
python3 --version

# 检查 Ollama 是否运行
echo ""
echo "检查 Ollama 服务..."
if curl -s http://localhost:11434/api/tags > /dev/null 2>&1; then
    echo "✅ Ollama 服务正常运行"
else
    echo "⚠️  警告: 无法连接到 Ollama 服务 (http://localhost:11434)"
    echo "   请确保 Ollama 已启动并加载了 qwen2.5:7b 模型"
    echo "   运行: ollama serve"
    echo "   拉取模型: ollama pull qwen2.5:7b"
fi

# 安装依赖
echo ""
echo "安装依赖..."
pip install -r requirements.txt -q

# 启动服务
echo ""
echo "启动服务..."
echo "API 文档: http://localhost:8000/docs"
echo "============================================"
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
