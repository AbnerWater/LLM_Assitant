# CAE-LLM 用户手册

欢迎使用CAE-LLM开发生命周期增强套件！本手册将帮助您快速掌握系统的使用方法。

## 系统概述

CAE-LLM是一个智能化的开发辅助工具套件，通过AI技术自动化和优化开发生命周期中的关键环节：

- 📝 **智能提交信息生成** - 分析代码变更自动生成标准化提交信息
- 🔍 **AI代码审查** - 自动分析代码质量并提供改进建议  
- 📧 **自动通知系统** - 发送详细的代码审查报告
- 📋 **发行说明生成** - 基于提交历史智能生成版本发布文档

## 快速上手

### 第一次使用

#### 1. 获取客户端工具

联系系统管理员获取客户端工具包，或从内部Git仓库下载：

```bash
# Linux/macOS
git clone <internal-repo> cae-llm-tools
cd cae-llm-tools/client-tools/svn-commit-helper
./install.sh

# Windows  
git clone <internal-repo> cae-llm-tools
cd cae-llm-tools\client-tools\svn-commit-helper
install.bat
```

#### 2. 配置工具

首次运行会提示配置LLM服务地址：

```bash
svn-commit-helper --config
```

或手动编辑配置文件 `~/.cae-llm/config.yaml`：

```yaml
llm_service:
  base_url: "http://your-llm-server:8000"
  timeout: 30
```

#### 3. 验证安装

在任意SVN工作目录中运行测试：

```bash
svn-commit-helper --help
```

如果显示帮助信息，说明安装成功。

### 基础使用流程

```
修改代码 → 运行智能提交助手 → 确认提交信息 → 自动提交 → 接收审查报告
```

## 核心功能详解

### 1. 智能提交助手

#### 基本使用

在SVN工作目录中，完成代码修改后：

```bash
# 基本使用
svn-commit-helper

# 显示详细代码变更
svn-commit-helper --show-diff

# 使用自定义配置
svn-commit-helper --config custom.yaml
```

#### 交互流程

1. **代码分析阶段**
   ```
   🔍 正在分析代码变更...
   ✅ 发现 3 个变更文件
   📝 正在生成提交信息...
   ```

2. **提交信息确认**
   ```
   生成的提交信息:
   🔹 feat(auth): 添加用户登录验证功能
   
   请选择操作:
     [A] Accept  - 接受并提交
     [E] Edit    - 编辑提交信息
     [R] Retry   - 重新生成
     [C] Cancel  - 取消操作
   ```

3. **选择操作**
   - **Accept (A)**: 直接使用生成的提交信息进行提交
   - **Edit (E)**: 打开编辑器修改提交信息
   - **Retry (R)**: 重新调用AI生成新的提交信息
   - **Cancel (C)**: 取消本次操作

#### 提交信息格式

工具生成的提交信息遵循 Conventional Commits 标准：

```
<type>(<scope>): <description>

类型说明:
feat     - 新功能
fix      - 错误修复  
docs     - 文档更新
style    - 代码格式调整
refactor - 代码重构
test     - 测试相关
chore    - 构建或维护相关
```

**示例**:
```
feat(user): 添加用户注册功能
fix(auth): 修复登录验证失败问题
docs(api): 更新API接口说明文档
```

### 2. 代码审查报告

#### 报告内容

提交代码后，您会在2-5分钟内收到包含以下内容的邮件报告：

1. **变更概要**
   - 提交版本号和作者
   - 变更文件数量和代码行数
   - 提交时间和状态

2. **AI代码审查**
   - 代码质量评估
   - 潜在问题识别
   - 安全性分析
   - 性能考虑
   - 改进建议

3. **影响分析** (仅当变更涉及关键文件时)
   - 受影响的系统模块
   - 依赖关系分析
   - 风险评估
   - 测试建议

#### 报告示例

```
📋 代码审查报告 - Rev 1234

基本信息:
• SVN版本: Rev 1234
• 提交作者: 张三
• 分析时间: 2024-08-13 14:30:00
• 分析状态: ✅ 分析完成

变更概要:
• 变更文件数: 3 个文件
• 代码变更量: 156 字符
• 关键文件: 是

🤖 AI代码审查:

1. 代码质量和规范
   ✅ 代码结构清晰，命名规范良好
   ⚠️ 建议添加输入参数验证

2. 潜在问题
   ⚠️ line 45: 可能存在内存泄漏风险
   💡 建议使用智能指针管理内存

3. 性能考虑  
   ✅ 算法复杂度合理
   💡 可考虑添加缓存优化查询性能

⚠️ 影响分析:
关键文件变更影响:
• 核心认证模块可能受影响
• 建议重点测试用户登录流程
• 影响范围: 用户管理、权限控制
```

#### 如何回应审查建议

