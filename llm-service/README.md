# LLM推理服务

CAE-LLM开发生命周期增强套件的核心组件，提供基于大型语言模型的文本生成API服务。

## 功能特性

- 🚀 **RESTful API**: 标准HTTP接口，易于集成
- 🎯 **多任务支持**: 代码审查、提交信息生成、发行说明
- 🔧 **灵活配置**: YAML配置文件，支持多环境
- 📝 **智能提示**: 可定制的prompt模板系统
- 🐳 **容器化**: Docker支持，便于部署
- 📊 **健康监控**: 内置健康检查和状态监控

## 快速开始

### 环境要求

- Python 3.8+
- 可选: CUDA (GPU加速)
- 内存: 建议4GB+

### 本地开发

1. **克隆项目**
   ```bash
   cd llm-service
   ```

2. **启动服务**
   ```bash
   # Linux/macOS
   ./start.sh
   
   # Windows
   start.bat
   ```

3. **访问服务**
   - API地址: http://localhost:8000
   - 文档页面: http://localhost:8000/docs

### Docker部署

```bash
# 构建镜像
docker build -t cae-llm-service .

# 运行容器
docker run -p 8000:8000 cae-llm-service
```

## API使用

### 生成文本

```bash
curl -X POST "http://localhost:8000/api/v1/generate" \
     -H "Content-Type: application/json" \
     -d '{
       "prompt": "修复了登录验证的bug",
       "task_type": "commit_message",
       "config": {
         "temperature": 0.5,
         "max_tokens": 100
       }
     }'
```

### 健康检查

```bash
curl "http://localhost:8000/api/v1/health"
```

## 配置说明

主配置文件: `config/default.yaml`

### 模型配置

```yaml
model:
  name: "microsoft/DialoGPT-medium"  # 模型名称
  device: "auto"                     # 设备选择: auto/cpu/cuda
  max_length: 1024                   # 最大输入长度
  temperature: 0.7                   # 生成温度
```

### 任务配置

```yaml
tasks:
  code_review:
    max_tokens: 2048      # 代码审查最大输出长度
    temperature: 0.3      # 较低温度确保准确性
  commit_message:
    max_tokens: 200       # 提交信息简洁输出
    temperature: 0.5      # 中等温度平衡创造性
```

## 支持的任务类型

| 任务类型 | 描述 | 用途 |
|---------|------|------|
| `code_review` | 代码审查和质量分析 | Jenkins自动化审查 |
| `commit_message` | 智能提交信息生成 | 客户端工具辅助 |
| `release_notes` | 发行说明生成 | 版本发布文档 |

## 自定义Prompt

在 `prompts/` 目录下修改对应的模板文件:

- `code_review.txt` - 代码审查提示
- `commit_message.txt` - 提交信息提示  
- `release_notes.txt` - 发行说明提示

模板支持Jinja2语法:
```text
请分析以下代码变更:
{{ content }}

请提供详细的审查意见...
```

## 性能优化

### GPU加速

1. 安装CUDA版本的PyTorch
2. 设置配置文件中的 `device: "cuda"`
3. 调整批处理大小以适应显存

### 模型选择

| 模型 | 大小 | 性能 | 建议用途 |
|------|------|------|----------|
| DialoGPT-small | ~100MB | 快速 | 开发测试 |
| DialoGPT-medium | ~400MB | 平衡 | 生产环境 |
| Code Llama 7B | ~7GB | 高质量 | 大型部署 |

## 故障排除

### 常见问题

**Q: 模型加载失败**
```
解决: 检查网络连接，模型会从HuggingFace下载
或手动下载模型到 models/ 目录
```

**Q: 内存不足**
```
解决: 选择更小的模型或增加系统内存
设置 device: "cpu" 减少显存需求
```

**Q: 响应时间过长**
```
解决: 启用GPU加速或减少max_tokens设置
考虑模型量化减少计算开销
```

### 日志查看

开发模式下日志输出到控制台，生产环境建议使用日志聚合工具。

```bash
# 查看详细日志
export LOG_LEVEL=DEBUG
python -m uvicorn app.main:app --log-level debug
```

## 开发指南

### 添加新任务类型

1. 在 `app/api/v1/models.py` 中添加新的任务类型
2. 在 `prompts/` 目录创建对应模板文件
3. 更新配置文件添加任务配置
4. 重启服务使配置生效

### API扩展

参考 `app/api/v1/endpoints.py` 添加新的API端点。

## 许可证

本项目用于企业内部使用，请遵守相关开源协议。