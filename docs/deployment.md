# CAE-LLM 部署指南

本文档提供CAE-LLM开发生命周期增强套件的详细部署说明。

## 部署架构

### 推荐架构

```
[企业内网环境]

┌─────────────────────────────────────────────────────────────┐
│                        DMZ 区域                              │
│  ┌─────────────────┐    ┌─────────────────┐                 │
│  │   Nginx/HAProxy  │    │   Jenkins       │                 │
│  │   (负载均衡)      │    │   (CI/CD)       │                 │
│  └─────────────────┘    └─────────────────┘                 │
└─────────────────────────────────────────────────────────────┘
           │                        │
           ▼                        ▼
┌─────────────────────────────────────────────────────────────┐
│                      应用服务区域                             │
│  ┌─────────────────┐    ┌─────────────────┐                 │
│  │   LLM Service   │    │   SVN Server    │                 │
│  │   (AI推理)       │    │   (版本控制)     │                 │
│  └─────────────────┘    └─────────────────┘                 │
│           │                        │                        │
│           ▼                        ▼                        │
│  ┌─────────────────┐    ┌─────────────────┐                 │
│  │   SMTP Server   │    │   File Storage  │                 │
│  │   (邮件服务)     │    │   (共享存储)     │                 │
│  └─────────────────┘    └─────────────────┘                 │
└─────────────────────────────────────────────────────────────┘
           │
           ▼
┌─────────────────────────────────────────────────────────────┐
│                      开发者工作区                             │
│  ┌─────────────────┐    ┌─────────────────┐                 │
│  │  Developer PC   │    │  Developer PC   │                 │
│  │  (客户端工具)    │    │  (客户端工具)    │                 │
│  └─────────────────┘    └─────────────────┘                 │
└─────────────────────────────────────────────────────────────┘
```

### 服务器规格建议

| 服务 | CPU | 内存 | 存储 | 网络 |
|------|-----|------|------|------|
| LLM服务 | 8核+ | 16GB+ | 100GB SSD | 1Gbps |
| Jenkins | 4核 | 8GB | 50GB SSD | 100Mbps |
| SVN服务器 | 4核 | 8GB | 500GB HDD | 100Mbps |
| 文件存储 | 2核 | 4GB | 1TB HDD | 100Mbps |

## 第一阶段：基础环境准备

### 1.1 服务器初始化

#### 操作系统准备
```bash
# Ubuntu 20.04 LTS (推荐)
sudo apt update && sudo apt upgrade -y

# 安装基础工具
sudo apt install -y curl wget git vim htop net-tools

# 配置防火墙
sudo ufw enable
sudo ufw allow ssh
sudo ufw allow 8000/tcp  # LLM服务端口
sudo ufw allow 8080/tcp  # Jenkins端口
```

#### Python环境配置
```bash
# 安装Python 3.8+
sudo apt install -y python3 python3-pip python3-venv

# 安装系统依赖
sudo apt install -y build-essential libssl-dev libffi-dev python3-dev

# 验证安装
python3 --version
pip3 --version
```

#### 创建服务用户
```bash
# 创建专用用户
sudo useradd -m -s /bin/bash cae-llm
sudo usermod -aG sudo cae-llm

# 切换到服务用户
sudo su - cae-llm
```

### 1.2 网络和存储配置

#### 网络配置
```bash
# 配置静态IP (根据实际网络环境调整)
sudo vi /etc/netplan/50-cloud-init.yaml

# 示例配置
network:
  version: 2
  ethernets:
    eth0:
      dhcp4: false
      addresses: [192.168.1.100/24]
      gateway4: 192.168.1.1
      nameservers:
        addresses: [8.8.8.8, 8.8.4.4]

# 应用配置
sudo netplan apply
```

#### 存储配置
```bash
# 创建数据目录
sudo mkdir -p /opt/cae-llm/{data,logs,models,backups}
sudo chown -R cae-llm:cae-llm /opt/cae-llm

# 配置磁盘挂载 (如有额外磁盘)
sudo fdisk /dev/sdb  # 分区
sudo mkfs.ext4 /dev/sdb1  # 格式化
sudo mount /dev/sdb1 /opt/cae-llm/data  # 挂载

# 添加到fstab实现开机自动挂载
echo '/dev/sdb1 /opt/cae-llm/data ext4 defaults 0 2' | sudo tee -a /etc/fstab
```

## 第二阶段：LLM推理服务部署

### 2.1 服务部署

