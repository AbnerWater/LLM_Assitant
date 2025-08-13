#!/usr/bin/env python3
"""
关键文件检查脚本

检查变更是否涉及关键文件，决定是否需要影响分析
"""

import argparse
import logging
import sys
import yaml
from typing import List, Dict, Any


def load_config(config_file: str) -> Dict[str, Any]:
    """加载配置文件"""
    try:
        with open(config_file, 'r', encoding='utf-8') as f:
            return yaml.safe_load(f)
    except Exception as e:
        print(f"警告: 无法加载配置文件 {config_file}: {e}")
        return get_default_config()


def get_default_config() -> Dict[str, Any]:
    """获取默认配置"""
    return {
        'critical_files': {
            'patterns': [
                'src/core/*.h',
                'src/core/*.hpp',
                'include/*.h',
                'include/*.hpp',
                'lib/*.so',
                'lib/*.dll',
                'config/*.ini',
                'config/*.xml',
                'Makefile',
                'CMakeLists.txt',
                '*.cmake'
            ],
            'directories': [
                'src/core',
                'include',
                'external'
            ]
        }
    }


def parse_changed_files(files_content: str) -> List[str]:
    """解析变更文件列表"""
    files = []
    
    for line in files_content.split('\n'):
        line = line.strip()
        if not line:
            continue
        
        # SVN status格式: "M    path/to/file"
        # 提取文件路径
        parts = line.split(None, 1)
        if len(parts) >= 2:
            files.append(parts[1])
    
    return files


def is_critical_file(file_path: str, patterns: List[str], directories: List[str]) -> bool:
    """检查文件是否为关键文件"""
    import fnmatch
    
    # 检查文件名模式
    for pattern in patterns:
        if fnmatch.fnmatch(file_path, pattern):
            return True
    
    # 检查目录
    for directory in directories:
        if file_path.startswith(directory + '/') or file_path.startswith(directory + '\\'):
            return True
    
    return False


def check_critical_files(files_content: str, config: Dict[str, Any]) -> bool:
    """检查是否有关键文件变更"""
    # 解析变更文件
    changed_files = parse_changed_files(files_content)
    
    if not changed_files:
        logging.info("没有变更文件")
        return False
    
    # 获取关键文件配置
    critical_config = config.get('critical_files', {})
    patterns = critical_config.get('patterns', [])
    directories = critical_config.get('directories', [])
    
    if not patterns and not directories:
        logging.info("没有配置关键文件模式")
        return False
    
    # 检查每个文件
    critical_files_found = []
    
    for file_path in changed_files:
        if is_critical_file(file_path, patterns, directories):
            critical_files_found.append(file_path)
    
    if critical_files_found:
        logging.info(f"发现 {len(critical_files_found)} 个关键文件变更:")
        for f in critical_files_found:
            logging.info(f"  - {f}")
        return True
    else:
        logging.info("没有关键文件变更")
        return False


def main():
    """主函数"""
    parser = argparse.ArgumentParser(description="检查关键文件变更")
    
    parser.add_argument(
        '--files',
        required=True,
        help='变更文件列表内容'
    )
    
    parser.add_argument(
        '--config',
        required=True,
        help='配置文件路径'
    )
    
    parser.add_argument(
        '--verbose', '-v',
        action='store_true',
        help='详细输出'
    )
    
    args = parser.parse_args()
    
    # 设置日志
    log_level = logging.DEBUG if args.verbose else logging.INFO
    logging.basicConfig(
        level=log_level,
        format='%(asctime)s | %(levelname)s | %(message)s'
    )
    
    try:
        # 加载配置
        config = load_config(args.config)
        
        # 检查关键文件
        has_critical_files = check_critical_files(args.files, config)
        
        if has_critical_files:
            print("检测到关键文件变更")
            return 0  # 需要影响分析
        else:
            print("未检测到关键文件变更")
            return 1  # 不需要影响分析
            
    except Exception as e:
        logging.error(f"检查失败: {str(e)}")
        print(f"检查失败: {str(e)}")
        return 2  # 错误


if __name__ == "__main__":
    sys.exit(main())