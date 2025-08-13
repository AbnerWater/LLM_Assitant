#!/usr/bin/env python3
"""
发行说明生成脚本

基于SVN日志和LLM生成发行说明
"""

import argparse
import json
import logging
import sys
import yaml
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, List, Optional

import requests


class ReleaseNotesGenerator:
    """发行说明生成器"""
    
    def __init__(self, config_file: Optional[str] = None):
        """初始化"""
        self.config = self._load_config(config_file)
        self._setup_logging()
        
        # LLM服务配置
        llm_config = self.config.get('llm_service', {})
        self.llm_url = llm_config.get('base_url', 'http://localhost:8000')
        self.llm_timeout = llm_config.get('timeout', 30)
        
        logger.info("发行说明生成器初始化完成")
    
    def _load_config(self, config_file: Optional[str]) -> Dict[str, Any]:
        """加载配置文件"""
        if config_file and Path(config_file).exists():
            try:
                with open(config_file, 'r', encoding='utf-8') as f:
                    return yaml.safe_load(f)
            except Exception as e:
                print(f"警告: 无法加载配置文件 {config_file}: {e}")
        
        return self._get_default_config()
    
    def _get_default_config(self) -> Dict[str, Any]:
        """获取默认配置"""
        return {
            'llm_service': {
                'base_url': 'http://localhost:8000',
                'timeout': 30
            },
            'release_notes': {
                'template': 'default',
                'max_commits': 100,
                'group_by_type': True,
                'include_authors': True,
                'include_file_stats': True
            },
            'commit_classification': {
                'feat': ['feat', 'feature', 'add', '新增', '添加', '功能'],
                'fix': ['fix', 'bug', '修复', '修正', '解决'],
                'docs': ['doc', 'docs', '文档', '说明'],
                'style': ['style', 'format', '格式', '样式'],
                'refactor': ['refactor', '重构', '优化', 'optimize'],
                'test': ['test', '测试', 'spec'],
                'chore': ['chore', 'build', '构建', '配置', 'config']
            }
        }
    
    def _setup_logging(self):
        """设置日志"""
        log_config = self.config.get('logging', {})
        level = getattr(logging, log_config.get('level', 'INFO'))
        
        logging.basicConfig(
            level=level,
            format='%(asctime)s | %(levelname)s | %(name)s | %(message)s'
        )
        
        global logger
        logger = logging.getLogger(__name__)
    
    def load_svn_logs(self, logs_file: str) -> Optional[Dict[str, Any]]:
        """加载SVN日志数据"""
        logger.info(f"加载SVN日志: {logs_file}")
        
        try:
            with open(logs_file, 'r', encoding='utf-8') as f:
                logs_data = json.load(f)
            
            commits = logs_data.get("commits", [])
            logger.info(f"加载了 {len(commits)} 个提交记录")
            
            return logs_data
            
        except Exception as e:
            logger.error(f"加载SVN日志失败: {str(e)}")
            return None
    
    def classify_commits(self, commits: List[Dict[str, Any]]) -> Dict[str, List[Dict[str, Any]]]:
        """分类提交记录"""
        logger.info("分类提交记录...")
        
        classification_rules = self.config.get('commit_classification', {})
        classified = {
            'feat': [],
            'fix': [],
            'docs': [],
            'style': [],
            'refactor': [],
            'test': [],
            'chore': [],
            'other': []
        }
        
        for commit in commits:
            message = commit.get("message", "").lower()
            classified_type = 'other'
            
            # 按优先级匹配分类
            for commit_type, keywords in classification_rules.items():
                if any(keyword in message for keyword in keywords):
                    classified_type = commit_type
                    break
            
            classified[classified_type].append(commit)
        
        # 记录分类统计
        for commit_type, commit_list in classified.items():
            if commit_list:
                logger.info(f"{commit_type}: {len(commit_list)} 个提交")
        
        return classified
    
    def prepare_llm_prompt(
        self,
        logs_data: Dict[str, Any],
        classified_commits: Dict[str, List[Dict[str, Any]]],
        version: str,
        release_date: Optional[str] = None
    ) -> str:
        """准备LLM生成提示"""
        logger.info("准备LLM生成提示...")
        
        # 格式化提交信息
        formatted_commits = []
        
        for commit_type, commits in classified_commits.items():
            if not commits:
                continue
            
            type_name_map = {
                'feat': '新功能',
                'fix': '错误修复',
                'docs': '文档更新',
                'style': '代码格式',
                'refactor': '代码重构',
                'test': '测试相关',
                'chore': '构建维护',
                'other': '其他变更'
            }
            
            formatted_commits.append(f"\n## {type_name_map.get(commit_type, commit_type.upper())}")
            
            for commit in commits[:20]:  # 每类最多显示20个
                revision = commit.get("revision", "")
                author = commit.get("author", "")
                message = commit.get("message", "").strip()
                date = commit.get("date", "")
                
                # 清理提交信息
                clean_message = self._clean_commit_message(message)
                
                formatted_commits.append(f"- Rev {revision} ({author}, {date[:10]}): {clean_message}")
        
        # 生成统计信息
        summary = logs_data.get("summary", {})
        total_commits = summary.get("total", 0)
        authors = summary.get("authors", [])
        file_changes = summary.get("file_changes", 0)
        
        # 构建完整提示
        release_date = release_date or datetime.now().strftime('%Y-%m-%d')
        
        prompt = f"""请根据以下提交日志生成发行说明。

版本信息：
- 版本号: {version}
- 发布日期: {release_date}
- 提交总数: {total_commits}
- 参与开发: {len(authors)} 人
- 文件变更: {file_changes} 次

提交记录按类型分类：
{chr(10).join(formatted_commits)}

请按以下格式生成发行说明：

# {version} 发行说明

*发布日期: {release_date}*

## 📋 版本概览

简要描述本版本的主要变更和亮点。

## 🚀 新功能 (Features)

列出新增的功能特性，重点说明用户价值。

## 🐛 错误修复 (Bug Fixes)  

列出修复的问题，说明影响和解决方案。

## ⚡ 性能优化 (Performance)

列出性能改进和优化项目。

## 🔧 改进优化 (Improvements)

列出代码重构和架构改进。

## 📝 文档更新 (Documentation)

列出文档相关的更新。

## 🧪 测试相关 (Testing)

列出测试相关的变更。

## 🔨 其他变更 (Others)

列出其他类型的变更。

## 👥 贡献者

感谢本版本的所有贡献者: {', '.join(authors[:10])}{'...' if len(authors) > 10 else ''}

## 📊 统计信息

- 总提交数: {total_commits}
- 文件变更: {file_changes}
- 参与开发: {len(authors)} 人

要求：
1. 语言简洁专业，面向用户
2. 突出重要功能和修复
3. 按重要性排序
4. 忽略纯技术细节
5. 保持积极正面的语调
6. 使用中文编写"""

        return prompt
    
    def _clean_commit_message(self, message: str) -> str:
        """清理提交信息"""
        # 移除多余空白
        message = ' '.join(message.split())
        
        # 截断长消息
        if len(message) > 100:
            message = message[:97] + "..."
        
        return message
    
    def call_llm_generation(self, prompt: str) -> Optional[str]:
        """调用LLM生成发行说明"""
        logger.info("调用LLM生成发行说明...")
        
        try:
            url = f"{self.llm_url}/api/v1/generate"
            
            payload = {
                "prompt": prompt,
                "task_type": "release_notes",
                "config": {
                    "temperature": 0.6,
                    "max_tokens": 4096
                }
            }
            
            logger.debug(f"请求LLM API: {url}")
            
            response = requests.post(
                url,
                json=payload,
                timeout=self.llm_timeout,
                headers={"Content-Type": "application/json"}
            )
            
            response.raise_for_status()
            result = response.json()
            
            if result.get("status") == "success":
                release_notes = result.get("response", "")
                logger.info(f"LLM生成完成，返回内容长度: {len(release_notes)}")
                return release_notes
            else:
                logger.error(f"LLM生成返回错误: {result}")
                return None
                
        except requests.exceptions.RequestException as e:
            logger.error(f"LLM API请求失败: {str(e)}")
            return None
        except Exception as e:
            logger.error(f"LLM生成异常: {str(e)}")
            return None
    
    def generate_fallback_notes(
        self,
        logs_data: Dict[str, Any],
        classified_commits: Dict[str, List[Dict[str, Any]]],
        version: str,
        release_date: Optional[str] = None
    ) -> str:
        """生成备用发行说明（当LLM不可用时）"""
        logger.info("生成备用发行说明...")
        
        release_date = release_date or datetime.now().strftime('%Y-%m-%d')
        summary = logs_data.get("summary", {})
        
        notes = f"""# {version} 发行说明

*发布日期: {release_date}*

## 📋 版本概览

本版本包含 {summary.get('total', 0)} 个提交，涉及 {summary.get('file_changes', 0)} 次文件变更。

"""
        
        # 添加各类型变更
        type_names = {
            'feat': '🚀 新功能',
            'fix': '🐛 错误修复',
            'docs': '📝 文档更新',
            'style': '🎨 代码格式',
            'refactor': '🔧 代码重构',
            'test': '🧪 测试相关',
            'chore': '🔨 构建维护',
            'other': '📦 其他变更'
        }
        
        for commit_type, commits in classified_commits.items():
            if not commits:
                continue
            
            notes += f"## {type_names.get(commit_type, commit_type.upper())}\n\n"
            
            for commit in commits[:10]:  # 每类最多显示10个
                revision = commit.get("revision", "")
                message = commit.get("message", "").strip()
                clean_message = self._clean_commit_message(message)
                notes += f"- Rev {revision}: {clean_message}\n"
            
            if len(commits) > 10:
                notes += f"- ... 还有 {len(commits) - 10} 个变更\n"
            
            notes += "\n"
        
        # 添加贡献者信息
        authors = summary.get("authors", [])
        if authors:
            notes += "## 👥 贡献者\n\n"
            notes += f"感谢本版本的所有贡献者: {', '.join(authors)}\n\n"
        
        # 添加统计信息
        notes += "## 📊 统计信息\n\n"
        notes += f"- 总提交数: {summary.get('total', 0)}\n"
        notes += f"- 文件变更: {summary.get('file_changes', 0)}\n"
        notes += f"- 参与开发: {len(authors)} 人\n"
        
        return notes
    
    def generate_release_notes(
        self,
        logs_file: str,
        version: str,
        release_date: Optional[str] = None,
        use_llm: bool = True
    ) -> Optional[str]:
        """生成发行说明"""
        logger.info(f"生成发行说明，版本: {version}")
        
        # 加载SVN日志
        logs_data = self.load_svn_logs(logs_file)
        if not logs_data:
            logger.error("无法加载SVN日志数据")
            return None
        
        commits = logs_data.get("commits", [])
        if not commits:
            logger.warning("没有提交记录")
            return "# 发行说明\n\n本版本没有代码变更。"
        
        # 分类提交
        classified_commits = self.classify_commits(commits)
        
        release_notes = None
        
        if use_llm:
            # 尝试使用LLM生成
            prompt = self.prepare_llm_prompt(logs_data, classified_commits, version, release_date)
            release_notes = self.call_llm_generation(prompt)
        
        if not release_notes:
            # 使用备用方案
            logger.info("使用备用方案生成发行说明")
            release_notes = self.generate_fallback_notes(
                logs_data, classified_commits, version, release_date
            )
        
        return release_notes
    
    def save_release_notes(self, notes: str, output_file: str):
        """保存发行说明"""
        logger.info(f"保存发行说明到: {output_file}")
        
        try:
            output_path = Path(output_file)
            output_path.parent.mkdir(parents=True, exist_ok=True)
            
            with open(output_path, 'w', encoding='utf-8') as f:
                f.write(notes)
            
            logger.info("发行说明保存成功")
            
        except Exception as e:
            logger.error(f"保存发行说明失败: {str(e)}")
            raise


