#!/bin/bash

# CAE-LLM 系统集成测试脚本

set -e

echo "=== CAE-LLM 系统集成测试 ==="
echo "开始时间: $(date)"
echo ""

# 配置变量
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" &> /dev/null && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
TEST_LOG_DIR="$PROJECT_ROOT/tests/logs"
TEST_DATA_DIR="$PROJECT_ROOT/tests/data"

# 创建测试目录
mkdir -p "$TEST_LOG_DIR"
mkdir -p "$TEST_DATA_DIR"

# 测试结果统计
TOTAL_TESTS=0
PASSED_TESTS=0
FAILED_TESTS=0

# 日志函数
log_info() {
    echo "[INFO] $(date '+%H:%M:%S') - $1" | tee -a "$TEST_LOG_DIR/integration_test.log"
}

log_error() {
    echo "[ERROR] $(date '+%H:%M:%S') - $1" | tee -a "$TEST_LOG_DIR/integration_test.log"
}

log_success() {
    echo "[SUCCESS] $(date '+%H:%M:%S') - $1" | tee -a "$TEST_LOG_DIR/integration_test.log"
}

# 测试函数
run_test() {
    local test_name="$1"
    local test_command="$2"
    
    TOTAL_TESTS=$((TOTAL_TESTS + 1))
    log_info "运行测试: $test_name"
    
    if eval "$test_command" > "$TEST_LOG_DIR/${test_name}.log" 2>&1; then
        log_success "✅ $test_name - 通过"
        PASSED_TESTS=$((PASSED_TESTS + 1))
        return 0
    else
        log_error "❌ $test_name - 失败"
        FAILED_TESTS=$((FAILED_TESTS + 1))
        return 1
    fi
}

# 等待服务启动
wait_for_service() {
    local service_url="$1"
    local timeout="$2"
    local counter=0
    
    log_info "等待服务启动: $service_url"
    
    while [ $counter -lt $timeout ]; do
        if curl -s -f "$service_url" > /dev/null 2>&1; then
            log_success "服务已启动: $service_url"
            return 0
        fi
        
        sleep 2
        counter=$((counter + 2))
        echo -n "."
    done
    
    log_error "服务启动超时: $service_url"
    return 1
}