#### 下载和配置
```bash
# 克隆项目 (替换为实际仓库地址)
cd /opt/cae-llm
git clone <internal-git-repo> cae-llm-source
cd cae-llm-source

# 创建Python虚拟环境
cd llm-service
python3 -m venv venv
source venv/bin/activate

# 安装依赖
pip install -r requirements.txt
```

#### 模型配置
```bash
# 下载预训练模型 (根据实际情况选择)
mkdir -p models

# 选项1: 使用HuggingFace模型 (需要网络)
# 模型会在首次运行时自动下载

# 选项2: 使用本地模型文件
# 将模型文件复制到models目录
# cp /path/to/your/model/* models/

# 选项3: 使用企业内部模型
# scp user@model-server:/models/* models/
```

#### 配置文件定制
```bash
# 复制并编辑配置文件
cp config/default.yaml config/production.yaml
vi config/production.yaml

# 关键配置项
server:
  host: "0.0.0.0"
  port: 8000
  workers: 4

model:
  name: "your-preferred-model"
  device: "auto"  # 或 "cuda" 如果有GPU

logging:
  level: "INFO"
  file: "/opt/cae-llm/logs/llm-service.log"
```

### 2.2 系统服务配置

#### 创建systemd服务
```bash
sudo vi /etc/systemd/system/cae-llm.service

# 服务配置内容
[Unit]
Description=CAE-LLM Inference Service
After=network.target

[Service]
Type=simple
User=cae-llm
Group=cae-llm
WorkingDirectory=/opt/cae-llm/cae-llm-source/llm-service
Environment=PATH=/opt/cae-llm/cae-llm-source/llm-service/venv/bin
Environment=PYTHONPATH=/opt/cae-llm/cae-llm-source/llm-service
Environment=ENVIRONMENT=production
ExecStart=/opt/cae-llm/cae-llm-source/llm-service/venv/bin/python -m uvicorn app.main:app --host 0.0.0.0 --port 8000
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

#### 启动服务
```bash
# 重载systemd配置
sudo systemctl daemon-reload

# 启用并启动服务
sudo systemctl enable cae-llm
sudo systemctl start cae-llm

# 检查服务状态
sudo systemctl status cae-llm

# 查看日志
sudo journalctl -u cae-llm -f
```

### 2.3 服务验证

#### 健康检查
```bash
# 基本连接测试
curl http://localhost:8000/api/v1/health

# API功能测试
curl -X POST http://localhost:8000/api/v1/generate \
  -H "Content-Type: application/json" \
  -d '{
    "prompt": "test prompt",
    "task_type": "commit_message",
    "config": {"temperature": 0.5}
  }'

# 性能测试
cd /opt/cae-llm/cae-llm-source/tests
python3 performance_test.py --url http://localhost:8000
```

## 第三阶段：Jenkins集成部署

### 3.1 Jenkins安装配置

#### 安装Jenkins
```bash
# 添加Jenkins仓库
wget -q -O - https://pkg.jenkins.io/debian/jenkins.io.key | sudo apt-key add -
echo deb https://pkg.jenkins.io/debian binary/ | sudo tee /etc/apt/sources.list.d/jenkins.list

# 安装Jenkins
sudo apt update
sudo apt install -y openjdk-11-jdk jenkins

# 启动Jenkins
sudo systemctl enable jenkins
sudo systemctl start jenkins

