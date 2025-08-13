#!/bin/bash

# CAE-LLM推理服务启动脚本

set -e

echo "=== CAE-LLM推理服务启动脚本 ==="

# 检查Python环境
if ! command -v python3 &> /dev/null; then
    echo "错误: 未找到Python3，请先安装Python 3.8+"
    exit 1
fi

# 检查虚拟环境
if [ ! -d "venv" ]; then
    echo "创建Python虚拟环境..."
    python3 -m venv venv
fi

# 激活虚拟环境
echo "激活虚拟环境..."
source venv/bin/activate

# 安装依赖
echo "安装Python依赖..."
pip install -r requirements.txt

# 检查配置文件
if [ ! -f "config/default.yaml" ]; then
    echo "错误: 未找到配置文件 config/default.yaml"
    exit 1
fi

# 创建模型目录
mkdir -p models

# 设置环境变量
export PYTHONPATH=$(pwd)
export ENVIRONMENT=${ENVIRONMENT:-development}

echo "配置信息:"
echo "- Python路径: $(which python)"
echo "- 工作目录: $(pwd)"
echo "- 环境: $ENVIRONMENT"

# 启动服务
echo ""
echo "正在启动LLM推理服务..."
echo "服务将在 http://localhost:8000 启动"
echo "API文档: http://localhost:8000/docs"
echo ""
echo "按 Ctrl+C 停止服务"
echo ""

python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload