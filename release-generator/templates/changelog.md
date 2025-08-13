# 变更日志模板

# 变更日志

本文档记录了项目的所有重要变更。

格式遵循 [Keep a Changelog](https://keepachangelog.com/zh-CN/1.0.0/) 规范，
版本号遵循 [语义化版本](https://semver.org/lang/zh-CN/) 规范。

## [{{ version }}] - {{ release_date }}

### 🚀 新增 (Added)

{% for commit in added %}
- {{ commit.message }} ([{{ commit.revision }}]({{ repo_url }}/{{ commit.revision }}))
{% endfor %}

### 🔄 变更 (Changed)

{% for commit in changed %}
- {{ commit.message }} ([{{ commit.revision }}]({{ repo_url }}/{{ commit.revision }}))
{% endfor %}

### 🗑️ 移除 (Removed)

{% for commit in removed %}
- {{ commit.message }} ([{{ commit.revision }}]({{ repo_url }}/{{ commit.revision }}))
{% endfor %}

### 🐛 修复 (Fixed)

{% for commit in fixed %}
- {{ commit.message }} ([{{ commit.revision }}]({{ repo_url }}/{{ commit.revision }}))
{% endfor %}

### 🔒 安全性 (Security)

{% for commit in security %}
- {{ commit.message }} ([{{ commit.revision }}]({{ repo_url }}/{{ commit.revision }}))
{% endfor %}

### 📝 文档 (Documentation)

{% for commit in docs %}
- {{ commit.message }} ([{{ commit.revision }}]({{ repo_url }}/{{ commit.revision }}))
{% endfor %}

### 🧪 测试 (Testing)

{% for commit in tests %}
- {{ commit.message }} ([{{ commit.revision }}]({{ repo_url }}/{{ commit.revision }}))
{% endfor %}

### 🔧 构建 (Build)

{% for commit in build %}
- {{ commit.message }} ([{{ commit.revision }}]({{ repo_url }}/{{ commit.revision }}))
{% endfor %}

---

**完整变更**: [{{ start_revision }}...{{ end_revision }}]({{ repo_url }}/compare/{{ start_revision }}...{{ end_revision }})

**贡献者**: {% for author in authors %}@{{ author }}{% if not loop.last %}, {% endif %}{% endfor %}

---

*本变更日志由 CAE-LLM 开发生命周期增强套件自动生成*