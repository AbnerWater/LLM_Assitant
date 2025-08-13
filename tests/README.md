# 测试说明文档

本目录包含CAE-LLM开发生命周期增强套件的完整测试套件。

## 测试类型

### 1. 集成测试 (`integration_test.sh`)

**目的**: 验证整个系统的端到端功能

**测试范围**:
- 环境检查 (Python, SVN, 依赖包)
- LLM推理服务 (启动、健康检查、API调用)
- 客户端工具 (API客户端、工具函数)
- Jenkins模块 (脚本语法、配置验证)
- 发行说明生成器 (模板渲染、日志解析)
- 端到端工作流验证
- 安全检查 (敏感信息、文件权限)

**运行方式**:
```bash
chmod +x tests/integration_test.sh
./tests/integration_test.sh
```

**输出**:
- 控制台测试进度
- `tests/logs/integration_test.log` - 详细日志
- `tests/logs/test_report.md` - 测试报告

### 2. 单元测试 (`unit_tests.py`)

**目的**: 验证各个组件的核心功能

**测试模块**:
- `TestLLMService`: LLM推理服务组件
- `TestClientTools`: 客户端工具库
- `TestJenkinsModules`: Jenkins分析模块
- `TestReleaseGenerator`: 发行说明生成器
- `TestSystemIntegration`: 系统集成兼容性

**运行方式**:
```bash
python3 tests/unit_tests.py
```

**测试覆盖**:
- 配置加载和验证
- API客户端功能
- 提示词模板处理
- 文件格式验证
- 错误处理机制

### 3. 性能基准测试 (`performance_test.py`)

**目的**: 评估系统性能指标

**测试项目**:
- LLM响应时间 (平均、最值、标准差)
- 并发请求处理能力
- 不同任务类型性能对比
- 大输入处理能力
- 健康检查响应时间

**运行方式**:
```bash
# 基本性能测试
python3 tests/performance_test.py

# 指定服务地址
python3 tests/performance_test.py --url http://your-llm-service:8000

# 保存报告
python3 tests/performance_test.py --output performance_report.md
```

**性能指标**:
- 响应时间: < 5s (优秀), 5-15s (良好), > 15s (需优化)
- 并发成功率: ≥ 95% (优秀), 80-95% (良好), < 80% (需优化)

## 测试数据

### 测试环境要求

**最低配置**:
- Python 3.8+
- 内存: 4GB+
- 磁盘: 2GB可用空间
- 网络: 内网连接

**依赖包**:
```bash
pip install requests PyYAML jinja2 unittest-mock
```

**服务要求**:
- LLM推理服务运行在端口8000
- SVN命令行工具可用
- 有效的配置文件

### 测试数据文件

测试过程中会在 `tests/data/` 创建临时文件:
- `test_diff.txt` - 模拟代码变更
- `svn_logs.json` - 模拟SVN日志
- `*.tmp` - 临时测试文件

测试日志保存在 `tests/logs/`:
- `integration_test.log` - 集成测试日志
- `test_report.md` - 测试报告
- `performance_report.md` - 性能报告

## 测试场景

### 正常场景测试

1. **完整工作流**:
   ```
   代码变更 → SVN提交 → 钩子触发 → Jenkins分析 → LLM处理 → 邮件通知
   ```

2. **客户端使用**:
   ```
   开发者修改 → 运行提交助手 → LLM生成提交信息 → 确认提交
   ```

3. **发行说明生成**:
   ```
   版本发布 → 提取SVN日志 → LLM分析分类 → 生成Markdown文档
   ```

### 异常场景测试

1. **服务不可用**:
   - LLM服务离线时的降级处理
   - 网络连接异常的错误处理
   - 服务响应超时的重试机制

2. **输入异常**:
   - 空输入或无效输入处理
   - 超大输入的处理能力
   - 特殊字符和编码问题

3. **配置错误**:
   - 配置文件缺失或格式错误
   - 无效的服务地址配置
   - 权限不足的文件访问

### 边界条件测试

1. **性能极限**:
   - 最大并发用户数
   - 最大输入文本长度
   - 连续长时间运行稳定性

