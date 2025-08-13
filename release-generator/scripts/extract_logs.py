#!/usr/bin/env python3
"""
SVN日志提取脚本

从SVN仓库中提取指定版本范围的提交日志
"""

import argparse
import json
import logging
import sys
import xml.etree.ElementTree as ET
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, List, Optional

# Add the parent directory to the path to enable imports
sys.path.append(str(Path(__file__).parent.parent))

from common.utils import run_command


class SVNLogExtractor:
    """SVN日志提取器"""
    
    def __init__(self):
        """初始化"""
        self._setup_logging()
        logger.info("SVN日志提取器初始化完成")
    
    def _setup_logging(self):
        """设置日志"""
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s | %(levelname)s | %(name)s | %(message)s'
        )
        
        global logger
        logger = logging.getLogger(__name__)
    
    def check_svn_available(self) -> bool:
        """检查SVN是否可用"""
        success, _, _ = run_command(['svn', '--version'])
        return success
    
    def extract_logs(
        self,
        repository: str,
        start_revision: str,
        end_revision: str,
        output_format: str = "json"
    ) -> Optional[Dict[str, Any]]:
        """
        提取SVN日志
        
        Args:
            repository: SVN仓库路径
            start_revision: 起始版本号
            end_revision: 结束版本号
            output_format: 输出格式 (json/xml)
            
        Returns:
            提取的日志数据
        """
        logger.info(f"提取SVN日志: {start_revision} -> {end_revision}")
        
        if not self.check_svn_available():
            logger.error("SVN命令不可用")
            return None
        
        try:
            # 构建SVN命令
            cmd = [
                'svn', 'log',
                f'-r{start_revision}:{end_revision}',
                '--verbose',
                '--xml',
                repository
            ]
            
            logger.debug(f"执行命令: {' '.join(cmd)}")
            
            # 执行命令
            success, stdout, stderr = run_command(cmd)
            
            if not success:
                logger.error(f"SVN命令执行失败: {stderr}")
                return None
            
            if not stdout:
                logger.warning("没有获取到日志数据")
                return {"commits": [], "summary": {"total": 0}}
            
            # 解析XML输出
            parsed_data = self._parse_xml_log(stdout)
            
            # 添加元数据
            parsed_data["metadata"] = {
                "repository": repository,
                "start_revision": start_revision,
                "end_revision": end_revision,
                "extraction_time": datetime.now().isoformat(),
                "total_commits": len(parsed_data.get("commits", []))
            }
            
            logger.info(f"成功提取 {parsed_data['metadata']['total_commits']} 个提交记录")
            return parsed_data
            
        except Exception as e:
            logger.error(f"提取SVN日志异常: {str(e)}", exc_info=True)
            return None
    
    def _parse_xml_log(self, xml_content: str) -> Dict[str, Any]:
        """解析SVN XML日志"""
        logger.debug("解析SVN XML日志...")
        
        try:
            root = ET.fromstring(xml_content)
            commits = []
            
            for logentry in root.findall('logentry'):
                commit = {
                    "revision": logentry.get('revision'),
                    "author": self._get_element_text(logentry, 'author'),
                    "date": self._parse_date(self._get_element_text(logentry, 'date')),
                    "message": self._get_element_text(logentry, 'msg'),
                    "paths": []
                }
                
                # 解析变更路径
                paths_elem = logentry.find('paths')
                if paths_elem is not None:
                    for path in paths_elem.findall('path'):
                        path_info = {
                            "action": path.get('action'),
                            "path": path.text or "",
                            "copyfrom_path": path.get('copyfrom-path'),
                            "copyfrom_rev": path.get('copyfrom-rev')
                        }
                        commit["paths"].append(path_info)
                
                commits.append(commit)
            
            # 按版本号排序（降序）
            commits.sort(key=lambda x: int(x["revision"]), reverse=True)
            
            # 生成统计信息
            summary = self._generate_summary(commits)
            
            return {
                "commits": commits,
                "summary": summary
            }
            
        except ET.ParseError as e:
            logger.error(f"XML解析失败: {str(e)}")
            raise
        except Exception as e:
            logger.error(f"日志解析异常: {str(e)}")
            raise
    
    def _get_element_text(self, parent, tag: str) -> str:
        """获取XML元素文本"""
        elem = parent.find(tag)
        return elem.text if elem is not None and elem.text else ""
    
    def _parse_date(self, date_str: str) -> str:
        """解析日期字符串"""
        if not date_str:
            return ""
        
        try:
            # SVN日期格式: 2024-01-01T12:00:00.000000Z
            dt = datetime.fromisoformat(date_str.replace('Z', '+00:00'))
            return dt.strftime('%Y-%m-%d %H:%M:%S')
        except:
            return date_str
    
    def _generate_summary(self, commits: List[Dict[str, Any]]) -> Dict[str, Any]:
        """生成日志统计摘要"""
        if not commits:
            return {"total": 0}
        
        authors = set()
        file_changes = 0
        commit_types = {"feat": 0, "fix": 0, "docs": 0, "style": 0, "refactor": 0, "test": 0, "chore": 0, "other": 0}
        
        for commit in commits:
            authors.add(commit["author"])
            file_changes += len(commit["paths"])
            
            # 简单的提交类型分类
            message = commit["message"].lower()
            if any(word in message for word in ["feat", "feature", "add", "新增", "添加"]):
                commit_types["feat"] += 1
            elif any(word in message for word in ["fix", "bug", "修复", "修正"]):
                commit_types["fix"] += 1
            elif any(word in message for word in ["doc", "文档", "说明"]):
                commit_types["docs"] += 1
            elif any(word in message for word in ["style", "format", "格式"]):
                commit_types["style"] += 1
            elif any(word in message for word in ["refactor", "重构", "优化"]):
                commit_types["refactor"] += 1
            elif any(word in message for word in ["test", "测试"]):
                commit_types["test"] += 1
            elif any(word in message for word in ["chore", "build", "构建"]):
                commit_types["chore"] += 1
            else:
                commit_types["other"] += 1
        
        return {
            "total": len(commits),
            "authors": list(authors),
            "author_count": len(authors),
            "file_changes": file_changes,
            "commit_types": commit_types,
            "date_range": {
                "start": commits[-1]["date"] if commits else "",
                "end": commits[0]["date"] if commits else ""
            }
        }
    
    def save_logs(self, logs_data: Dict[str, Any], output_file: str):
        """保存日志数据"""
        logger.info(f"保存日志数据到: {output_file}")
        
        try:
            output_path = Path(output_file)
            output_path.parent.mkdir(parents=True, exist_ok=True)
            
            with open(output_path, 'w', encoding='utf-8') as f:
                json.dump(logs_data, f, ensure_ascii=False, indent=2)
            
            logger.info("日志数据保存成功")
            
        except Exception as e:
            logger.error(f"保存日志数据失败: {str(e)}")
            raise


