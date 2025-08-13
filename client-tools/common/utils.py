"""
通用工具函数
"""
import subprocess
import sys
import os
from typing import List, Optional, Tuple
import logging

logger = logging.getLogger(__name__)


def run_command(cmd: List[str], cwd: Optional[str] = None) -> Tuple[bool, str, str]:
    """
    执行命令行命令
    
    Args:
        cmd: 命令列表
        cwd: 工作目录
        
    Returns:
        Tuple[bool, str, str]: (成功标志, 标准输出, 错误输出)
    """
    try:
        logger.debug(f"执行命令: {' '.join(cmd)}")
        
        result = subprocess.run(
            cmd,
            cwd=cwd,
            capture_output=True,
            text=True,
            encoding='utf-8',
            timeout=30
        )
        
        success = result.returncode == 0
        stdout = result.stdout.strip()
        stderr = result.stderr.strip()
        
        if success:
            logger.debug(f"命令执行成功: {stdout[:200]}...")
        else:
            logger.error(f"命令执行失败: {stderr}")
        
        return success, stdout, stderr
        
    except subprocess.TimeoutExpired:
        logger.error("命令执行超时")
        return False, "", "命令执行超时"
    except Exception as e:
        logger.error(f"执行命令异常: {str(e)}")
        return False, "", str(e)


def check_svn_available() -> bool:
    """
    检查SVN是否可用
    
    Returns:
        bool: SVN是否可用
    """
    success, _, _ = run_command(['svn', '--version'])
    return success


def get_svn_diff() -> Optional[str]:
    """
    获取SVN工作副本的变更
    
    Returns:
        Optional[str]: diff内容，如果失败返回None
    """
    if not check_svn_available():
        logger.error("SVN命令不可用，请确保已安装SVN客户端")
        return None
    
    success, stdout, stderr = run_command(['svn', 'diff'])
    
    if success:
        if not stdout:
            logger.info("没有检测到代码变更")
            return ""
        return stdout
    else:
        logger.error(f"获取SVN diff失败: {stderr}")
        return None


def get_svn_status() -> Optional[List[str]]:
    """
    获取SVN状态
    
    Returns:
        Optional[List[str]]: 变更文件列表
    """
    if not check_svn_available():
        return None
    
    success, stdout, stderr = run_command(['svn', 'status'])
    
    if success:
        # 解析状态输出
        changed_files = []
        for line in stdout.split('\n'):
            if line.strip():
                # SVN状态格式: "M    filename"
                parts = line.split(None, 1)
                if len(parts) >= 2:
                    changed_files.append(parts[1])
        return changed_files
    else:
        logger.error(f"获取SVN状态失败: {stderr}")
        return None


def confirm_action(message: str, default: bool = True) -> bool:
    """
    用户确认交互
    
    Args:
        message: 确认消息
        default: 默认选择
        
    Returns:
        bool: 用户选择
    """
    suffix = " [Y/n]" if default else " [y/N]"
    
    while True:
        try:
            response = input(f"{message}{suffix}: ").strip().lower()
            
            if not response:
                return default
            
            if response in ['y', 'yes', '是', 'y']:
                return True
            elif response in ['n', 'no', '否', 'n']:
                return False
            else:
                print("请输入 y/yes/是 或 n/no/否")
                
        except KeyboardInterrupt:
            print("\n操作已取消")
            return False


def open_editor(content: str = "") -> Optional[str]:
    """
    打开编辑器编辑内容
    
    Args:
        content: 初始内容
        
    Returns:
        Optional[str]: 编辑后的内容
    """
    import tempfile
    
    try:
        # 创建临时文件
        with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False, encoding='utf-8') as f:
            f.write(content)
            temp_file = f.name
        
        # 获取编辑器命令
        editor = os.environ.get('EDITOR', 'notepad' if sys.platform == 'win32' else 'nano')
        
        # 打开编辑器
        if sys.platform == 'win32':
            subprocess.run([editor, temp_file])
        else:
            subprocess.run([editor, temp_file])
        
        # 读取编辑后的内容
        with open(temp_file, 'r', encoding='utf-8') as f:
            edited_content = f.read()
        
        # 清理临时文件
        os.unlink(temp_file)
        
        return edited_content.strip()
        
    except Exception as e:
        logger.error(f"打开编辑器失败: {str(e)}")
        return None


def format_diff_for_display(diff_content: str, max_lines: int = 50) -> str:
    """
    格式化diff内容用于显示
    
    Args:
        diff_content: diff内容
        max_lines: 最大显示行数
        
    Returns:
        str: 格式化后的内容
    """
    if not diff_content:
        return "没有代码变更"
    
    lines = diff_content.split('\n')
    
    if len(lines) <= max_lines:
        return diff_content
    
    # 截断长diff
    display_lines = lines[:max_lines]
    display_lines.append(f"\n... (省略 {len(lines) - max_lines} 行)")
    
    return '\n'.join(display_lines)