1. **查看具体建议**: 仔细阅读AI提供的每条建议
2. **评估优先级**: 安全性问题 > 功能问题 > 性能优化 > 代码风格
3. **制定改进计划**: 对于重要建议，创建后续任务或issue
4. **团队讨论**: 对于复杂问题，与团队成员讨论最佳解决方案

### 3. 发行说明生成

#### 使用场景

- 版本发布前生成Release Notes
- 定期生成开发进展报告
- 为客户或管理层准备项目摘要

#### 生成步骤

1. **确定版本范围**
   ```bash
   # 查看SVN版本历史
   svn log --limit 10
   
   # 确定起始和结束版本号
   起始版本: 1000 (上次发布版本)
   结束版本: 1150 (当前版本)
   ```

2. **联系管理员生成**
   
   发送邮件给系统管理员，包含以下信息：
   ```
   收件人: admin@company.com
   主题: 请求生成发行说明 - v2.1.0
   
   请帮助生成以下版本的发行说明:
   - 版本号: v2.1.0
   - 起始版本: Rev 1000
   - 结束版本: Rev 1150  
   - 发布日期: 2024-08-15
   - 项目: CAE主项目
   ```

3. **获取发行说明**
   
   管理员会通过邮件发送生成的Markdown格式发行说明文件。

#### 发行说明内容

生成的发行说明包含：

```markdown
# v2.1.0 发行说明

*发布日期: 2024-08-15*

## 📋 版本概览
本版本包含150个提交，8位开发者参与贡献，主要新增了...

## 🚀 新功能 (Features)
- **用户权限管理**: 新增基于角色的权限控制系统
- **批量数据导入**: 支持Excel和CSV格式批量导入
- **实时通知**: 集成WebSocket实现消息推送

## 🐛 错误修复 (Bug Fixes)  
- **内存泄漏修复**: 解决长时间运行时的内存问题
- **数据库连接优化**: 修复高并发下的连接异常
- **界面响应优化**: 修复大数据量时的卡顿问题

## 👥 贡献者
感谢以下开发者的贡献: 张三、李四、王五...

## 📊 统计信息
- 总提交数: 150
- 文件变更: 456
- 参与开发: 8 人
```

## 高级功能

### 1. 自定义配置

#### 提交信息配置

编辑 `~/.cae-llm/config.yaml` 定制行为：

```yaml
commit_message:
  temperature: 0.5          # 生成随机性 (0-1)
  max_tokens: 200          # 最大长度
  show_detailed_diff: true # 显示详细变更
  max_diff_lines: 50       # diff最大显示行数

interaction:
  editor: "code"           # 自定义编辑器
  colored_output: true     # 彩色输出
  confirm_timeout: 30      # 确认超时时间
```

#### 常用编辑器配置

```yaml
# VS Code
editor: "code"

# Vim
editor: "vim"

# Nano
editor: "nano"

# Windows记事本
editor: "notepad"
```

### 2. 批处理模式

对于自动化脚本，可以使用批处理模式：

```bash
# 非交互模式 (自动接受生成的提交信息)
svn-commit-helper --auto-accept

# 批处理多个目录
for dir in project1 project2 project3; do
    cd $dir
    svn-commit-helper --auto-accept
    cd ..
done
```

### 3. IDE集成

#### VS Code集成

创建 `.vscode/tasks.json`：

```json
{
    "version": "2.0.0",
    "tasks": [
        {
            "label": "Smart Commit",
            "type": "shell",
            "command": "svn-commit-helper",
            "group": "build",
            "presentation": {
                "echo": true,
                "reveal": "always",
                "focus": false,
                "panel": "shared"
            }
        }
    ]
}
```

使用: `Ctrl+Shift+P` → `Tasks: Run Task` → `Smart Commit`

#### IntelliJ IDEA集成

1. 打开 `File` → `Settings` → `Tools` → `External Tools`
2. 点击 `+` 添加新工具
3. 配置：
   - Name: `Smart Commit`
   - Program: `svn-commit-helper`
   - Working directory: `$ProjectFileDir$`

使用: `Tools` → `External Tools` → `Smart Commit`

## 最佳实践

### 1. 提交信息质量

#### 优秀的提交信息特征
```bash
✅ 好的例子:
feat(auth): 添加双因素认证支持
fix(api): 修复用户数据查询超时问题
docs(readme): 更新安装说明和依赖要求

❌ 避免的例子:
update
fix bug
修改文件
```

#### 提高AI生成质量的技巧

1. **保持变更内容聚焦**: 每次提交只包含相关的变更
2. **合理的变更粒度**: 避免单次提交包含过多文件
3. **清晰的代码结构**: 良好的代码组织有助于AI理解变更意图

### 2. 代码审查回应

#### 处理审查建议的优先级

1. **安全性问题**: 立即修复
   ```
   ⚠️ 发现SQL注入风险 → 立即修复
   ⚠️ 敏感信息泄露 → 立即处理
   ```

