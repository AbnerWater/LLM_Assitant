# 发行说明生成器

自动化发行说明和变更日志生成工具，基于SVN提交记录和LLM智能分析。

## 功能特性

- 📊 **SVN集成**: 自动提取版本范围内的提交记录
- 🤖 **AI增强**: 使用LLM智能分析和润色发行说明
- 📝 **多格式输出**: 支持Markdown和HTML格式
- 🏷️ **智能分类**: 自动分类提交类型（功能、修复、文档等）
- 👥 **贡献统计**: 自动统计参与开发者和变更量
- 🔄 **备用方案**: LLM不可用时自动降级到模板生成
- 🚀 **Jenkins集成**: 完整的CI/CD流水线支持

## 快速开始

### 1. 手动生成

```bash
# 提取SVN日志
python3 scripts/extract_logs.py \
    --repository /var/svn/repos/myproject \
    --start-revision 1000 \
    --end-revision 1100 \
    --output logs.json

# 生成发行说明
python3 scripts/generate_notes.py \
    --logs-file logs.json \
    --version "v2.1.0" \
    --output release_notes.md
```

### 2. Jenkins流水线

1. **创建Jenkins任务**
   - 任务名称: `release-notes-generator`
   - 类型: Pipeline
   - 参数化构建: 启用

2. **参数配置**
   ```
   VERSION: 版本号 (如: v2.1.0)
   START_REVISION: 起始SVN版本号
   END_REVISION: 结束SVN版本号 (默认: HEAD)
   REPOSITORY: SVN仓库路径
   RELEASE_DATE: 发布日期 (可选)
   OUTPUT_FORMAT: 输出格式 (markdown/html/both)
   ```

3. **运行任务**
   ```bash
   # 触发构建
   curl -X POST "http://jenkins:8080/job/release-notes-generator/buildWithParameters" \
        -d "VERSION=v2.1.0&START_REVISION=1000&END_REVISION=HEAD&REPOSITORY=/var/svn/repos/myproject"
   ```

## 组件说明

### 脚本工具

| 脚本 | 功能 | 输入 | 输出 |
|------|------|------|------|
| `extract_logs.py` | SVN日志提取 | 仓库路径、版本范围 | JSON格式日志 |
| `generate_notes.py` | 发行说明生成 | 日志文件、版本号 | Markdown发行说明 |

### 模板系统

- `release_notes.md`: 发行说明模板
- `changelog.md`: 变更日志模板

### Jenkins流水线

5个主要阶段:
1. **Preparation**: 参数验证和环境准备
2. **Health Check**: 检查SVN和LLM服务状态
3. **Extract SVN Logs**: 提取指定范围的提交记录
4. **Generate Release Notes**: 调用LLM生成发行说明
5. **Publish Results**: 归档文件和发布结果

## 配置文件

### 发行说明配置 (`config/release_config.yaml`)

```yaml
# LLM服务配置
llm_service:
  base_url: "http://llm-service:8000"
  timeout: 30

# 生成配置
release_notes:
  template: "default"
  max_commits: 100
  group_by_type: true
  include_authors: true
  include_file_stats: true

# 提交分类规则
commit_classification:
  feat: ['feat', 'feature', 'add', '新增', '添加', '功能']
  fix: ['fix', 'bug', '修复', '修正', '解决']
  docs: ['doc', 'docs', '文档', '说明']
  style: ['style', 'format', '格式', '样式']
  refactor: ['refactor', '重构', '优化', 'optimize']
  test: ['test', '测试', 'spec']
  chore: ['chore', 'build', '构建', '配置', 'config']
```

## 输出示例

### 标准发行说明

```markdown
# v2.1.0 发行说明

*发布日期: 2024-08-13*

## 📋 版本概览

本版本包含50个提交，8位开发者参与贡献，主要新增了用户管理功能并修复了多个关键问题。

## 🚀 新功能 (Features)

- **用户权限管理系统**: 新增基于角色的权限控制 (Rev 1050)
- **批量数据导入**: 支持Excel和CSV格式的批量数据导入 (Rev 1045)
- **实时通知功能**: 集成WebSocket实现实时消息推送 (Rev 1038)

## 🐛 错误修复 (Bug Fixes)

- **修复内存泄漏**: 解决长时间运行导致的内存占用问题 (Rev 1048)
- **数据库连接优化**: 修复高并发下的连接池异常 (Rev 1042)
- **界面响应问题**: 修复大数据量加载时的界面卡顿 (Rev 1035)

## 👥 贡献者

感谢本版本的所有贡献者: 张三, 李四, 王五, 赵六, 钱七, 孙八, 周九, 吴十

## 📊 统计信息

- 总提交数: 50
- 文件变更: 156
- 参与开发: 8 人
```

