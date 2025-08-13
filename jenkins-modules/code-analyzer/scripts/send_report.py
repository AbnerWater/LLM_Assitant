#!/usr/bin/env python3
"""
邮件报告发送脚本

负责生成HTML报告并通过邮件发送
"""

import argparse
import json
import logging
import smtplib
import sys
import yaml
from datetime import datetime
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from jinja2 import Template
from pathlib import Path
from typing import Dict, Any, List, Optional


class ReportSender:
    """报告发送器"""
    
    def __init__(self, config_file: str):
        """初始化"""
        self.config = self._load_config(config_file)
        self._setup_logging()
        
        # 邮件配置
        email_config = self.config.get('email', {})
        self.smtp_server = email_config.get('smtp_server', 'localhost')
        self.smtp_port = email_config.get('smtp_port', 587)
        self.smtp_user = email_config.get('smtp_user', '')
        self.smtp_password = email_config.get('smtp_password', '')
        self.use_tls = email_config.get('use_tls', True)
        self.from_email = email_config.get('from_email', 'noreply@company.com')
        
        logger.info("报告发送器初始化完成")
    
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
            'email': {
                'smtp_server': 'localhost',
                'smtp_port': 587,
                'smtp_user': '',
                'smtp_password': '',
                'use_tls': True,
                'from_email': 'noreply@company.com',
                'recipients': {
                    'code_review': ['dev-team@company.com'],
                    'service_error': ['admin@company.com'],
                    'pipeline_failure': ['devops@company.com']
                }
            },
            'templates': {
                'base_path': 'templates'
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
    
    def load_analysis_result(self, workspace_dir: str) -> Optional[Dict[str, Any]]:
        """加载分析结果"""
        result_file = Path(workspace_dir) / "analysis_result.json"
        
        if not result_file.exists():
            logger.warning(f"分析结果文件不存在: {result_file}")
            return None
        
        try:
            with open(result_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            logger.error(f"读取分析结果失败: {str(e)}")
            return None
    
    def load_impact_analysis(self, workspace_dir: str) -> Optional[str]:
        """加载影响分析结果"""
        impact_file = Path(workspace_dir) / "impact_analysis.txt"
        
        if not impact_file.exists():
            return None
        
        try:
            with open(impact_file, 'r', encoding='utf-8') as f:
                return f.read().strip()
        except Exception as e:
            logger.error(f"读取影响分析失败: {str(e)}")
            return None
    
    def get_email_template(self, template_name: str = "email_template.html") -> str:
        """获取邮件模板"""
        template_config = self.config.get('templates', {})
        template_dir = Path(template_config.get('base_path', 'templates'))
        template_file = template_dir / template_name
        
        try:
            with open(template_file, 'r', encoding='utf-8') as f:
                return f.read()
        except Exception as e:
            logger.error(f"读取邮件模板失败: {str(e)}")
            # 返回简单的默认模板
            return self._get_simple_template()
    
    def _get_simple_template(self) -> str:
        """获取简单的默认模板"""
        return """
        <html>
        <body>
            <h2>代码审查报告 - Rev {{ revision }}</h2>
            <p><strong>作者:</strong> {{ author }}</p>
            <p><strong>时间:</strong> {{ timestamp }}</p>
            <p><strong>状态:</strong> {{ status_text }}</p>
            
            {% if analysis_content %}
            <h3>代码审查内容</h3>
            <pre>{{ analysis_content }}</pre>
            {% endif %}
            
            {% if error_message %}
            <h3>错误信息</h3>
            <p style="color: red;">{{ error_message }}</p>
            {% endif %}
        </body>
        </html>
        """
    
    def render_html_report(
        self,
        analysis_result: Dict[str, Any],
        impact_analysis: Optional[str] = None,
        jenkins_build_url: Optional[str] = None
    ) -> str:
        """渲染HTML报告"""
        logger.info("渲染HTML报告...")
        
        try:
            # 获取模板
            template_content = self.get_email_template()
            template = Template(template_content)
            
            # 准备模板数据
            template_data = {
                'revision': analysis_result.get('revision', 'Unknown'),
                'author': analysis_result.get('author', 'Unknown'),
                'timestamp': self._format_timestamp(analysis_result.get('timestamp', '')),
                'status': analysis_result.get('status', 'unknown'),
                'status_text': self._get_status_text(analysis_result.get('status', 'unknown')),
                'jenkins_build_url': jenkins_build_url,
                'error_message': analysis_result.get('error'),
                'impact_analysis': impact_analysis,
                'has_critical_files': impact_analysis is not None
            }
            
            # 分析内容数据
            analysis = analysis_result.get('analysis', {})
            template_data.update({
                'analysis_content': analysis.get('review_content', ''),
                'files_count': analysis.get('files_changed', 0),
                'diff_size': analysis.get('diff_size', 0),
                'changed_files': self._parse_changed_files(analysis_result)
            })
            
            # 渲染模板
            html_content = template.render(**template_data)
            logger.info("HTML报告渲染完成")
            return html_content
            
        except Exception as e:
            logger.error(f"渲染HTML报告失败: {str(e)}")
            return f"<html><body><h1>报告生成失败</h1><p>{str(e)}</p></body></html>"
    
    def _format_timestamp(self, timestamp: str) -> str:
        """格式化时间戳"""
        if not timestamp:
            return datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        
        try:
            dt = datetime.fromisoformat(timestamp.replace('Z', '+00:00'))
            return dt.strftime('%Y-%m-%d %H:%M:%S')
        except:
            return timestamp
    
    def _get_status_text(self, status: str) -> str:
        """获取状态文本"""
        status_map = {
            'success': '✅ 分析完成',
            'error': '❌ 分析失败',
            'skipped': '⏭️ 已跳过',
            'warning': '⚠️ 有警告'
        }
        return status_map.get(status, f'❓ {status}')
    
    def _parse_changed_files(self, analysis_result: Dict[str, Any]) -> List[str]:
        """解析变更文件列表"""
        # 这里可以从workspace读取文件列表，暂时返回空列表
        return []
    
    def get_recipients(self, report_type: str, author: str) -> List[str]:
        """获取收件人列表"""
        email_config = self.config.get('email', {})
        recipients_config = email_config.get('recipients', {})
        
        # 基础收件人列表
        base_recipients = recipients_config.get(report_type, [])
        
        # 添加作者（如果是代码审查）
        if report_type == 'code_review' and author:
            author_email = f"{author}@company.com"  # 根据实际情况调整
            if author_email not in base_recipients:
                base_recipients.append(author_email)
        
        return base_recipients
    
    def send_email(
        self,
        recipients: List[str],
        subject: str,
        html_content: str
    ) -> bool:
        """发送邮件"""
        logger.info(f"发送邮件给: {', '.join(recipients)}")
        
        try:
            # 创建邮件
            msg = MIMEMultipart('alternative')
            msg['From'] = self.from_email
            msg['To'] = ', '.join(recipients)
            msg['Subject'] = subject
            
            # 添加HTML内容
            html_part = MIMEText(html_content, 'html', 'utf-8')
            msg.attach(html_part)
            
            # 连接SMTP服务器
            server = smtplib.SMTP(self.smtp_server, self.smtp_port)
            
            if self.use_tls:
                server.starttls()
            
            if self.smtp_user and self.smtp_password:
                server.login(self.smtp_user, self.smtp_password)
            
            # 发送邮件
            text = msg.as_string()
            server.sendmail(self.from_email, recipients, text)
            server.quit()
            
            logger.info("邮件发送成功")
            return True
            
        except Exception as e:
            logger.error(f"邮件发送失败: {str(e)}")
            return False
    
    def send_code_review_report(
        self,
        revision: str,
        author: str,
        workspace_dir: str,
        jenkins_build_url: Optional[str] = None
    ) -> bool:
        """发送代码审查报告"""
        logger.info(f"发送代码审查报告，版本: {revision}")
        
        # 加载分析结果
        analysis_result = self.load_analysis_result(workspace_dir)
        if not analysis_result:
            logger.error("无法加载分析结果")
            return False
        
        # 加载影响分析
        impact_analysis = self.load_impact_analysis(workspace_dir)
        
        # 渲染HTML报告
        html_content = self.render_html_report(
            analysis_result,
            impact_analysis,
            jenkins_build_url
        )
        
        # 获取收件人
        recipients = self.get_recipients('code_review', author)
        if not recipients:
            logger.warning("没有配置收件人")
            return False
        
        # 生成邮件主题
        status = analysis_result.get('status', 'unknown')
        if status == 'success':
            subject = f"✅ 代码审查报告 - Rev {revision} - {author}"
        elif status == 'error':
            subject = f"❌ 代码审查失败 - Rev {revision} - {author}"
        else:
            subject = f"📋 代码审查报告 - Rev {revision} - {author}"
        
        # 发送邮件
        return self.send_email(recipients, subject, html_content)
    
    def send_error_notification(
        self,
        report_type: str,
        revision: str,
        author: str,
        error_message: str,
        build_url: Optional[str] = None
    ) -> bool:
        """发送错误通知"""
        logger.info(f"发送错误通知，类型: {report_type}")
        
        # 获取收件人
        recipients = self.get_recipients(report_type, author)
        if not recipients:
            logger.warning("没有配置收件人")
            return False
        
        # 简单的错误邮件内容
        html_content = f"""
        <html>
        <body>
            <h2>系统通知 - {report_type}</h2>
            <p><strong>SVN版本:</strong> {revision}</p>
            <p><strong>作者:</strong> {author}</p>
            <p><strong>时间:</strong> {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
            <p><strong>错误信息:</strong></p>
            <pre style="background: #f5f5f5; padding: 10px; border-radius: 4px;">{error_message}</pre>
            {f'<p><a href="{build_url}">查看构建日志</a></p>' if build_url else ''}
        </body>
        </html>
        """
        
        # 生成邮件主题
        subject = f"🚨 系统通知 - {report_type} - Rev {revision}"
        
        # 发送邮件
        return self.send_email(recipients, subject, html_content)


def main():
    """主函数"""
    parser = argparse.ArgumentParser(description="邮件报告发送脚本")
    
    parser.add_argument(
        '--type', '-t',
        required=True,
        choices=['code_review', 'service_error', 'pipeline_failure', 'pipeline_warning'],
        help='报告类型'
    )
    
    parser.add_argument(
        '--revision', '-r',
        required=True,
        help='SVN修订版本号'
    )
    
    parser.add_argument(
        '--author', '-a',
        required=True,
        help='提交作者'
    )
    
    parser.add_argument(
        '--workspace', '-w',
        help='工作空间目录'
    )
    
    parser.add_argument(
        '--config', '-c',
        required=True,
        help='配置文件路径'
    )
    
    parser.add_argument(
        '--error',
        help='错误信息'
    )
    
    parser.add_argument(
        '--build_url',
        help='Jenkins构建URL'
    )
    
    args = parser.parse_args()
    
    try:
        # 创建发送器
        sender = ReportSender(args.config)
        
        success = False
        
        if args.type == 'code_review':
            if not args.workspace:
                print("代码审查报告需要指定workspace参数")
                return 1
            
            success = sender.send_code_review_report(
                revision=args.revision,
                author=args.author,
                workspace_dir=args.workspace,
                jenkins_build_url=args.build_url
            )
        else:
            # 错误通知
            error_message = args.error or "未指定错误信息"
            success = sender.send_error_notification(
                report_type=args.type,
                revision=args.revision,
                author=args.author,
                error_message=error_message,
                build_url=args.build_url
            )
        
        if success:
            print("邮件发送成功")
            return 0
        else:
            print("邮件发送失败")
            return 1
            
    except Exception as e:
        print(f"脚本执行异常: {str(e)}")
        logger.error(f"脚本执行异常: {str(e)}", exc_info=True)
        return 1


if __name__ == "__main__":
    # 设置全局logger
    logger = logging.getLogger(__name__)
    sys.exit(main())