2. **功能性问题**: 及时修复
   ```
   ⚠️ 空指针异常 → 当天修复
   ⚠️ 逻辑错误 → 优先修复
   ```

3. **性能问题**: 计划修复
   ```
   💡 算法优化建议 → 纳入后续计划
   💡 缓存优化建议 → 评估收益后决定
   ```

4. **代码风格**: 渐进改善
   ```
   💡 命名规范建议 → 新代码采用
   💡 结构优化建议 → 重构时考虑
   ```

### 3. 团队协作

#### 建立团队规范

1. **提交信息规范**: 团队统一使用Conventional Commits格式
2. **审查响应时间**: 建议在24小时内回应审查意见
3. **问题跟踪**: 对于复杂问题，创建issue进行跟踪
4. **知识分享**: 定期分享有价值的审查建议

#### 代码质量持续改进

1. **定期审查**: 每周查看代码质量趋势
2. **培训学习**: 根据常见问题组织技术培训
3. **工具优化**: 根据团队反馈调整配置参数
4. **经验总结**: 建立最佳实践知识库

## 故障排除

### 常见问题解答

#### Q1: 提交助手提示"无法连接LLM服务"

**解决方法**:
```bash
# 1. 检查网络连接
ping your-llm-server

# 2. 检查服务状态  
curl http://your-llm-server:8000/api/v1/health

# 3. 检查配置文件
cat ~/.cae-llm/config.yaml

# 4. 联系系统管理员确认服务状态
```

#### Q2: 生成的提交信息质量不满意

**解决方法**:
```bash
# 1. 使用重新生成功能
选择 [R] Retry 重新生成

# 2. 手动编辑提交信息
选择 [E] Edit 进入编辑模式

# 3. 调整配置参数
vi ~/.cae-llm/config.yaml
# 降低temperature值获得更稳定的结果
```

#### Q3: 没有收到代码审查邮件

**检查步骤**:
1. 确认邮箱地址在收件人列表中
2. 检查垃圾邮件文件夹
3. 联系管理员确认邮件服务配置
4. 查看Jenkins构建日志确认任务执行情况

#### Q4: 客户端工具运行缓慢

**优化建议**:
```bash
# 1. 减少diff大小
避免一次性提交过多文件

# 2. 调整超时设置
vi ~/.cae-llm/config.yaml
llm_service:
  timeout: 60  # 增加超时时间

# 3. 使用本地缓存
保持工具更新到最新版本
```

### 错误代码参考

| 错误代码 | 含义 | 解决方法 |
|---------|------|----------|
| E001 | LLM服务连接失败 | 检查网络和服务状态 |
| E002 | SVN命令执行失败 | 确认SVN环境配置 |
| E003 | 配置文件格式错误 | 检查YAML语法 |
| E004 | 权限不足 | 检查文件和目录权限 |
| E005 | 磁盘空间不足 | 清理临时文件 |

### 日志查看

#### 客户端日志
```bash
# Linux/macOS
tail -f ~/.cae-llm/logs/client.log

# Windows
type %USERPROFILE%\.cae-llm\logs\client.log
```

#### 详细调试
```bash
# 启用调试模式
export LOG_LEVEL=DEBUG
svn-commit-helper

# 或使用详细模式
svn-commit-helper --verbose
```

## 版本更新

### 检查更新

```bash
# 检查当前版本
svn-commit-helper --version

# 检查是否有更新 (联系管理员)
# 或查看内部公告
```

### 更新步骤

1. **备份配置**
   ```bash
   cp ~/.cae-llm/config.yaml config.backup
   ```

2. **下载新版本**
   ```bash
   # 从内部仓库获取最新版本
   git pull origin main
   cd client-tools/svn-commit-helper
   ```

3. **重新安装**
   ```bash
   # Linux/macOS
   ./install.sh
   
   # Windows
   install.bat
   ```

4. **恢复配置**
   ```bash
   # 如果配置文件格式有变化，参考新的配置模板
   # 手动合并原有配置
   ```

5. **验证安装**
   ```bash
   svn-commit-helper --help
   svn-commit-helper --version
   ```

## 联系支持

### 技术支持

- **开发团队**: dev-team@company.com
- **系统管理**: admin@company.com  
- **用户手册**: 查看内部Wiki或Git仓库文档

### 反馈建议

我们欢迎您的反馈和建议：

1. **功能建议**: 通过邮件发送给开发团队
2. **问题报告**: 提供详细的错误信息和重现步骤
3. **使用心得**: 分享您的使用经验和最佳实践

### 培训支持

如需团队培训或深度使用指导，请联系：
- **培训预约**: training@company.com
- **文档建议**: docs@company.com

---

**祝您使用愉快！通过CAE-LLM工具，让开发更智能、更高效！** 🚀