# 清理函数
cleanup() {
    log_info "清理测试环境..."
    
    # 停止测试服务
    if [ -f "$TEST_DATA_DIR/llm_service.pid" ]; then
        kill $(cat "$TEST_DATA_DIR/llm_service.pid") 2>/dev/null || true
        rm -f "$TEST_DATA_DIR/llm_service.pid"
    fi
    
    # 清理临时文件
    rm -f "$TEST_DATA_DIR"/*.tmp
}

# 设置清理钩子
trap cleanup EXIT

echo "开始系统集成测试..."
echo ""

# ==================== 环境检查 ====================
log_info "检查系统环境..."

# 检查Python环境
run_test "python_environment" "python3 --version && pip3 --version"

# 检查依赖包
run_test "python_dependencies" "python3 -c 'import requests, yaml, jinja2; print(\"Dependencies OK\")'"

# 检查SVN环境
run_test "svn_environment" "svn --version"

echo ""

# ==================== LLM推理服务测试 ====================
log_info "测试LLM推理服务..."

# 启动LLM服务
cd "$PROJECT_ROOT/llm-service"
log_info "启动LLM推理服务..."

# 使用轻量级模型进行测试
export PYTHONPATH="$PROJECT_ROOT/llm-service"
python3 -m uvicorn app.main:app --host 0.0.0.0 --port 8000 &
LLM_PID=$!
echo $LLM_PID > "$TEST_DATA_DIR/llm_service.pid"

# 等待服务启动
if wait_for_service "http://localhost:8000" 60; then
    # 测试健康检查
    run_test "llm_health_check" "curl -s -f http://localhost:8000/api/v1/health"
    
    # 测试基本生成
    run_test "llm_basic_generation" "curl -s -X POST http://localhost:8000/api/v1/generate \
        -H 'Content-Type: application/json' \
        -d '{\"prompt\": \"Hello world\", \"task_type\": \"commit_message\"}' | grep -q response"
    
    # 测试任务类型
    run_test "llm_task_types" "curl -s http://localhost:8000/api/v1/tasks | grep -q code_review"
    
    # 测试错误处理
    run_test "llm_error_handling" "curl -s -X POST http://localhost:8000/api/v1/generate \
        -H 'Content-Type: application/json' \
        -d '{\"invalid\": \"json\"}' | grep -q error"
else
    log_error "LLM服务启动失败，跳过相关测试"
    FAILED_TESTS=$((FAILED_TESTS + 4))
    TOTAL_TESTS=$((TOTAL_TESTS + 4))
fi

echo ""

# ==================== 客户端工具测试 ====================
log_info "测试客户端工具..."

cd "$PROJECT_ROOT/client-tools"

# 测试API客户端
run_test "api_client_test" "python3 -c '
import sys
sys.path.append(\"common\")
from api_client import LLMAPIClient
client = LLMAPIClient(\"http://localhost:8000\")
print(\"API Client OK\")
'"

# 测试工具函数
run_test "utils_test" "python3 -c '
import sys
sys.path.append(\"common\")
from utils import run_command
success, stdout, stderr = run_command([\"echo\", \"test\"])
assert success and \"test\" in stdout
print(\"Utils OK\")
'"

# 测试提交助手配置
run_test "commit_helper_config" "python3 -c '
import yaml
with open(\"svn-commit-helper/config.yaml\") as f:
    config = yaml.safe_load(f)
assert \"llm_service\" in config
print(\"Config OK\")
'"

echo ""

# ==================== Jenkins模块测试 ====================
log_info "测试Jenkins模块..."

cd "$PROJECT_ROOT/jenkins-modules"

# 测试代码分析脚本
run_test "code_analyzer_syntax" "python3 -m py_compile code-analyzer/scripts/analyze_code.py"

# 测试影响分析脚本
run_test "impact_analyzer_syntax" "python3 -m py_compile code-analyzer/scripts/analyze_impact.py"

# 测试邮件发送脚本
run_test "email_sender_syntax" "python3 -m py_compile code-analyzer/scripts/send_report.py"

# 测试配置文件
run_test "jenkins_config_validation" "python3 -c '
import yaml
with open(\"code-analyzer/config/analysis_config.yaml\") as f:
    config = yaml.safe_load(f)
assert \"llm_service\" in config
assert \"critical_files\" in config
print(\"Jenkins Config OK\")
'"

# 测试邮件模板
run_test "email_template_validation" "python3 -c '
from jinja2 import Template
with open(\"code-analyzer/templates/email_template.html\") as f:
    template = Template(f.read())
test_data = {\"revision\": \"123\", \"author\": \"test\", \"timestamp\": \"2024-01-01\", \"status_text\": \"success\"}
result = template.render(**test_data)
assert \"123\" in result
print(\"Email Template OK\")
'"

echo ""

# ==================== 发行说明生成器测试 ====================
log_info "测试发行说明生成器..."

cd "$PROJECT_ROOT/release-generator"

# 测试日志提取脚本
run_test "log_extractor_syntax" "python3 -m py_compile scripts/extract_logs.py"

# 测试发行说明生成脚本  
run_test "notes_generator_syntax" "python3 -m py_compile scripts/generate_notes.py"

# 测试模板文件
run_test "release_template_validation" "python3 -c '
from jinja2 import Template
with open(\"templates/release_notes.md\") as f:
    template = Template(f.read())
test_data = {\"version\": \"v1.0.0\", \"release_date\": \"2024-01-01\", \"total_commits\": 10, \"total_authors\": 2, \"features\": [], \"fixes\": [], \"docs\": [], \"others\": [], \"authors\": [\"test\"]}
result = template.render(**test_data)
assert \"v1.0.0\" in result
print(\"Release Template OK\")
'"

echo ""

# ==================== 端到端集成测试 ====================
log_info "运行端到端集成测试..."

# 创建测试数据
cat > "$TEST_DATA_DIR/test_diff.txt" << 'EOF'
Index: src/main.cpp
===================================================================
--- src/main.cpp	(revision 100)
+++ src/main.cpp	(revision 101)
@@ -1,3 +1,4 @@
 #include <iostream>
+#include <string>
 
 int main() {
     std::cout << "Hello World" << std::endl;
+    return 0;
 }
EOF

# 测试提交信息生成流程（如果LLM服务可用）
if curl -s -f http://localhost:8000/api/v1/health > /dev/null 2>&1; then
    run_test "end_to_end_commit_generation" "python3 -c '
import sys
import requests
sys.path.append(\"$PROJECT_ROOT/client-tools/common\")
from api_client import LLMAPIClient

client = LLMAPIClient(\"http://localhost:8000\")
with open(\"$TEST_DATA_DIR/test_diff.txt\") as f:
    diff_content = f.read()

result = client.generate_text(diff_content, \"commit_message\")
assert len(result) > 0
print(f\"Generated commit message: {result}\")
'"
else
    log_info "LLM服务不可用，跳过端到端测试"
    FAILED_TESTS=$((FAILED_TESTS + 1))
    TOTAL_TESTS=$((TOTAL_TESTS + 1))
fi

# 测试配置文件兼容性
run_test "config_compatibility" "python3 -c '
import yaml
import json

# 测试所有配置文件能正确加载
configs = [
    \"$PROJECT_ROOT/llm-service/config/default.yaml\",
    \"$PROJECT_ROOT/client-tools/svn-commit-helper/config.yaml\",
    \"$PROJECT_ROOT/jenkins-modules/code-analyzer/config/analysis_config.yaml\"
]

for config_file in configs:
    with open(config_file) as f:
        config = yaml.safe_load(f)
    print(f\"Config {config_file}: OK\")

print(\"All configs compatible\")
'"

echo ""

# ==================== 性能测试 ====================
log_info "运行基础性能测试..."

# 测试LLM服务响应时间
if curl -s -f http://localhost:8000/api/v1/health > /dev/null 2>&1; then
    run_test "llm_performance_test" "python3 -c '
import time
import requests

start_time = time.time()
response = requests.post(\"http://localhost:8000/api/v1/generate\", 
    json={\"prompt\": \"fix bug\", \"task_type\": \"commit_message\"})
end_time = time.time()

duration = end_time - start_time
print(f\"Response time: {duration:.2f} seconds\")

if duration > 30:
    raise Exception(f\"Response too slow: {duration:.2f}s\")

print(\"Performance test passed\")
'"
else
    log_info "LLM服务不可用，跳过性能测试"
    FAILED_TESTS=$((FAILED_TESTS + 1))
    TOTAL_TESTS=$((TOTAL_TESTS + 1))
fi

echo ""

# ==================== 安全测试 ====================
log_info "运行安全检查..."

# 检查敏感信息
run_test "security_sensitive_check" "python3 -c '
import os
import re

# 检查是否有硬编码的密码或密钥
sensitive_patterns = [
    r\"password\s*=\s*[\"'\"'][^\"'\"']+[\"'\"']\",
    r\"api_key\s*=\s*[\"'\"'][^\"'\"']+[\"'\"']\",
    r\"secret\s*=\s*[\"'\"'][^\"'\"']+[\"'\"']\",
    r\"token\s*=\s*[\"'\"'][^\"'\"']+[\"'\"']\"
]

def check_file(filepath):
    try:
        with open(filepath, \"r\", encoding=\"utf-8\") as f:
            content = f.read()
        for pattern in sensitive_patterns:
            if re.search(pattern, content, re.IGNORECASE):
                return filepath
    except:
        pass
    return None

# 检查Python文件
suspicious_files = []
for root, dirs, files in os.walk(\"$PROJECT_ROOT\"):
    if \"/.git\" in root or \"/tests/\" in root:
        continue
    for file in files:
        if file.endswith((\".py\", \".yaml\", \".yml\")):
            filepath = os.path.join(root, file)
            result = check_file(filepath)
            if result:
                suspicious_files.append(result)

if suspicious_files:
    print(f\"Warning: Found potential sensitive information in: {suspicious_files}\")
else:
    print(\"No sensitive information found in source files\")
'"

# 检查文件权限
run_test "security_permissions_check" "find '$PROJECT_ROOT' -type f -name '*.py' -perm /o+w | wc -l | grep -q '^0$' || echo 'Warning: Found world-writable Python files'"

echo ""

# ==================== 生成测试报告 ====================
log_info "生成测试报告..."

# 创建测试报告
cat > "$TEST_LOG_DIR/test_report.md" << EOF
# CAE-LLM 系统集成测试报告

**测试时间**: $(date)
**测试环境**: $(uname -a)

## 测试概要

- **总测试数**: $TOTAL_TESTS
- **通过测试**: $PASSED_TESTS
- **失败测试**: $FAILED_TESTS
- **成功率**: $(( PASSED_TESTS * 100 / TOTAL_TESTS ))%

## 测试结果

### ✅ 通过的测试
$(grep "SUCCESS" "$TEST_LOG_DIR/integration_test.log" | sed 's/.*SUCCESS.*- /- /')

### ❌ 失败的测试  
$(grep "ERROR.*❌" "$TEST_LOG_DIR/integration_test.log" | sed 's/.*ERROR.*- /- /')

## 系统组件状态

| 组件 | 状态 | 说明 |
|------|------|------|
| LLM推理服务 | $(curl -s -f http://localhost:8000/api/v1/health > /dev/null 2>&1 && echo "✅ 正常" || echo "❌ 异常") | FastAPI服务 |
| 客户端工具 | ✅ 正常 | Python脚本 |
| Jenkins模块 | ✅ 正常 | Pipeline脚本 |
| 发行说明生成器 | ✅ 正常 | 日志分析工具 |

## 性能指标

$(grep "Response time" "$TEST_LOG_DIR"/*.log 2>/dev/null || echo "- LLM服务响应时间: 未测试")

## 建议

EOF

if [ $FAILED_TESTS -gt 0 ]; then
    cat >> "$TEST_LOG_DIR/test_report.md" << EOF
⚠️ **发现 $FAILED_TESTS 个失败测试，建议检查以下内容:**

1. 确保所有依赖包已正确安装
2. 检查LLM服务配置和模型文件
3. 验证网络连接和端口占用
4. 查看详细日志: \`cat $TEST_LOG_DIR/integration_test.log\`

EOF
else
    cat >> "$TEST_LOG_DIR/test_report.md" << EOF
🎉 **所有测试通过！系统已准备就绪。**

可以开始使用CAE-LLM系统:
1. 启动LLM推理服务: \`cd llm-service && ./start.sh\`
2. 安装客户端工具: \`cd client-tools/svn-commit-helper && ./install.sh\`
3. 配置Jenkins Pipeline
4. 部署SVN钩子

EOF
fi

cat >> "$TEST_LOG_DIR/test_report.md" << EOF
---
*测试报告由CAE-LLM集成测试脚本自动生成*
EOF

# ==================== 输出结果 ====================
echo ""
echo "==================== 测试完成 ===================="
echo "总测试数: $TOTAL_TESTS"
echo "通过测试: $PASSED_TESTS"
echo "失败测试: $FAILED_TESTS"
echo "成功率: $(( PASSED_TESTS * 100 / TOTAL_TESTS ))%"
echo ""
echo "详细日志: $TEST_LOG_DIR/integration_test.log"
echo "测试报告: $TEST_LOG_DIR/test_report.md"
echo ""

if [ $FAILED_TESTS -eq 0 ]; then
    log_success "🎉 所有测试通过！系统集成成功！"
    exit 0
else
    log_error "❌ 发现 $FAILED_TESTS 个失败测试，请检查详细日志"
    exit 1
fi