# 获取初始密码
sudo cat /var/lib/jenkins/secrets/initialAdminPassword
```

#### 插件安装
访问 http://your-jenkins-server:8080 完成初始化，安装以下插件：
- Subversion Plugin
- Email Extension Plugin
- Pipeline Plugin
- Workspace Cleanup Plugin

### 3.2 Jenkins任务配置

#### 创建代码分析任务
```bash
# 复制Jenkins模块文件
sudo cp -r /opt/cae-llm/cae-llm-source/jenkins-modules/code-analyzer/* \
  /var/lib/jenkins/workspace/code-analysis/

# 设置权限
sudo chown -R jenkins:jenkins /var/lib/jenkins/workspace/code-analysis/
```

在Jenkins中创建新任务：
1. 任务名称: `code-analysis`
2. 类型: Pipeline
3. 参数化构建: 启用
   - `REVISION` (String): SVN修订版本号
   - `REPOSITORY` (String): SVN仓库路径  
   - `AUTHOR` (String): 提交作者
4. Pipeline脚本: 从SCM获取或直接使用 `Jenkinsfile`

#### 配置环境变量
在Jenkins系统配置中添加：
```
LLM_SERVICE_URL=http://your-llm-server:8000
SMTP_SERVER=your-smtp-server.com
```

### 3.3 发行说明生成任务

创建另一个Jenkins任务：
1. 任务名称: `release-notes-generator`
2. 类型: Pipeline
3. 参数化构建:
   - `VERSION`: 版本号
   - `START_REVISION`: 起始版本
   - `END_REVISION`: 结束版本
   - `REPOSITORY`: SVN仓库路径
4. Pipeline脚本: 使用 `release-generator/Jenkinsfile`

## 第四阶段：SVN集成配置

### 4.1 SVN服务器配置

#### 安装SVN钩子
```bash
# 在SVN服务器上执行
cd /opt/cae-llm/cae-llm-source/jenkins-modules/hooks

# 安装钩子脚本
./install_hooks.sh /var/svn/repos/your-project \
  http://your-jenkins:8080 \
  jenkins-user \
  your-jenkins-token

# 验证钩子安装
ls -la /var/svn/repos/your-project/hooks/
```

#### 配置SVN权限
```bash
# 编辑SVN仓库配置
sudo vi /var/svn/repos/your-project/conf/svnserve.conf

# 启用钩子权限
[general]
anon-access = none
auth-access = write
hooks-env = /var/svn/repos/your-project/conf/hooks-env

# 创建钩子环境文件
sudo vi /var/svn/repos/your-project/conf/hooks-env

# 设置环境变量
PATH=/usr/local/bin:/usr/bin:/bin
LANG=en_US.UTF-8
```

### 4.2 测试SVN集成

#### 测试钩子触发
```bash
# 在开发环境进行测试提交
cd /tmp
svn checkout http://your-svn-server/repos/your-project test-checkout
cd test-checkout

# 创建测试文件
echo "test content" > test.txt
svn add test.txt
svn commit -m "test: trigger hook test"

# 检查Jenkins是否被触发
# 查看Jenkins任务构建历史
# 检查邮件是否发送
```

## 第五阶段：客户端工具部署

### 5.1 开发者工作站配置

#### 安装客户端工具
```bash
# 在开发者PC上执行
git clone <project-repo> cae-llm-tools
cd cae-llm-tools/client-tools/svn-commit-helper

# Linux/macOS安装
./install.sh

# Windows安装
install.bat
```

#### 配置客户端
```bash
# 编辑配置文件
vi ~/.cae-llm/config.yaml

# 或使用项目配置
vi client-tools/svn-commit-helper/config.yaml

# 配置LLM服务地址
llm_service:
  base_url: "http://your-llm-server:8000"
  timeout: 30
```

### 5.2 批量部署脚本

创建批量部署脚本 `deploy-clients.sh`:
```bash
#!/bin/bash
# 批量部署客户端工具

SERVERS_FILE="developer-pcs.txt"
TOOL_PACKAGE="cae-llm-client-tools.tar.gz"

# 打包客户端工具
tar -czf $TOOL_PACKAGE client-tools/

# 读取服务器列表并部署
while IFS= read -r server; do
    echo "部署到: $server"
    
    # 上传工具包
    scp $TOOL_PACKAGE user@$server:/tmp/
    
    # 远程安装
    ssh user@$server << 'EOF'
        cd /tmp
        tar -xzf cae-llm-client-tools.tar.gz
        cd client-tools/svn-commit-helper
        ./install.sh
EOF
    
    echo "✅ $server 部署完成"
done < "$SERVERS_FILE"
```

## 第六阶段：监控和维护配置

### 6.1 监控系统配置

#### 服务监控脚本
```bash
# 创建监控脚本
sudo vi /opt/cae-llm/scripts/monitor.sh

#!/bin/bash
# CAE-LLM服务监控脚本

LOG_FILE="/opt/cae-llm/logs/monitor.log"

check_service() {
    local service_name=$1
    local service_url=$2
    
    if curl -s -f "$service_url" > /dev/null; then
        echo "$(date): ✅ $service_name - 正常" >> $LOG_FILE
        return 0
    else
        echo "$(date): ❌ $service_name - 异常" >> $LOG_FILE
        # 发送告警邮件
        echo "服务异常: $service_name" | mail -s "CAE-LLM告警" admin@company.com
        return 1
    fi
}

# 检查各个服务
check_service "LLM服务" "http://localhost:8000/api/v1/health"
check_service "Jenkins" "http://localhost:8080"

# 检查磁盘空间
DISK_USAGE=$(df /opt/cae-llm | tail -1 | awk '{print $5}' | sed 's/%//')
if [ $DISK_USAGE -gt 80 ]; then
    echo "$(date): ⚠️ 磁盘使用率: ${DISK_USAGE}%" >> $LOG_FILE
    echo "磁盘空间不足: ${DISK_USAGE}%" | mail -s "CAE-LLM磁盘告警" admin@company.com
fi

# 设置执行权限并添加到定时任务
chmod +x /opt/cae-llm/scripts/monitor.sh
```

#### 定时任务配置
```bash
# 添加定时监控
crontab -e

# 每5分钟检查服务状态
*/5 * * * * /opt/cae-llm/scripts/monitor.sh