## 高级特性

### 1. 智能提交分类

系统自动分析提交消息，按以下规则分类:

```yaml
commit_classification:
  feat:     # 新功能
    - 包含 "feat", "feature", "add", "新增", "添加" 等关键词
  
  fix:      # 错误修复
    - 包含 "fix", "bug", "修复", "修正" 等关键词
  
  docs:     # 文档更新  
    - 包含 "doc", "docs", "文档", "说明" 等关键词
```

### 2. LLM增强生成

当LLM服务可用时，系统会:

1. **智能润色**: 优化提交消息的表达
2. **内容归纳**: 提取关键变更和亮点
3. **用户导向**: 从用户角度描述功能价值
4. **格式优化**: 生成结构化的专业文档

### 3. 备用方案

LLM服务不可用时，系统自动切换到模板生成:

- 基于配置规则自动分类
- 使用预定义模板格式化
- 保证基础功能可用
- 生成简洁清晰的发行说明

### 4. 多格式输出

```bash
# 仅生成Markdown
--output-format markdown

# 仅生成HTML  
--output-format html

# 同时生成两种格式
--output-format both
```

## 使用场景

### 1. 版本发布

```bash
# 准备v2.1.0发布
python3 scripts/generate_notes.py \
    --logs-file v2.1.0_logs.json \
    --version "v2.1.0" \
    --release-date "2024-08-15" \
    --output "RELEASE_NOTES_v2.1.0.md"
```

### 2. 月度总结

```bash
# 生成7月份变更总结
python3 scripts/extract_logs.py \
    --repository /var/svn/repos/project \
    --start-revision 1000 \
    --end-revision 1100 \
    --output july_logs.json

python3 scripts/generate_notes.py \
    --logs-file july_logs.json \
    --version "July 2024 Summary" \
    --output july_summary.md
```

### 3. 持续集成

在Jenkins中配置定期任务，自动生成每日/每周变更摘要。

## 故障排除

### 常见问题

**Q: SVN日志提取失败**
```
检查SVN仓库路径和权限
确认版本号范围有效
验证SVN命令行工具可用
```

**Q: LLM生成内容质量不佳**
```
调整temperature参数 (建议0.3-0.7)
优化提交消息质量
检查prompt模板设置
增加max_tokens限制
```

**Q: 提交分类不准确**
```
在配置文件中调整分类关键词
添加项目特定的术语
使用更标准的提交信息格式
```

### 调试模式

```bash
# 启用详细日志
python3 scripts/generate_notes.py \
    --logs-file logs.json \
    --version "v1.0.0" \
    --verbose \
    --output notes.md

# 不使用LLM测试
python3 scripts/generate_notes.py \
    --logs-file logs.json \
    --version "v1.0.0" \
    --no-llm \
    --output notes.md
```

## 扩展开发

### 1. 自定义模板

在 `templates/` 目录添加新模板:

```markdown
# custom_template.md
# {{ version }} 发行说明

定制的模板格式...
```

### 2. 添加输出格式

```python
# 在generate_notes.py中添加新格式支持
def export_to_confluence(notes_content):
    # 转换为Confluence格式
    pass

def export_to_pdf(notes_content):
    # 生成PDF版本
    pass
```

### 3. 集成其他工具

```bash
# 集成JIRA
python3 scripts/generate_notes.py \
    --logs-file logs.json \
    --version "v1.0.0" \
    --jira-project PROJECT-KEY \
    --output notes.md

# 集成Slack通知
python3 scripts/send_to_slack.py \
    --notes-file notes.md \
    --channel "#releases"
```

## 许可证

企业内部使用，遵循项目整体许可证。