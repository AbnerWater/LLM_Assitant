"""
Prompt模板管理
"""
from typing import Dict, Optional
from pathlib import Path
from jinja2 import Template
import logging

logger = logging.getLogger(__name__)


class PromptManager:
    """Prompt模板管理器"""
    
    def __init__(self):
        self.prompts_dir = Path(__file__).parent.parent.parent / "prompts"
        self.templates: Dict[str, str] = {}
        self._load_templates()
    
    def _load_templates(self):
        """加载所有提示词模板"""
        try:
            # 代码审查模板
            code_review_path = self.prompts_dir / "code_review.txt"
            if code_review_path.exists():
                with open(code_review_path, 'r', encoding='utf-8') as f:
                    self.templates["code_review"] = f.read()
            else:
                self.templates["code_review"] = self._get_default_code_review_template()
            
            # 提交信息模板
            commit_msg_path = self.prompts_dir / "commit_message.txt"
            if commit_msg_path.exists():
                with open(commit_msg_path, 'r', encoding='utf-8') as f:
                    self.templates["commit_message"] = f.read()
            else:
                self.templates["commit_message"] = self._get_default_commit_message_template()
            
            # 发行说明模板
            release_notes_path = self.prompts_dir / "release_notes.txt"
            if release_notes_path.exists():
                with open(release_notes_path, 'r', encoding='utf-8') as f:
                    self.templates["release_notes"] = f.read()
            else:
                self.templates["release_notes"] = self._get_default_release_notes_template()
            
            logger.info(f"已加载 {len(self.templates)} 个提示词模板")
            
        except Exception as e:
            logger.error(f"加载提示词模板失败: {str(e)}")
            # 使用默认模板
            self._load_default_templates()
    
    def _load_default_templates(self):
        """加载默认模板"""
        self.templates = {
            "code_review": self._get_default_code_review_template(),
            "commit_message": self._get_default_commit_message_template(),
            "release_notes": self._get_default_release_notes_template()
        }
    
    def _get_default_code_review_template(self) -> str:
        """默认代码审查模板"""
        return """你是一个专业的代码审查专家。请仔细分析以下代码变更，并提供详细的审查意见。

代码变更内容:
{{ content }}

请从以下几个方面进行分析:
1. 代码质量和规范
2. 潜在的bug和问题
3. 性能考虑
4. 安全性问题
5. 可维护性和可读性
6. 改进建议

请用中文回复，格式清晰，条理分明。"""
    
    def _get_default_commit_message_template(self) -> str:
        """默认提交信息模板"""
        return """请根据以下代码变更生成一条符合Conventional Commits规范的提交信息。

代码变更内容:
{{ content }}

格式要求:
<type>(<scope>): <description>

类型选择:
- feat: 新功能
- fix: 错误修复
- docs: 文档更新
- style: 代码格式调整
- refactor: 代码重构
- test: 测试相关
- chore: 构建或维护相关

请分析代码变更，生成简洁准确的提交信息，只返回提交信息本身，不要其他说明。"""
    
    def _get_default_release_notes_template(self) -> str:
        """默认发行说明模板"""
        return """请根据以下提交日志生成发行说明。

提交日志:
{{ content }}

请按以下格式组织内容:

## 新功能 (Features)
- 列出所有新增功能

## 错误修复 (Bug Fixes)
- 列出所有错误修复

## 改进优化 (Improvements)
- 列出性能优化和改进

## 其他变更 (Others)
- 列出其他类型的变更

请用中文编写，语言简洁专业，便于用户理解。"""
    
    def get_template(self, task_type: str) -> str:
        """
        获取指定任务类型的模板
        
        Args:
            task_type: 任务类型
            
        Returns:
            str: 模板内容
        """
        return self.templates.get(task_type, "")
    
    def build_prompt(self, task_type: str, content: str) -> str:
        """
        构建完整的prompt
        
        Args:
            task_type: 任务类型
            content: 用户输入内容
            
        Returns:
            str: 完整的prompt
        """
        template_str = self.get_template(task_type)
        if not template_str:
            return content
        
        try:
            template = Template(template_str)
            return template.render(content=content)
        except Exception as e:
            logger.error(f"构建prompt失败: {str(e)}")
            return content
    
    def post_process(self, result: str, task_type: str) -> str:
        """
        后处理生成结果
        
        Args:
            result: 生成的原始结果
            task_type: 任务类型
            
        Returns:
            str: 处理后的结果
        """
        if task_type == "commit_message":
            # 提交信息后处理：提取第一行，移除多余空白
            lines = result.strip().split('\n')
            if lines:
                commit_msg = lines[0].strip()
                # 移除可能的引号
                if commit_msg.startswith('"') and commit_msg.endswith('"'):
                    commit_msg = commit_msg[1:-1]
                if commit_msg.startswith("'") and commit_msg.endswith("'"):
                    commit_msg = commit_msg[1:-1]
                return commit_msg
        
        return result.strip()


# 全局prompt管理器实例
prompt_manager = PromptManager()