# Jenkins代码分析模块

自动化代码审查和影响分析系统，集成SVN和LLM服务。

## 功能特性

- 🔄 **自动触发**: SVN提交后自动触发分析
- 🤖 **AI审查**: 使用LLM进行智能代码审查
- ⚠️ **影响分析**: 关键文件变更影响评估
- 📧 **邮件通知**: 自动发送HTML格式审查报告
- 🛡️ **容错处理**: 服务异常时不阻塞开发流程
- 📊 **详细报告**: 支持构建产物和历史记录

## 系统架构

```
SVN Commit → Post-Commit Hook → Jenkins Pipeline → Scripts → LLM Service
                                      ↓
                              Email Notification ← HTML Report ← Analysis Results
```

## 组件说明

### 1. SVN钩子 (`hooks/`)
- `post-commit.sh`: SVN提交后自动触发Jenkins
- `install_hooks.sh`: 钩子安装脚本

### 2. Jenkins Pipeline (`Jenkinsfile`)
- 多阶段流水线：健康检查 → 提取变更 → 代码分析 → 影响分析 → 生成报告 → 发送通知
- 参数化构建：支持REVISION、REPOSITORY、AUTHOR参数

### 3. 分析脚本 (`scripts/`)
- `analyze_code.py`: 主代码分析脚本
- `analyze_impact.py`: 关键文件影响分析
- `check_critical_files.py`: 关键文件检查
- `send_report.py`: 邮件报告发送

### 4. 模板系统 (`templates/`)
- `email_template.html`: 响应式HTML邮件模板

## 快速部署

### 1. 安装SVN钩子

```bash
cd jenkins-modules/hooks
chmod +x install_hooks.sh

# 安装钩子
./install_hooks.sh /var/svn/repos/myproject http://jenkins:8080 svn-user token123
```

### 2. 配置Jenkins

1. **创建Pipeline任务**
   - 任务名称: `code-analysis`
   - 类型: Pipeline
   - 参数化构建: 启用

2. **添加参数**
   ```
   REVISION (String): SVN修订版本号
   REPOSITORY (String): SVN仓库路径  
   AUTHOR (String): 提交作者
   ```

3. **Pipeline脚本**
   - 使用 `code-analyzer/Jenkinsfile`
   - 或从SCM获取Pipeline脚本

### 3. 部署脚本和配置

```bash
# 复制到Jenkins工作空间
cp -r jenkins-modules/code-analyzer/* $JENKINS_HOME/workspace/code-analysis/

# 安装Python依赖
pip3 install requests PyYAML jinja2
```

### 4. 配置文件

编辑 `config/analysis_config.yaml`:

```yaml
# LLM服务地址
llm_service:
  base_url: "http://your-llm-service:8000"

# 邮件服务器
email:
  smtp_server: "your-smtp-server.com"
  smtp_user: "your-email@company.com"
  smtp_password: "your-password"
  
# 收件人列表
  recipients:
    code_review:
      - "team@company.com"
```

## 配置指南

### 关键文件配置

定义哪些文件变更需要影响分析:

```yaml
critical_files:
  patterns:
    - "src/core/*.h"      # 核心头文件
    - "include/*.hpp"     # 公共接口
    - "lib/*.so"          # 动态库
  directories:
    - "src/core"          # 核心目录
    - "config"            # 配置目录
```

### 风险级别配置

按影响程度分类文件:

```yaml
impact_analysis:
  risk_levels:
    high:                 # 高风险：核心组件
      - "src/core/*"
      - "include/*"
    medium:               # 中风险：功能模块
      - "src/modules/*"
    low:                  # 低风险：测试文档
      - "test/*"
      - "docs/*"
```

### 依赖关系配置

定义文件间的依赖关系:

```yaml
impact_analysis:
  dependency_map:
    "src/core/*.h":       # 核心头文件变更
      - "src/modules/*"   # 影响所有模块
      - "test/*"          # 影响测试
    "include/*.h":        # 公共接口变更  
      - "src/*"           # 影响所有源码
      - "examples/*"      # 影响示例代码
```

## 工作流程

### 1. 自动触发流程

```
开发者提交代码 (svn commit)
        ↓
SVN post-commit钩子执行
        ↓  
HTTP请求触发Jenkins任务
        ↓
Jenkins Pipeline开始执行
```

### 2. 分析流程

```
提取SVN变更 (svn diff -c REV)
        ↓
检查关键文件 (匹配配置规则)
        ↓
调用LLM分析 (代码审查)
        ↓
生成影响分析 (如有关键文件)
        ↓
渲染HTML报告 (邮件模板)
        ↓
发送邮件通知 (SMTP)
```

### 3. 错误处理

- **LLM服务不可用**: 构建标记为UNSTABLE，发送错误通知
- **分析超时**: 自动终止，记录日志
- **邮件发送失败**: 构建标记为UNSTABLE，记录错误

## 邮件报告

### 报告内容

- ✅ **基本信息**: 版本号、作者、时间、状态
- 📊 **变更概要**: 文件数量、代码量、关键文件标识
- 📁 **文件列表**: 变更文件清单
- 🤖 **AI审查**: 代码质量、潜在问题、改进建议
- ⚠️ **影响分析**: 关键文件变更的影响评估

### 报告类型

1. **代码审查报告**: 正常分析完成
2. **服务错误通知**: LLM服务不可用
3. **流水线失败通知**: Jenkins任务失败
4. **流水线警告通知**: 部分功能异常

## 性能优化

### 1. 分析规则优化

```yaml
analysis:
  max_diff_size: 50000    # 限制diff大小
  skip_file_patterns:     # 跳过二进制文件
    - "*.jpg"
    - "*.exe"
    - "*.dll"
```

### 2. 缓存策略

- Jenkins工作空间保留
- LLM服务缓存配置
- 邮件模板缓存

### 3. 并发控制

```groovy
pipeline {
    options {
        disableConcurrentBuilds()  // 防止并发分析
        timeout(time: 10, unit: 'MINUTES')
    }
}
```

## 监控和维护

### 1. 日志查看

```bash
# SVN钩子日志
tail -f /var/log/svn-hooks/post-commit.log

# Jenkins构建日志
查看Jenkins控制台输出

# 分析脚本日志
设置环境变量 LOG_LEVEL=DEBUG
```

### 2. 性能监控

- 分析耗时统计
- LLM服务响应时间
- 邮件发送成功率
- 构建成功率

### 3. 故障排除

**常见问题**:

```bash
# 检查SVN钩子权限
ls -la /var/svn/repos/*/hooks/post-commit

# 检查Jenkins连接
curl -X POST "http://jenkins:8080/job/code-analysis/build"

# 检查LLM服务
curl "http://llm-service:8000/api/v1/health"

# 检查SMTP配置
python3 -c "import smtplib; print('SMTP OK')"
```

## 扩展功能

### 1. 自定义分析规则

```python
# 在analyze_code.py中添加自定义检查
def custom_analysis_rules(diff_content):
    # 自定义分析逻辑
    pass
```

### 2. 集成其他工具

- 静态代码分析工具 (SonarQube)
- 代码覆盖率工具 (gcov)
- 安全扫描工具 (Checkmarx)

### 3. 多语言支持

```yaml
# 配置文件支持多语言
analysis:
  language_detection: true
  language_specific_rules:
    cpp: ["cppcheck", "clang-tidy"]
    python: ["pylint", "black"]
```

## 许可证

企业内部使用，遵循项目整体许可证。