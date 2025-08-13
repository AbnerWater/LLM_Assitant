# CAE-LLM 开发生命周期增强套件

## 项目概述

CAE-LLM开发生命周期增强套件是一个集成SVN版本控制、Jenkins CI/CD和大型语言模型(LLM)的智能化开发辅助工具。通过AI技术自动化代码审查、提交信息生成和发行说明编写，显著提升CAE软件开发团队的生产力和代码质量。

### 核心特性

- 🚀 **智能提交助手**: 自动生成符合规范的SVN提交信息
- 🤖 **AI代码审查**: 基于LLM的自动化代码质量分析
- ⚠️ **影响分析**: 关键文件变更的依赖影响评估
- 📧 **自动通知**: HTML格式的邮件审查报告
- 📝 **发行说明**: 智能生成版本发布文档
- 🔄 **无缝集成**: 深度集成现有SVN和Jenkins工作流

### 系统架构

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   SVN Repository   │    │   Jenkins Server    │    │   LLM Service   │
│                 │    │                 │    │                 │
│ ┌─────────────┐ │    │ ┌─────────────┐ │    │ ┌─────────────┐ │
│ │Post-Commit  │ │    │ │Code Analysis│ │    │ │FastAPI      │ │
│ │Hook         │ ├────┤ │Pipeline     │ ├────┤ │Service      │ │
│ └─────────────┘ │    │ └─────────────┘ │    │ └─────────────┘ │
└─────────────────┘    │ ┌─────────────┐ │    └─────────────────┘
                       │ │Release Notes│ │
┌─────────────────┐    │ │Generator    │ │
│Developer        │    │ └─────────────┘ │
│Workstation      │    └─────────────────┘
│                 │
│ ┌─────────────┐ │
│ │Commit Helper│ │
│ │Tool         │ │
│ └─────────────┘ │
└─────────────────┘
```

## 快速开始

### 环境要求

**服务器端**:
- Linux服务器 (推荐Ubuntu 20.04+)
- Python 3.8+
- Jenkins 2.x+ (已安装Subversion和Email Extension插件)
- SVN服务器
- 内存: 8GB+ (推荐)
- 存储: 20GB+ 可用空间

**客户端**:
- Windows/Linux/macOS
- Python 3.8+
- SVN命令行客户端

### 5分钟部署指南

#### 1. 部署LLM推理服务

```bash
# 克隆项目
git clone <project-repository>
cd CAE-LLM

# 启动LLM服务
cd llm-service
./start.sh

# 验证服务
curl http://localhost:8000/api/v1/health
```

#### 2. 安装客户端工具

```bash
# 安装提交助手
cd client-tools/svn-commit-helper
./install.sh