def main():
    """主函数"""
    parser = argparse.ArgumentParser(description="发行说明生成工具")
    
    parser.add_argument(
        '--logs-file', '-l',
        required=True,
        help='SVN日志文件路径'
    )
    
    parser.add_argument(
        '--version', '-v',
        required=True,
        help='版本号'
    )
    
    parser.add_argument(
        '--output', '-o',
        required=True,
        help='输出文件路径'
    )
    
    parser.add_argument(
        '--release-date', '-d',
        help='发布日期 (YYYY-MM-DD)'
    )
    
    parser.add_argument(
        '--config', '-c',
        help='配置文件路径'
    )
    
    parser.add_argument(
        '--no-llm',
        action='store_true',
        help='不使用LLM，直接生成简单版本'
    )
    
    parser.add_argument(
        '--verbose',
        action='store_true',
        help='详细输出'
    )
    
    args = parser.parse_args()
    
    # 设置日志级别
    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)
    
    try:
        # 创建生成器
        generator = ReleaseNotesGenerator(config_file=args.config)
        
        # 生成发行说明
        release_notes = generator.generate_release_notes(
            logs_file=args.logs_file,
            version=args.version,
            release_date=args.release_date,
            use_llm=not args.no_llm
        )
        
        if release_notes:
            # 保存发行说明
            generator.save_release_notes(release_notes, args.output)
            
            print(f"发行说明生成成功: {args.output}")
            print(f"版本: {args.version}")
            print(f"长度: {len(release_notes)} 字符")
            
            return 0
        else:
            print("发行说明生成失败")
            return 1
            
    except Exception as e:
        print(f"脚本执行异常: {str(e)}")
        logger.error(f"脚本执行异常: {str(e)}", exc_info=True)
        return 1


if __name__ == "__main__":
    # 设置全局logger
    logger = logging.getLogger(__name__)
    sys.exit(main())