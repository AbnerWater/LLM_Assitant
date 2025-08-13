#!/usr/bin/env python3
"""
Jenkins代码分析脚本

负责调用LLM进行代码审查分析
"""

import argparse
import json
import logging
import os
import sys
import yaml
from pathlib import Path
from typing import Dict, Any, Optional

import requests


class CodeAnalyzer:
    """代码分析器"""
    
    def __init__(self, config_file: str):
        """初始化"""
        self.config = self._load_config(config_file)
        self._setup_logging()
        
        # LLM服务配置
        llm_config = self.config.get('llm_service', {})
        self.llm_url = llm_config.get('base_url', 'http://localhost:8000')
        self.llm_timeout = llm_config.get('timeout', 30)
        
        logger.info("代码分析器初始化完成")
    
    def _load_config(self, config_file: str) -> Dict[str, Any]:
        """加载配置文件"""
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
            'analysis': {
                'max_diff_size': 50000,  # 最大diff大小(字符)
                'min_diff_size': 10,     # 最小diff大小
                'skip_file_patterns': [
                    '*.log', '*.tmp', '*.bak',
                    '*.jpg', '*.png', '*.gif',
                    '*.exe', '*.dll', '*.so'
                ]
            },
            'logging': {
                'level': 'INFO'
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
    
    def load_changes(self, workspace_dir: str) -> Dict[str, str]:
        """加载变更信息"""
        logger.info("加载代码变更信息...")
        
        changes = {}
        
        # 加载diff内容
        diff_file = Path(workspace_dir) / "changes.diff"
        if diff_file.exists():
            changes['diff'] = diff_file.read_text(encoding='utf-8')
        else:
            logger.warning("未找到diff文件")
            changes['diff'] = ""
        
        # 加载变更文件列表
        files_file = Path(workspace_dir) / "changed_files.txt"
        if files_file.exists():
            changes['files'] = files_file.read_text(encoding='utf-8')
        else:
            logger.warning("未找到变更文件列表")
            changes['files'] = ""
        
        # 加载提交日志
        log_file = Path(workspace_dir) / "commit_log.txt"
        if log_file.exists():
            changes['commit_log'] = log_file.read_text(encoding='utf-8')
        else:
            logger.warning("未找到提交日志")
            changes['commit_log'] = ""
        
        logger.info(f"变更信息加载完成，diff大小: {len(changes['diff'])} 字符")
        return changes
    
    def should_skip_analysis(self, changes: Dict[str, str]) -> bool:
        """检查是否应该跳过分析"""
        analysis_config = self.config.get('analysis', {})
        
        diff_content = changes.get('diff', '')
        
        # 检查diff大小
        max_size = analysis_config.get('max_diff_size', 50000)
        min_size = analysis_config.get('min_diff_size', 10)
        
        if len(diff_content) > max_size:
            logger.warning(f"Diff过大({len(diff_content)} > {max_size})，跳过分析")
            return True
        
        if len(diff_content) < min_size:
            logger.info(f"Diff过小({len(diff_content)} < {min_size})，跳过分析")
            return True
        
        # 检查文件类型
        files_content = changes.get('files', '')
        skip_patterns = analysis_config.get('skip_file_patterns', [])
        
        if files_content and skip_patterns:
            # 简单的文件过滤检查
            for pattern in skip_patterns:
                if pattern.replace('*', '') in files_content:
                    logger.info(f"包含跳过文件类型 {pattern}，检查是否全部为此类型")
                    # 这里可以添加更精确的检查逻辑
        
        return False
    
    def call_llm_analysis(self, diff_content: str) -> Optional[str]:
        """调用LLM进行代码分析"""
        logger.info("调用LLM进行代码分析...")
        
        try:
            url = f"{self.llm_url}/api/v1/generate"
            
            payload = {
                "prompt": diff_content,
                "task_type": "code_review",
                "config": {
                    "temperature": 0.3,
                    "max_tokens": 2048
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
                review_text = result.get("response", "")
                logger.info(f"LLM分析完成，返回内容长度: {len(review_text)}")
                return review_text
            else:
                logger.error(f"LLM分析返回错误: {result}")
                return None
                
        except requests.exceptions.RequestException as e:
            logger.error(f"LLM API请求失败: {str(e)}")
            return None
        except Exception as e:
            logger.error(f"LLM分析异常: {str(e)}")
            return None
    
    def analyze_code(
        self,
        revision: str,
        repository: str,
        author: str,
        workspace_dir: str
    ) -> Dict[str, Any]:
        """执行代码分析"""
        logger.info(f"开始分析代码，版本: {revision}, 作者: {author}")
        
        result = {
            "revision": revision,
            "repository": repository,
            "author": author,
            "timestamp": "",
            "status": "success",
            "analysis": {},
            "error": None
        }
        
        try:
            # 添加时间戳
            from datetime import datetime
            result["timestamp"] = datetime.now().isoformat()
            
            # 加载变更信息
            changes = self.load_changes(workspace_dir)
            
            # 检查是否跳过分析
            if self.should_skip_analysis(changes):
                result["status"] = "skipped"
                result["analysis"]["summary"] = "根据配置规则跳过分析"
                logger.info("根据配置规则跳过代码分析")
                return result
            
            # 执行LLM分析
            diff_content = changes.get('diff', '')
            if not diff_content:
                result["status"] = "error"
                result["error"] = "没有代码变更内容"
                logger.error("没有代码变更内容可供分析")
                return result
            
            # 调用LLM
            analysis_text = self.call_llm_analysis(diff_content)
            
            if analysis_text:
                result["analysis"] = {
                    "summary": "代码审查已完成",
                    "review_content": analysis_text,
                    "files_changed": len(changes.get('files', '').split('\n')),
                    "diff_size": len(diff_content)
                }
                logger.info("代码分析成功完成")
            else:
                result["status"] = "error"
                result["error"] = "LLM分析失败"
                logger.error("LLM代码分析失败")
                
        except Exception as e:
            result["status"] = "error"
            result["error"] = str(e)
            logger.error(f"代码分析异常: {str(e)}", exc_info=True)
        
        return result
    
    def save_result(self, result: Dict[str, Any], output_file: str):
        """保存分析结果"""
        logger.info(f"保存分析结果到: {output_file}")
        
        try:
            with open(output_file, 'w', encoding='utf-8') as f:
                json.dump(result, f, ensure_ascii=False, indent=2)
            
            logger.info("分析结果保存成功")
            
        except Exception as e:
            logger.error(f"保存分析结果失败: {str(e)}")
            raise


def main():
    """主函数"""
    parser = argparse.ArgumentParser(description="Jenkins代码分析脚本")
    
    parser.add_argument(
        '--revision', '-r',
        required=True,
        help='SVN修订版本号'
    )
    
    parser.add_argument(
        '--repository',
        required=True,
        help='SVN仓库路径'
    )
    
    parser.add_argument(
        '--author', '-a',
        required=True,
        help='提交作者'
    )
    
    parser.add_argument(
        '--workspace', '-w',
        required=True,
        help='工作空间目录'
    )
    
    parser.add_argument(
        '--config', '-c',
        required=True,
        help='配置文件路径'
    )
    
    parser.add_argument(
        '--output', '-o',
        help='输出结果文件路径',
        default=None
    )
    
    args = parser.parse_args()
    
    # 设置输出文件路径
    if not args.output:
        args.output = os.path.join(args.workspace, "analysis_result.json")
    
    try:
        # 创建分析器
        analyzer = CodeAnalyzer(args.config)
        
        # 执行分析
        result = analyzer.analyze_code(
            revision=args.revision,
            repository=args.repository,
            author=args.author,
            workspace_dir=args.workspace
        )
        
        # 保存结果
        analyzer.save_result(result, args.output)
        
        # 返回状态码
        if result["status"] == "success":
            print("代码分析成功完成")
            return 0
        elif result["status"] == "skipped":
            print("代码分析已跳过")
            return 0
        else:
            print(f"代码分析失败: {result.get('error', '未知错误')}")
            return 1
            
    except Exception as e:
        print(f"脚本执行异常: {str(e)}")
        logger.error(f"脚本执行异常: {str(e)}", exc_info=True)
        return 1


if __name__ == "__main__":
    # 设置全局logger
    logger = logging.getLogger(__name__)
    sys.exit(main())