# 测试工具
svn-commit-helper --help
```

#### 3. 配置Jenkins

```bash
# 部署Jenkins模块
cp -r jenkins-modules/code-analyzer/* $JENKINS_HOME/workspace/code-analysis/

# 创建Jenkins任务
# 任务名: code-analysis
# 类型: Pipeline
# 参数: REVISION, REPOSITORY, AUTHOR
```

#### 4. 安装SVN钩子

```bash
# 安装post-commit钩子
cd jenkins-modules/hooks
./install_hooks.sh /var/svn/repos/myproject http://jenkins:8080 svn-user token123
```

### 验证部署

运行集成测试验证系统:

```bash
# 运行完整测试套件
./tests/integration_test.sh

# 检查测试报告
cat tests/logs/test_report.md
```

## 组件详情

### 1. LLM推理服务

**位置**: `llm-service/`
**功能**: 提供基于大语言模型的文本生成API服务

**主要接口**:
- `POST /api/v1/generate` - 文本生成
- `GET /api/v1/health` - 健康检查
- `GET /api/v1/tasks` - 支持的任务类型

**支持的任务类型**:
- `code_review`: 代码审查和质量分析
- `commit_message`: 智能提交信息生成  
- `release_notes`: 发行说明生成

**配置文件**: `config/default.yaml`

### 2. 智能提交助手

**位置**: `client-tools/svn-commit-helper/`
**功能**: 本地客户端工具，自动生成SVN提交信息

**使用流程**:
1. 开发者在SVN工作目录修改代码
2. 运行 `svn-commit-helper`
3. 工具分析代码变更并调用LLM生成提交信息
4. 开发者确认后自动执行SVN提交

**配置文件**: `config.yaml`

### 3. Jenkins代码分析模块

**位置**: `jenkins-modules/code-analyzer/`
**功能**: 自动化代码审查和影响分析

**工作流程**:
1. SVN提交触发post-commit钩子
2. 钩子调用Jenkins参数化构建
3. Jenkins提取代码变更并调用LLM分析
4. 生成HTML格式审查报告
5. 通过邮件发送给开发者和团队

**核心脚本**:
- `analyze_code.py`: 代码分析主脚本
- `analyze_impact.py`: 关键文件影响分析
- `send_report.py`: 邮件报告发送

### 4. 发行说明生成器

**位置**: `release-generator/`
**功能**: 基于SVN日志自动生成发行说明

**使用方式**:
```bash
# 提取SVN日志
python3 scripts/extract_logs.py \
    --repository /var/svn/repos/project \
    --start-revision 1000 \
    --end-revision 1100 \
    --output logs.json

# 生成发行说明
python3 scripts/generate_notes.py \
    --logs-file logs.json \
    --version "v2.1.0" \
    --output release_notes.md
```

## 配置指南

### LLM服务配置

编辑 `llm-service/config/default.yaml`:

```yaml
# 模型配置
model:
  name: "microsoft/DialoGPT-medium"  # 可替换为其他模型
  device: "auto"                     # auto/cpu/cuda
  temperature: 0.7

# 任务配置
tasks:
  code_review:
    max_tokens: 2048
    temperature: 0.3
  commit_message:
    max_tokens: 200
    temperature: 0.5
```

### Jenkins集成配置

编辑 `jenkins-modules/code-analyzer/config/analysis_config.yaml`:

```yaml
# LLM服务地址
llm_service:
  base_url: "http://your-llm-server:8000"

# 关键文件配置
critical_files:
  patterns:
    - "src/core/*.h"
    - "include/*.hpp"
  directories:
    - "src/core"
    - "config"

# 邮件配置
email:
  smtp_server: "smtp.company.com"
  recipients:
    code_review:
      - "dev-team@company.com"
```

### 客户端工具配置

编辑 `client-tools/svn-commit-helper/config.yaml`:

```yaml
# LLM服务配置
llm_service:
  base_url: "http://your-llm-server:8000"

# 提交信息配置
commit_message:
  temperature: 0.5
  max_tokens: 200
  show_detailed_diff: false
```

## 使用指南

### 开发者日常使用

#### 1. 智能提交代码

```bash
# 在SVN工作目录中
cd /path/to/your/svn/project

# 修改代码后使用智能提交助手
svn-commit-helper

# 工具会:
# 1. 分析代码变更
# 2. 生成提交信息
# 3. 供用户确认
# 4. 自动执行提交
```

#### 2. 查看代码审查报告

提交代码后2-5分钟内会收到包含以下内容的邮件:
- 代码变更概要
- AI代码审查意见
- 潜在问题和改进建议
- 关键文件影响分析(如适用)

### 团队负责人使用

#### 1. 生成发行说明

```bash
# 准备版本发布
python3 release-generator/scripts/generate_notes.py \
    --logs-file project_logs.json \
    --version "v2.1.0" \
    --release-date "2024-08-15" \
    --output RELEASE_NOTES_v2.1.0.md
```

#### 2. 监控代码质量

通过Jenkins查看:
- 代码分析历史记录
- 团队提交质量趋势
- 关键文件变更频率

### 系统管理员使用

#### 1. 服务监控

```bash
# 检查LLM服务状态
curl http://localhost:8000/api/v1/health

# 查看服务日志
tail -f llm-service/logs/service.log

# 监控系统资源
htop
```

#### 2. 配置管理

```bash
# 更新LLM模型
cd llm-service
# 修改config/default.yaml中的model.name
./restart.sh

# 更新邮件配置
vi jenkins-modules/code-analyzer/config/analysis_config.yaml
```

## 故障排除

### 常见问题

#### LLM服务相关

**Q: LLM服务启动失败**
```bash
# 检查Python环境
python3 --version
pip3 list | grep -E "(torch|transformers|fastapi)"

# 检查端口占用
netstat -tlnp | grep 8000

# 查看详细错误
cd llm-service
python3 -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --log-level debug
```

**Q: 模型加载失败**
```bash
# 检查模型配置
cat llm-service/config/default.yaml | grep model -A 5

# 手动下载模型
cd llm-service/models
# 按文档说明下载对应模型文件
```

#### Jenkins集成相关

**Q: SVN钩子未触发Jenkins**
```bash
# 检查钩子权限
ls -la /var/svn/repos/*/hooks/post-commit

