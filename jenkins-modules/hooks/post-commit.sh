#!/bin/bash

# SVN post-commit钩子脚本
# 用于在代码提交后自动触发Jenkins代码分析任务

# 参数说明:
# $1 = repository path
# $2 = revision number

REPOS="$1"
REV="$2"

# 配置部分
JENKINS_URL="http://jenkins-server:8080"
JOB_NAME="code-analysis"
JENKINS_USER="svn-trigger"
JENKINS_TOKEN="your-jenkins-api-token"
LOG_FILE="/var/log/svn-hooks/post-commit.log"

# 日志函数
log_message() {
    echo "$(date '+%Y-%m-%d %H:%M:%S') - $1" >> "$LOG_FILE"
}

# 确保日志目录存在
mkdir -p "$(dirname "$LOG_FILE")"

log_message "SVN post-commit triggered for revision $REV"

# 获取提交信息
AUTHOR=$(svnlook author -r "$REV" "$REPOS")
LOG_MESSAGE=$(svnlook log -r "$REV" "$REPOS")
CHANGED_FILES=$(svnlook changed -r "$REV" "$REPOS")

log_message "Author: $AUTHOR"
log_message "Changed files count: $(echo "$CHANGED_FILES" | wc -l)"

# 检查是否需要跳过分析
# 跳过条件：提交信息包含 [skip-analysis] 标签
if echo "$LOG_MESSAGE" | grep -q "\[skip-analysis\]"; then
    log_message "Skipping analysis due to [skip-analysis] tag"
    exit 0
fi

# 跳过条件：只修改了非代码文件（如文档、配置）
NON_CODE_EXTENSIONS="\.md$|\.txt$|\.doc$|\.pdf$|\.xml$|\.json$|\.yaml$|\.yml$"
if echo "$CHANGED_FILES" | grep -v -E "$NON_CODE_EXTENSIONS" | grep -q .; then
    log_message "Code files detected, proceeding with analysis"
else
    log_message "Only non-code files changed, skipping analysis"
    exit 0
fi

# 构建Jenkins触发URL
JENKINS_TRIGGER_URL="${JENKINS_URL}/job/${JOB_NAME}/buildWithParameters"

# 准备Jenkins参数
JENKINS_PARAMS="REVISION=${REV}&REPOSITORY=${REPOS}&AUTHOR=${AUTHOR}"

log_message "Triggering Jenkins job: $JOB_NAME with revision $REV"

# 触发Jenkins任务
HTTP_STATUS=$(curl -s -o /dev/null -w "%{http_code}" \
    -X POST \
    -u "${JENKINS_USER}:${JENKINS_TOKEN}" \
    "${JENKINS_TRIGGER_URL}?${JENKINS_PARAMS}")

if [ "$HTTP_STATUS" = "201" ] || [ "$HTTP_STATUS" = "200" ]; then
    log_message "Jenkins job triggered successfully (HTTP $HTTP_STATUS)"
else
    log_message "Failed to trigger Jenkins job (HTTP $HTTP_STATUS)"
    
    # 可选：发送失败通知邮件
    if command -v mail &> /dev/null; then
        echo "Failed to trigger Jenkins analysis for revision $REV. HTTP status: $HTTP_STATUS" | \
        mail -s "SVN Hook Failure - Rev $REV" admin@company.com
    fi
    
    exit 1
fi

log_message "Post-commit hook completed successfully"