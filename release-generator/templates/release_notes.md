# 发行说明模板

版本号: {{ version }}
发布日期: {{ release_date }}

## 📋 版本概览

本版本包含 {{ total_commits }} 个提交，{{ total_authors }} 位开发者参与贡献。

## 🚀 新功能 (Features)

{% for commit in features %}
- **Rev {{ commit.revision }}**: {{ commit.message }} ({{ commit.author }})
{% endfor %}

## 🐛 错误修复 (Bug Fixes)

{% for commit in fixes %}
- **Rev {{ commit.revision }}**: {{ commit.message }} ({{ commit.author }})
{% endfor %}

## ⚡ 性能优化 (Performance)

{% for commit in performance %}
- **Rev {{ commit.revision }}**: {{ commit.message }} ({{ commit.author }})
{% endfor %}

## 🔧 改进优化 (Improvements)

{% for commit in improvements %}
- **Rev {{ commit.revision }}**: {{ commit.message }} ({{ commit.author }})
{% endfor %}

## 📝 文档更新 (Documentation)

{% for commit in docs %}
- **Rev {{ commit.revision }}**: {{ commit.message }} ({{ commit.author }})
{% endfor %}

## 🧪 测试相关 (Testing)

{% for commit in tests %}
- **Rev {{ commit.revision }}**: {{ commit.message }} ({{ commit.author }})
{% endfor %}

## 🔨 其他变更 (Others)

{% for commit in others %}
- **Rev {{ commit.revision }}**: {{ commit.message }} ({{ commit.author }})
{% endfor %}

## 👥 贡献者

感谢以下开发者对本版本的贡献：

{% for author in authors %}
- {{ author }}
{% endfor %}

## 📊 统计信息

- **总提交数**: {{ total_commits }}
- **文件变更**: {{ file_changes }}
- **参与开发**: {{ total_authors }} 人
- **版本范围**: Rev {{ start_revision }} - Rev {{ end_revision }}

---

*本发行说明由 CAE-LLM 开发生命周期增强套件自动生成*