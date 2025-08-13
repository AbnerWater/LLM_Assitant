#!/bin/bash

# SVN智能提交助手安装脚本

set -e

echo "=== SVN智能提交助手安装脚本 ==="

# 检查Python环境
if ! command -v python3 &> /dev/null; then
    echo "错误: 未找到Python3，请先安装Python 3.8+"
    exit 1
fi

# 获取安装目录
INSTALL_DIR=${1:-"/usr/local/bin"}
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" &> /dev/null && pwd)"

echo "安装目录: $INSTALL_DIR"
echo "脚本目录: $SCRIPT_DIR"

# 创建启动脚本
LAUNCHER_SCRIPT="$INSTALL_DIR/svn-commit-helper"

echo "创建启动脚本: $LAUNCHER_SCRIPT"

cat > "$LAUNCHER_SCRIPT" << EOF
#!/bin/bash
# SVN智能提交助手启动器

SCRIPT_DIR="$SCRIPT_DIR"
cd "\$SCRIPT_DIR"

# 检查虚拟环境
if [ ! -d "venv" ]; then
    echo "创建Python虚拟环境..."
    python3 -m venv venv
fi

# 激活虚拟环境
source venv/bin/activate

# 安装依赖
if [ ! -f "venv/.deps_installed" ]; then
    echo "安装依赖包..."
    pip install requests PyYAML
    touch venv/.deps_installed
fi

# 运行脚本
python3 "\$SCRIPT_DIR/commit_helper.py" "\$@"
EOF

# 设置执行权限
chmod +x "$LAUNCHER_SCRIPT"

echo "✅ 安装完成!"
echo ""
echo "使用方法:"
echo "  svn-commit-helper              # 在SVN工作目录中运行"
echo "  svn-commit-helper --help       # 查看帮助"
echo "  svn-commit-helper --show-diff  # 显示详细变更"
echo ""
echo "配置文件: $SCRIPT_DIR/config.yaml"
echo ""
echo "注意: 请确保LLM推理服务已启动 (默认地址: http://localhost:8000)"