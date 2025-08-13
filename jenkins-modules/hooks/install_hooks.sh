#!/bin/bash

# SVN钩子安装脚本
# 用于在SVN服务器上安装post-commit钩子

set -e

echo "=== SVN Post-Commit钩子安装脚本 ==="

# 检查参数
if [ $# -lt 1 ]; then
    echo "用法: $0 <SVN_REPOSITORY_PATH> [JENKINS_URL] [JENKINS_USER] [JENKINS_TOKEN]"
    echo ""
    echo "参数说明:"
    echo "  SVN_REPOSITORY_PATH  SVN仓库路径 (必需)"
    echo "  JENKINS_URL         Jenkins服务器地址 (可选，默认: http://localhost:8080)"
    echo "  JENKINS_USER        Jenkins用户名 (可选，默认: svn-trigger)"
    echo "  JENKINS_TOKEN       Jenkins API Token (可选，需要手动配置)"
    echo ""
    echo "示例:"
    echo "  $0 /var/svn/repos/myproject"
    echo "  $0 /var/svn/repos/myproject http://jenkins:8080 svn-user token123"
    exit 1
fi

SVN_REPO_PATH="$1"
JENKINS_URL="${2:-http://localhost:8080}"
JENKINS_USER="${3:-svn-trigger}"
JENKINS_TOKEN="${4:-your-jenkins-api-token}"

echo "SVN仓库路径: $SVN_REPO_PATH"
echo "Jenkins地址: $JENKINS_URL"
echo "Jenkins用户: $JENKINS_USER"

# 检查SVN仓库是否存在
if [ ! -d "$SVN_REPO_PATH" ]; then
    echo "错误: SVN仓库路径不存在: $SVN_REPO_PATH"
    exit 1
fi

if [ ! -d "$SVN_REPO_PATH/hooks" ]; then
    echo "错误: 不是有效的SVN仓库，缺少hooks目录"
    exit 1
fi

HOOKS_DIR="$SVN_REPO_PATH/hooks"
POST_COMMIT_HOOK="$HOOKS_DIR/post-commit"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" &> /dev/null && pwd)"

echo "钩子目录: $HOOKS_DIR"

# 备份现有钩子（如果存在）
if [ -f "$POST_COMMIT_HOOK" ]; then
    echo "备份现有post-commit钩子..."
    cp "$POST_COMMIT_HOOK" "${POST_COMMIT_HOOK}.backup.$(date +%Y%m%d_%H%M%S)"
fi

# 复制钩子脚本
echo "安装post-commit钩子..."
cp "$SCRIPT_DIR/post-commit.sh" "$POST_COMMIT_HOOK"

# 设置执行权限
chmod +x "$POST_COMMIT_HOOK"

# 更新配置
echo "更新钩子配置..."
sed -i "s|JENKINS_URL=\"http://jenkins-server:8080\"|JENKINS_URL=\"$JENKINS_URL\"|" "$POST_COMMIT_HOOK"
sed -i "s|JENKINS_USER=\"svn-trigger\"|JENKINS_USER=\"$JENKINS_USER\"|" "$POST_COMMIT_HOOK"
sed -i "s|JENKINS_TOKEN=\"your-jenkins-api-token\"|JENKINS_TOKEN=\"$JENKINS_TOKEN\"|" "$POST_COMMIT_HOOK"

# 创建日志目录
LOG_DIR="/var/log/svn-hooks"
echo "创建日志目录: $LOG_DIR"
sudo mkdir -p "$LOG_DIR"
sudo chown $(whoami):$(whoami) "$LOG_DIR"

# 测试钩子
echo ""
echo "测试钩子安装..."
if [ -x "$POST_COMMIT_HOOK" ]; then
    echo "✅ 钩子脚本已安装并具有执行权限"
else
    echo "❌ 钩子脚本安装失败"
    exit 1
fi

echo ""
echo "✅ SVN Post-Commit钩子安装完成!"
echo ""
echo "配置信息:"
echo "  钩子路径: $POST_COMMIT_HOOK"
echo "  日志路径: $LOG_DIR/post-commit.log"
echo "  Jenkins地址: $JENKINS_URL"
echo "  触发任务: code-analysis"
echo ""
echo "注意事项:"
echo "1. 确保Jenkins服务器可访问"
echo "2. 确保Jenkins用户和Token正确配置"
echo "3. 在Jenkins中创建名为 'code-analysis' 的任务"
echo "4. 任务需要接受以下参数: REVISION, REPOSITORY, AUTHOR"
echo ""
echo "测试方法:"
echo "  提交代码后检查日志: tail -f $LOG_DIR/post-commit.log"