2. **资源限制**:
   - 低内存环境运行
   - 网络带宽限制影响
   - 磁盘空间不足处理

## 测试自动化

### CI/CD集成

Jenkins Pipeline示例:
```groovy
pipeline {
    agent any
    stages {
        stage('Unit Tests') {
            steps {
                sh 'python3 tests/unit_tests.py'
            }
        }
        stage('Integration Tests') {
            steps {
                sh './tests/integration_test.sh'
            }
        }
        stage('Performance Tests') {
            steps {
                sh 'python3 tests/performance_test.py --output performance_report.md'
                archiveArtifacts artifacts: 'performance_report.md'
            }
        }
    }
    post {
        always {
            publishTestResults testResultsPattern: 'tests/logs/*.xml'
        }
    }
}
```

### 定期测试

建议的测试频率:
- **单元测试**: 每次代码提交
- **集成测试**: 每日构建
- **性能测试**: 每周一次
- **完整测试**: 版本发布前

### 测试报告

自动生成的测试报告包含:
- 测试执行概要
- 通过/失败统计
- 性能指标趋势
- 错误详情和建议
- 系统健康状态

## 故障排除

### 常见测试失败

**LLM服务连接失败**:
```bash
# 检查服务状态
curl http://localhost:8000/api/v1/health

# 检查端口占用
netstat -tlnp | grep 8000

# 查看服务日志
tail -f llm-service/logs/service.log
```

**依赖包缺失**:
```bash
# 安装缺失依赖
pip install -r llm-service/requirements.txt
pip install requests PyYAML jinja2

# 检查Python版本
python3 --version
```

**权限问题**:
```bash
# 设置脚本执行权限
chmod +x tests/integration_test.sh

# 检查文件权限
ls -la tests/
```

**配置文件错误**:
```bash
# 验证YAML语法
python3 -c "import yaml; yaml.safe_load(open('config.yaml'))"

# 检查配置完整性
python3 tests/unit_tests.py TestSystemIntegration.test_config_consistency
```

### 调试模式

启用详细调试信息:
```bash
# 集成测试调试
DEBUG=1 ./tests/integration_test.sh

# 性能测试详细输出  
python3 tests/performance_test.py --verbose

# 单元测试详细模式
python3 -m unittest tests.unit_tests -v
```

### 测试环境重置

清理测试环境:
```bash
# 停止所有服务
pkill -f "uvicorn.*app.main"

# 清理临时文件
rm -rf tests/data/*.tmp tests/logs/*

# 重置配置
git checkout llm-service/config/default.yaml
```

## 测试最佳实践

### 测试前准备

1. **环境检查**:
   - 确保所有依赖已安装
   - 验证服务配置正确
   - 检查网络连接状态

2. **数据备份**:
   - 备份重要配置文件
   - 保存现有测试报告
   - 记录当前系统状态

### 测试执行

1. **按顺序执行**:
   - 先运行单元测试
   - 再运行集成测试
   - 最后运行性能测试

2. **监控资源使用**:
   - 观察CPU和内存占用
   - 监控网络流量
   - 检查磁盘空间

### 测试后分析

1. **结果分析**:
   - 对比历史测试数据
   - 识别性能趋势
   - 分析失败原因

2. **报告生成**:
   - 汇总测试结果
   - 生成趋势图表
   - 提出改进建议

## 测试扩展

### 添加新测试

1. **单元测试**:
   ```python
   class TestNewComponent(unittest.TestCase):
       def test_new_feature(self):
           # 测试逻辑
           pass
   ```

2. **集成测试**:
   ```bash
   # 在integration_test.sh中添加
   run_test "new_feature_test" "your_test_command"
   ```

3. **性能测试**:
   ```python
   def test_new_performance_metric(self):
       # 性能测试逻辑
       pass
   ```

### 自定义测试配置

创建测试配置文件 `tests/test_config.yaml`:
```yaml
test_settings:
  llm_service_url: "http://localhost:8000"
  timeout: 30
  iterations: 10
  
performance_thresholds:
  max_response_time: 15.0
  min_success_rate: 95.0
  max_memory_usage: "2GB"
```

---

*测试文档由CAE-LLM开发团队维护，最后更新: 2024-08-13*