def main():
    """主函数"""
    parser = argparse.ArgumentParser(description="SVN日志提取工具")
    
    parser.add_argument(
        '--repository', '-r',
        required=True,
        help='SVN仓库路径'
    )
    
    parser.add_argument(
        '--start-revision', '-s',
        required=True,
        help='起始版本号'
    )
    
    parser.add_argument(
        '--end-revision', '-e',
        required=True,
        help='结束版本号'
    )
    
    parser.add_argument(
        '--output', '-o',
        required=True,
        help='输出文件路径'
    )
    
    parser.add_argument(
        '--format', '-f',
        choices=['json', 'xml'],
        default='json',
        help='输出格式'
    )
    
    parser.add_argument(
        '--verbose', '-v',
        action='store_true',
        help='详细输出'
    )
    
    args = parser.parse_args()
    
    # 设置日志级别
    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)
    
    try:
        # 创建提取器
        extractor = SVNLogExtractor()
        
        # 提取日志
        logs_data = extractor.extract_logs(
            repository=args.repository,
            start_revision=args.start_revision,
            end_revision=args.end_revision,
            output_format=args.format
        )
        
        if logs_data:
            # 保存数据
            extractor.save_logs(logs_data, args.output)
            
            # 输出摘要
            summary = logs_data.get("summary", {})
            print(f"提取完成:")
            print(f"  总提交数: {summary.get('total', 0)}")
            print(f"  参与作者: {summary.get('author_count', 0)}")
            print(f"  文件变更: {summary.get('file_changes', 0)}")
            
            return 0
        else:
            print("日志提取失败")
            return 1
            
    except Exception as e:
        print(f"脚本执行异常: {str(e)}")
        logger.error(f"脚本执行异常: {str(e)}", exc_info=True)
        return 1


if __name__ == "__main__":
    # 设置全局logger
    logger = logging.getLogger(__name__)
    sys.exit(main())