# 每天凌晨2点备份配置
0 2 * * * /opt/cae-llm/scripts/backup.sh
```

### 6.2 日志管理

#### 日志轮转配置
```bash
# 配置logrotate
sudo vi /etc/logrotate.d/cae-llm

/opt/cae-llm/logs/*.log {
    daily
    rotate 30
    compress
    delaycompress
    missingok
    create 644 cae-llm cae-llm
    postrotate
        systemctl reload cae-llm
    endscript
}
```

#### 日志分析脚本
```bash
# 创建日志分析脚本
vi /opt/cae-llm/scripts/log-analysis.sh

#!/bin/bash
# 日志分析和报告脚本

LOG_DIR="/opt/cae-llm/logs"
REPORT_FILE="$LOG_DIR/daily-report.txt"

echo "=== CAE-LLM 日常报告 $(date) ===" > $REPORT_FILE

# 分析LLM服务请求量
echo "## LLM服务统计" >> $REPORT_FILE
grep "POST /api/v1/generate" $LOG_DIR/llm-service.log | wc -l | \
  xargs echo "今日请求总数:" >> $REPORT_FILE

# 分析错误日志
echo "## 错误统计" >> $REPORT_FILE
grep -i error $LOG_DIR/*.log | wc -l | \
  xargs echo "错误日志数:" >> $REPORT_FILE

# 发送报告邮件
mail -s "CAE-LLM日常报告" admin@company.com < $REPORT_FILE
```

## 第七阶段：安全加固

### 7.1 网络安全配置

#### 防火墙规则
```bash
# 配置iptables规则
sudo vi /etc/iptables/rules.v4

# 基本规则
*filter
:INPUT DROP [0:0]
:FORWARD DROP [0:0]
:OUTPUT ACCEPT [0:0]

# 允许本地回环
-A INPUT -i lo -j ACCEPT

# 允许已建立的连接
-A INPUT -m state --state ESTABLISHED,RELATED -j ACCEPT

# 允许SSH (限制源IP)
-A INPUT -p tcp --dport 22 -s 192.168.1.0/24 -j ACCEPT

# 允许LLM服务 (仅内网)
-A INPUT -p tcp --dport 8000 -s 192.168.1.0/24 -j ACCEPT

# 允许Jenkins (仅管理网段)
-A INPUT -p tcp --dport 8080 -s 192.168.1.0/24 -j ACCEPT

COMMIT
```

#### SSL/TLS配置
```bash
# 生成自签名证书 (或使用企业CA证书)
sudo mkdir -p /opt/cae-llm/ssl
sudo openssl req -x509 -nodes -days 365 -newkey rsa:2048 \
  -keyout /opt/cae-llm/ssl/server.key \
  -out /opt/cae-llm/ssl/server.crt

# 配置Nginx反向代理
sudo vi /etc/nginx/sites-available/cae-llm

server {
    listen 443 ssl;
    server_name your-llm-server.company.com;
    
    ssl_certificate /opt/cae-llm/ssl/server.crt;
    ssl_certificate_key /opt/cae-llm/ssl/server.key;
    
    location / {
        proxy_pass http://localhost:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
```

### 7.2 访问控制

#### API密钥配置
```bash
# 生成API密钥
API_KEY=$(openssl rand -hex 32)
echo "API密钥: $API_KEY"

# 配置LLM服务
vi /opt/cae-llm/cae-llm-source/llm-service/config/production.yaml

security:
  api_key: "$API_KEY"
  enabled: true
```

#### 用户权限管理
```bash
# 创建用户组
sudo groupadd cae-llm-users
sudo groupadd cae-llm-admins

# 添加用户到组
sudo usermod -aG cae-llm-users developer1
sudo usermod -aG cae-llm-admins admin1

# 设置目录权限
sudo chown -R root:cae-llm-admins /opt/cae-llm/config
sudo chmod -R 640 /opt/cae-llm/config
```

## 第八阶段：备份和恢复

### 8.1 备份策略

#### 自动备份脚本
```bash
# 创建备份脚本
sudo vi /opt/cae-llm/scripts/backup.sh

#!/bin/bash
# CAE-LLM系统备份脚本

BACKUP_DIR="/opt/cae-llm/backups"
DATE=$(date +%Y%m%d_%H%M%S)
BACKUP_NAME="cae-llm-backup-$DATE"

# 创建备份目录
mkdir -p "$BACKUP_DIR/$BACKUP_NAME"

# 备份配置文件
cp -r /opt/cae-llm/cae-llm-source/*/config "$BACKUP_DIR/$BACKUP_NAME/"