# 测试钩子脚本
cd /var/svn/repos/project/hooks
./post-commit /var/svn/repos/project 123

# 查看钩子日志
tail -f /var/log/svn-hooks/post-commit.log
```

**Q: Jenkins任务构建失败**
```bash
# 检查Jenkins日志
# 在Jenkins控制台查看构建输出

# 验证Python脚本
cd jenkins-modules/code-analyzer/scripts
python3 -m py_compile *.py

# 测试LLM连接
curl -X POST http://localhost:8000/api/v1/generate \
  -H "Content-Type: application/json" \
  -d '{"prompt": "test", "task_type": "commit_message"}'
```

#### 客户端工具相关

**Q: 提交助手无法连接LLM服务**
```bash
# 检查网络连接
ping your-llm-server
telnet your-llm-server 8000

# 检查配置文件
cat client-tools/svn-commit-helper/config.yaml

# 手动测试API
python3 -c "
from client-tools.common.api_client import LLMAPIClient
client = LLMAPIClient('http://your-server:8000')
print(client.health_check())
"
```

### 性能优化

#### LLM服务优化

```yaml
# 启用GPU加速
model:
  device: "cuda"

# 调整生成参数
tasks:
  code_review:
    temperature: 0.3  # 降低随机性
    max_tokens: 1024  # 减少输出长度
```

#### 系统监控

```bash
# 监控资源使用
watch -n 1 "ps aux | grep -E '(uvicorn|python)' | head -10"

# 监控网络连接
watch -n 5 "netstat -an | grep :8000"

# 监控磁盘使用
df -h
du -sh llm-service/models/*
```

## 高级配置

### 自定义LLM模型

```bash
# 下载自定义模型
cd llm-service/models
wget https://example.com/custom-model.tar.gz
tar -xzf custom-model.tar.gz

# 更新配置
vi config/default.yaml
# 修改 model.name 为模型路径
```

### 集成外部工具

#### SonarQube集成

在Jenkins Pipeline中添加:
```groovy
stage('SonarQube Analysis') {
    steps {
        script {
            // 运行SonarQube扫描
            sh 'sonar-scanner'
            
            // 将结果发送给LLM分析
            sh 'python3 scripts/analyze_sonar_results.py'
        }
    }
}
```

#### Slack通知集成

```python
# 在send_report.py中添加Slack通知
def send_slack_notification(message):
    webhook_url = "https://hooks.slack.com/services/..."
    payload = {"text": message}
    requests.post(webhook_url, json=payload)
```

### 多环境部署

#### 开发环境

```yaml
# config/development.yaml
model:
  name: "microsoft/DialoGPT-small"  # 使用小型模型
  
server:
  workers: 1
  
logging:
  level: "DEBUG"
```

#### 生产环境

```yaml  
# config/production.yaml
model:
  name: "custom-large-model"  # 使用大型模型
  
server:
  workers: 4
  
logging:
  level: "INFO"
```

## 安全考虑

### 网络安全

- LLM服务仅在内网运行，禁止公网访问
- 使用HTTPS加密API通信
- 配置防火墙限制访问端口

### 数据安全

- 代码内容仅在内网传输和处理
- 定期清理临时文件和日志
- 敏感配置使用环境变量或加密存储

### 访问控制

```yaml
# API密钥配置
security:
  api_key_header: "X-API-Key"
  allowed_hosts: ["jenkins-server", "dev-workstation"]
```

## 维护和更新

### 定期维护任务

#### 每日
- 检查服务运行状态
- 清理临时文件和旧日志
- 监控系统资源使用

#### 每周  
- 备份配置文件
- 更新依赖包
- 运行性能测试

#### 每月
- 评估模型性能
- 分析使用统计
- 计划功能改进

### 更新流程

```bash
# 1. 备份当前配置
cp -r llm-service/config config.backup.$(date +%Y%m%d)

# 2. 拉取最新代码
git pull origin main

# 3. 更新依赖
cd llm-service
pip install -r requirements.txt

# 4. 重启服务
./restart.sh

# 5. 运行测试
cd ../tests
./integration_test.sh
```

## 许可证和支持

本项目用于企业内部使用，遵循相关开源软件许可协议。

如需技术支持，请联系:
- 开发团队: dev-team@company.com
- 系统管理: sysadmin@company.com

项目文档和代码托管在企业内部Git仓库。