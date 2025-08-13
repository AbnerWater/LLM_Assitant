# SVN智能提交助手

自动生成符合Conventional Commits规范的SVN提交信息。

## 功能特性

- 🚀 **智能生成**: 分析代码变更自动生成提交信息
- 📝 **规范格式**: 符合Conventional Commits标准
- 🔄 **交互式**: 支持接受、编辑、重新生成操作
- ⚙️ **可配置**: 灵活的配置选项
- 🎯 **SVN集成**: 深度集成SVN工作流

## 快速开始

### 安装

```bash
# Linux/macOS
cd client-tools/svn-commit-helper
chmod +x install.sh
./install.sh

# Windows
cd client-tools\svn-commit-helper
install.bat
```

### 使用

1. **在SVN工作目录中运行**
   ```bash
   # Linux/macOS
   svn-commit-helper
   
   # Windows
   svn-commit-helper.bat
   ```

2. **查看帮助**
   ```bash
   svn-commit-helper --help
   ```

3. **显示详细diff**
   ```bash
   svn-commit-helper --show-diff
   ```

## 使用流程

1. **检查环境**: 自动检查SVN和LLM服务状态
2. **获取变更**: 分析当前工作副本的代码变更
3. **生成提交信息**: 调用LLM生成符合规范的提交信息
4. **交互确认**: 用户可以接受、编辑或重新生成
5. **执行提交**: 自动执行SVN提交

## 交互选项

运行后会显示生成的提交信息，用户可以选择:

- **[A] Accept**: 接受并提交
- **[E] Edit**: 打开编辑器修改提交信息
- **[R] Retry**: 重新生成提交信息
- **[C] Cancel**: 取消操作

## 配置文件

配置文件位置: `config.yaml`

### LLM服务配置

```yaml
llm_service:
  base_url: "http://localhost:8000"  # LLM API地址
  timeout: 30                        # 请求超时时间
  api_key: null                      # API密钥(可选)
```

### 提交信息配置

```yaml
commit_message:
  temperature: 0.5                   # 生成温度
  max_tokens: 200                    # 最大token数
  show_detailed_diff: false          # 是否显示详细diff
  max_diff_lines: 50                 # diff最大显示行数
```

### 交互配置

```yaml
interaction:
  editor: null                       # 编辑器命令(null=系统默认)
  colored_output: true               # 彩色输出
  confirm_timeout: 30                # 确认超时时间
```

## 生成的提交信息格式

遵循Conventional Commits规范:

```
<type>(<scope>): <description>
```

### 类型 (type)

- `feat`: 新功能
- `fix`: 错误修复
- `docs`: 文档更新
- `style`: 代码格式调整
- `refactor`: 代码重构
- `test`: 测试相关
- `chore`: 构建或维护相关

### 示例

```
feat(auth): 添加用户登录功能
fix(api): 修复数据验证错误
docs(readme): 更新安装说明
refactor(utils): 优化字符串处理函数
```

## 环境要求

- Python 3.8+
- SVN客户端
- LLM推理服务运行中

## 故障排除

### 常见问题

**Q: "SVN不可用或当前目录不是SVN工作副本"**
```
解决: 确保在SVN工作目录中运行，或检查SVN客户端是否安装
```

**Q: "LLM推理服务不可用"**
```
解决: 确保LLM推理服务已启动，检查配置中的API地址
```

**Q: "没有检测到代码变更"**
```
解决: 确保有待提交的文件修改，可以用 svn status 检查
```

**Q: 生成的提交信息不准确**
```
解决: 
1. 使用 [R] 选项重新生成
2. 使用 [E] 选项手动编辑
3. 调整配置中的temperature参数
```

### 日志调试

启用详细日志:

```yaml
logging:
  level: "DEBUG"
```

或设置环境变量:
```bash
export LOG_LEVEL=DEBUG
svn-commit-helper
```

## 高级配置

### 自定义编辑器

```yaml
interaction:
  editor: "code"  # VS Code
  # editor: "vim"   # Vim
  # editor: "nano"  # Nano
```

### 自定义提示词

修改LLM服务的提示词模板以适应项目需求。

### 集成IDE

可以将工具集成到IDE中作为外部工具:

**VS Code tasks.json**:
```json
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
```

## 依赖包

- `requests`: HTTP客户端
- `PyYAML`: YAML配置解析

## 许可证

企业内部使用，遵循项目整体许可证。