# 备份数据库 (如有)
# mysqldump -u root -p cae_llm > "$BACKUP_DIR/$BACKUP_NAME/database.sql"

# 备份模型文件 (可选，文件较大)
# cp -r /opt/cae-llm/cae-llm-source/llm-service/models "$BACKUP_DIR/$BACKUP_NAME/"

# 打包压缩
cd "$BACKUP_DIR"
tar -czf "$BACKUP_NAME.tar.gz" "$BACKUP_NAME"
rm -rf "$BACKUP_NAME"

# 清理老备份 (保留30天)
find "$BACKUP_DIR" -name "cae-llm-backup-*.tar.gz" -mtime +30 -delete

echo "备份完成: $BACKUP_DIR/$BACKUP_NAME.tar.gz"
```

### 8.2 恢复程序

#### 恢复脚本
```bash
# 创建恢复脚本
sudo vi /opt/cae-llm/scripts/restore.sh

#!/bin/bash
# CAE-LLM系统恢复脚本

if [ $# -ne 1 ]; then
    echo "用法: $0 <backup-file>"
    exit 1
fi

BACKUP_FILE="$1"
TEMP_DIR="/tmp/cae-llm-restore"

# 检查备份文件
if [ ! -f "$BACKUP_FILE" ]; then
    echo "错误: 备份文件不存在: $BACKUP_FILE"
    exit 1
fi

# 停止服务
sudo systemctl stop cae-llm
sudo systemctl stop jenkins

# 解压备份
mkdir -p "$TEMP_DIR"
tar -xzf "$BACKUP_FILE" -C "$TEMP_DIR"

# 恢复配置文件
sudo cp -r "$TEMP_DIR"/*/config/* /opt/cae-llm/cae-llm-source/

# 恢复数据库 (如有)
# mysql -u root -p cae_llm < "$TEMP_DIR/database.sql"

# 重启服务
sudo systemctl start cae-llm
sudo systemctl start jenkins

# 清理临时文件
rm -rf "$TEMP_DIR"

echo "恢复完成"
```

## 验收测试清单

### 功能测试
- [ ] LLM服务健康检查通过
- [ ] 客户端工具能成功生成提交信息
- [ ] SVN提交能触发Jenkins代码分析
- [ ] 邮件通知正常发送
- [ ] 发行说明生成功能正常
- [ ] 关键文件影响分析工作正常

### 性能测试  
- [ ] LLM服务响应时间 < 15秒
- [ ] 并发5用户时成功率 > 90%
- [ ] 系统资源使用率合理

### 安全测试
- [ ] 服务仅在内网可访问
- [ ] API密钥认证生效
- [ ] 敏感信息未泄露
- [ ] 文件权限配置正确

### 稳定性测试
- [ ] 连续运行24小时无异常
- [ ] 服务重启后自动恢复
- [ ] 异常情况下能优雅降级

## 部署检查清单

### 部署前检查
- [ ] 服务器硬件规格满足要求
- [ ] 网络连接和域名解析正常
- [ ] 操作系统和依赖包已安装
- [ ] 防火墙和安全策略已配置

### 部署过程检查  
- [ ] 所有服务组件已正确安装
- [ ] 配置文件已根据环境定制
- [ ] 系统服务已启用并运行
- [ ] 集成测试全部通过

### 部署后检查
- [ ] 监控和告警系统工作正常
- [ ] 备份策略已实施
- [ ] 用户培训已完成
- [ ] 运维文档已交付

## 常见部署问题

### 服务启动失败
**现象**: LLM服务无法启动
**排查**: 
1. 检查Python环境和依赖包
2. 验证配置文件语法
3. 查看systemd日志
4. 检查端口占用情况

### 集成测试失败
**现象**: SVN钩子未触发Jenkins
**排查**:
1. 检查钩子脚本权限
2. 验证Jenkins API连接
3. 查看SVN服务器日志
4. 测试网络连通性

### 性能问题
**现象**: LLM响应时间过长
**排查**:
1. 检查模型大小和硬件配置
2. 监控CPU和内存使用
3. 调整模型参数
4. 考虑启用GPU加速

通过本部署指南，您应该能够成功部署CAE-LLM开发生命周期增强套件。如遇到问题，请参考故障排除部分或联系技术支持团队。