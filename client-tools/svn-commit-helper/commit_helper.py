#!/usr/bin/env python3
"""
SVN智能提交助手

使用LLM自动生成符合规范的提交信息
"""

import sys
import os
import argparse
import logging
import yaml
from pathlib import Path
from typing import Optional, Dict, Any

# 添加common模块到路径
sys.path.append(str(Path(__file__).parent.parent))

from common.api_client import LLMAPIClient
from common.utils import (
    get_svn_diff, 
    get_svn_status, 
    confirm_action, 
    open_editor,
    format_diff_for_display,
    run_command
)


class CommitHelper:
    """SVN提交助手"""
    
    def __init__(self, config_path: Optional[str] = None):
        """初始化"""
        self.config = self._load_config(config_path)
        self._setup_logging()
        
        # 初始化API客户端
        llm_config = self.config.get('llm_service', {})
        self.api_client = LLMAPIClient(
            base_url=llm_config.get('base_url', 'http://localhost:8000'),
            timeout=llm_config.get('timeout', 30)
        )
        
        logger.info("SVN智能提交助手已启动")
    
    def _load_config(self, config_path: Optional[str]) -> Dict[str, Any]:
        """加载配置文件"""
        if config_path is None:
            config_path = Path(__file__).parent / "config.yaml"
        
        try:
            with open(config_path, 'r', encoding='utf-8') as f:
                return yaml.safe_load(f)
        except Exception as e:
            print(f"警告: 无法加载配置文件 {config_path}: {e}")
            print("使用默认配置")
            return self._get_default_config()
    
    def _get_default_config(self) -> Dict[str, Any]:
        """获取默认配置"""
        return {
            'llm_service': {
                'base_url': 'http://localhost:8000',
                'timeout': 30
            },
            'commit_message': {
                'temperature': 0.5,
                'max_tokens': 200,
                'show_detailed_diff': False,
                'max_diff_lines': 50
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
            format=log_config.get('format', '%(asctime)s | %(levelname)s | %(message)s')
        )
        
        global logger
        logger = logging.getLogger(__name__)
    
    def check_prerequisites(self) -> bool:
        """检查前置条件"""
        print("检查系统环境...")
        
        # 检查SVN
        if not get_svn_status():
            print("❌ SVN不可用或当前目录不是SVN工作副本")
            return False
        print("✅ SVN环境正常")
        
        # 检查LLM服务
        if not self.api_client.health_check():
            print("❌ LLM推理服务不可用")
            print(f"   请确保服务运行在: {self.api_client.base_url}")
            return False
        print("✅ LLM推理服务正常")
        
        return True
    
    def get_changes(self) -> Optional[str]:
        """获取代码变更"""
        print("获取代码变更...")
        
        # 获取SVN状态
        changed_files = get_svn_status()
        if not changed_files:
            print("没有检测到代码变更")
            return None
        
        print(f"发现 {len(changed_files)} 个变更文件:")
        for file in changed_files[:10]:  # 最多显示10个文件
            print(f"  - {file}")
        if len(changed_files) > 10:
            print(f"  ... 还有 {len(changed_files) - 10} 个文件")
        
        # 获取diff
        diff_content = get_svn_diff()
        if diff_content is None:
            print("❌ 获取代码变更失败")
            return None
        
        if not diff_content:
            print("没有具体的代码变更内容")
            return None
        
        return diff_content
    
    def generate_commit_message(self, diff_content: str) -> Optional[str]:
        """生成提交信息"""
        print("正在生成提交信息...")
        
        try:
            # 准备生成配置
            commit_config = self.config.get('commit_message', {})
            generation_config = {
                'temperature': commit_config.get('temperature', 0.5),
                'max_tokens': commit_config.get('max_tokens', 200)
            }
            
            # 调用LLM生成
            commit_message = self.api_client.generate_text(
                prompt=diff_content,
                task_type="commit_message",
                config=generation_config
            )
            
            if commit_message:
                print("✅ 提交信息生成成功")
                return commit_message.strip()
            else:
                print("❌ 生成的提交信息为空")
                return None
                
        except Exception as e:
            print(f"❌ 生成提交信息失败: {str(e)}")
            logger.error(f"生成提交信息异常: {str(e)}")
            return None
    
    def show_diff_preview(self, diff_content: str):
        """显示diff预览"""
        commit_config = self.config.get('commit_message', {})
        
        if commit_config.get('show_detailed_diff', False):
            print("\n代码变更详情:")
            print("-" * 60)
            print(format_diff_for_display(
                diff_content, 
                commit_config.get('max_diff_lines', 50)
            ))
            print("-" * 60)
    
    def interactive_commit(self, commit_message: str, diff_content: str) -> bool:
        """交互式提交流程"""
        print(f"\n生成的提交信息:")
        print(f"🔹 {commit_message}")
        
        # 显示diff预览(如果配置启用)
        self.show_diff_preview(diff_content)
        
        print("\n请选择操作:")
        print("  [A] Accept  - 接受并提交")
        print("  [E] Edit    - 编辑提交信息")
        print("  [R] Retry   - 重新生成")
        print("  [C] Cancel  - 取消操作")
        
        while True:
            try:
                choice = input("\n请输入选择 [A/E/R/C]: ").strip().upper()
                
                if choice in ['A', 'ACCEPT', '']:
                    return self._do_commit(commit_message)
                
                elif choice in ['E', 'EDIT']:
                    edited_message = open_editor(commit_message)
                    if edited_message and edited_message != commit_message:
                        return self._do_commit(edited_message)
                    else:
                        print("提交信息未修改")
                        continue
                
                elif choice in ['R', 'RETRY']:
                    print("重新生成提交信息...")
                    new_message = self.generate_commit_message(diff_content)
                    if new_message:
                        commit_message = new_message
                        print(f"\n新的提交信息:")
                        print(f"🔹 {commit_message}")
                        continue
                    else:
                        print("重新生成失败，请手动输入或取消")
                        continue
                
                elif choice in ['C', 'CANCEL']:
                    print("操作已取消")
                    return False
                
                else:
                    print("无效选择，请重新输入")
                    continue
                    
            except KeyboardInterrupt:
                print("\n\n操作已取消")
                return False
    
    def _do_commit(self, commit_message: str) -> bool:
        """执行提交"""
        print(f"\n正在提交: {commit_message}")
        
        success, stdout, stderr = run_command(['svn', 'commit', '-m', commit_message])
        
        if success:
            print("✅ 提交成功!")
            if stdout:
                print(f"输出: {stdout}")
            return True
        else:
            print(f"❌ 提交失败: {stderr}")
            return False
    
    def run(self, show_diff: bool = False) -> int:
        """运行主流程"""
        try:
            print("🚀 SVN智能提交助手")
            print("=" * 50)
            
            # 检查前置条件
            if not self.check_prerequisites():
                return 1
            
            # 获取代码变更
            diff_content = self.get_changes()
            if not diff_content:
                print("没有需要提交的变更")
                return 0
            
            # 生成提交信息
            commit_message = self.generate_commit_message(diff_content)
            if not commit_message:
                print("无法生成提交信息，请手动提交")
                return 1
            
            # 交互式提交
            if self.interactive_commit(commit_message, diff_content):
                return 0
            else:
                return 1
                
        except KeyboardInterrupt:
            print("\n\n操作被用户中断")
            return 1
        except Exception as e:
            print(f"\n❌ 程序异常: {str(e)}")
            logger.error(f"程序异常: {str(e)}", exc_info=True)
            return 1


def main():
    """主函数"""
    parser = argparse.ArgumentParser(
        description="SVN智能提交助手 - 使用AI生成提交信息",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例用法:
  %(prog)s                     # 基本使用
  %(prog)s --config custom.yaml # 使用自定义配置
  %(prog)s --show-diff         # 显示详细diff
  %(prog)s --version           # 显示版本信息

注意事项:
  - 确保当前目录是SVN工作副本
  - 确保LLM推理服务已启动
  - 提交前请仔细检查生成的提交信息
        """
    )
    
    parser.add_argument(
        '--config', '-c',
        help='配置文件路径',
        type=str
    )
    
    parser.add_argument(
        '--show-diff',
        help='显示详细的代码变更',
        action='store_true'
    )
    
    parser.add_argument(
        '--version', '-v',
        action='version',
        version='SVN提交助手 v1.0.0'
    )
    
    args = parser.parse_args()
    
    # 创建并运行助手
    helper = CommitHelper(config_path=args.config)
    
    # 如果指定了显示diff，临时修改配置
    if args.show_diff:
        helper.config['commit_message']['show_detailed_diff'] = True
    
    return helper.run()


if __name__ == "__main__":
    # 设置全局logger
    logger = logging.getLogger(__name__)
    sys.exit(main())