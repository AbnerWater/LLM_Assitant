#!/usr/bin/env python3
"""
CAE-LLM 单元测试套件

测试各个组件的核心功能
"""

import unittest
import sys
import os
import tempfile
import json
import yaml
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock

# 添加项目路径
project_root = Path(__file__).parent.parent
sys.path.append(str(project_root / "llm-service"))
sys.path.append(str(project_root / "client-tools" / "common"))
sys.path.append(str(project_root / "jenkins-modules" / "code-analyzer" / "scripts"))
sys.path.append(str(project_root / "release-generator" / "scripts"))


class TestLLMService(unittest.TestCase):
    """测试LLM推理服务"""
    
    def setUp(self):
        """设置测试环境"""
        from app.core.config import Settings
        from app.utils.prompts import PromptManager
        
        self.settings = Settings()
        self.prompt_manager = PromptManager()
    
    def test_config_loading(self):
        """测试配置加载"""
        self.assertIsNotNone(self.settings)
        self.assertIsInstance(self.settings.model.name, str)
        self.assertGreater(self.settings.model.max_length, 0)
    
    def test_prompt_manager(self):
        """测试Prompt管理器"""
        # 测试获取模板
        template = self.prompt_manager.get_template("code_review")
        self.assertIsInstance(template, str)
        self.assertIn("代码", template)
        
        # 测试构建Prompt
        prompt = self.prompt_manager.build_prompt("commit_message", "test content")
        self.assertIn("test content", prompt)
    
    def test_prompt_post_processing(self):
        """测试Prompt后处理"""
        # 测试提交信息后处理
        result = self.prompt_manager.post_process('"feat: add new feature"', "commit_message")
        self.assertEqual(result, "feat: add new feature")
        
        # 测试多行处理
        result = self.prompt_manager.post_process("feat: add feature\n\nmore details", "commit_message")
        self.assertEqual(result, "feat: add feature")


class TestClientTools(unittest.TestCase):
    """测试客户端工具"""
    
    def setUp(self):
        """设置测试环境"""
        from api_client import LLMAPIClient
        from utils import run_command, confirm_action, format_diff_for_display
        
        self.api_client = LLMAPIClient("http://localhost:8000")
        self.run_command = run_command
        self.confirm_action = confirm_action
        self.format_diff_for_display = format_diff_for_display
    
    def test_api_client_init(self):
        """测试API客户端初始化"""
        self.assertEqual(self.api_client.base_url, "http://localhost:8000")
        self.assertEqual(self.api_client.timeout, 30)
    
    @patch('utils.subprocess.run')
    def test_run_command(self, mock_run):
        """测试命令执行"""
        # 模拟成功执行
        mock_run.return_value = Mock(
            returncode=0,
            stdout="success output",
            stderr=""
        )
        
        success, stdout, stderr = self.run_command(['echo', 'test'])
        self.assertTrue(success)
        self.assertEqual(stdout, "success output")
    
    def test_format_diff_display(self):
        """测试diff格式化显示"""
        long_diff = "\n".join([f"line {i}" for i in range(100)])
        formatted = self.format_diff_for_display(long_diff, max_lines=10)
        
        lines = formatted.split('\n')
        self.assertLessEqual(len(lines), 12)  # 10 + 省略提示
    
    @patch('builtins.input', return_value='y')
    def test_confirm_action(self, mock_input):
        """测试用户确认"""
        result = self.confirm_action("Test message")
        self.assertTrue(result)


class TestJenkinsModules(unittest.TestCase):
    """测试Jenkins模块"""
    
    def setUp(self):
        """设置测试环境"""
        # 创建临时配置文件
        self.temp_config = tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False)
        config_data = {
            'llm_service': {
                'base_url': 'http://localhost:8000',
                'timeout': 30
            },
            'analysis': {
                'max_diff_size': 50000,
                'min_diff_size': 10
            },
            'critical_files': {
                'patterns': ['src/core/*.h', 'include/*.hpp'],
                'directories': ['src/core', 'include']
            }
        }
        yaml.dump(config_data, self.temp_config)
        self.temp_config.close()
        
        self.config_file = self.temp_config.name
    
    def tearDown(self):
        """清理测试环境"""
        os.unlink(self.config_file)
    
    def test_code_analyzer_init(self):
        """测试代码分析器初始化"""
        from analyze_code import CodeAnalyzer
        
        analyzer = CodeAnalyzer(self.config_file)
        self.assertIsNotNone(analyzer.config)
        self.assertEqual(analyzer.llm_url, 'http://localhost:8000')
    
    def test_critical_files_check(self):
        """测试关键文件检查"""
        from check_critical_files import check_critical_files, is_critical_file
        
        # 测试文件模式匹配
        self.assertTrue(is_critical_file("src/core/main.h", ["src/core/*.h"], []))
        self.assertFalse(is_critical_file("src/utils/helper.cpp", ["src/core/*.h"], []))
        
        # 测试目录匹配
        self.assertTrue(is_critical_file("src/core/subdir/file.cpp", [], ["src/core"]))
        
        # 测试完整检查流程
        files_content = "M    src/core/main.h\nM    src/utils/helper.cpp"
        with open(self.config_file, encoding='utf-8') as f:
            config = yaml.safe_load(f)
        
        result = check_critical_files(files_content, config)
        self.assertTrue(result)  # 应该检测到关键文件
    
    def test_email_template_rendering(self):
        """测试邮件模板渲染"""
        template_content = """
        <html>
        <body>
            <h1>Rev {{ revision }}</h1>
            <p>Author: {{ author }}</p>
            <p>Status: {{ status_text }}</p>
        </body>
        </html>
        """
        
        from jinja2 import Template
        template = Template(template_content)
        
        result = template.render(
            revision="123",
            author="test_user",
            status_text="success"
        )
        
        self.assertIn("Rev 123", result)
        self.assertIn("test_user", result)
        self.assertIn("success", result)


class TestReleaseGenerator(unittest.TestCase):
    """测试发行说明生成器"""
    
    def setUp(self):
        """设置测试环境"""
        # 创建测试SVN日志数据
        self.test_logs = {
            "commits": [
                {
                    "revision": "123",
                    "author": "alice",
                    "date": "2024-01-01 10:00:00",
                    "message": "feat: add new user management feature",
                    "paths": [{"action": "M", "path": "src/user.cpp"}]
                },
                {
                    "revision": "122",
                    "author": "bob",
                    "date": "2024-01-01 09:00:00", 
                    "message": "fix: resolve memory leak issue",
                    "paths": [{"action": "M", "path": "src/memory.cpp"}]
                },
                {
                    "revision": "121",
                    "author": "charlie",
                    "date": "2024-01-01 08:00:00",
                    "message": "docs: update API documentation",
                    "paths": [{"action": "M", "path": "docs/api.md"}]
                }
            ],
            "summary": {
                "total": 3,
                "authors": ["alice", "bob", "charlie"],
                "author_count": 3,
                "file_changes": 3
            }
        }
        
        # 创建临时日志文件
        self.temp_logs_file = tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False)
        json.dump(self.test_logs, self.temp_logs_file)
        self.temp_logs_file.close()
    
    def tearDown(self):
        """清理测试环境"""
        os.unlink(self.temp_logs_file.name)
    
    def test_release_notes_generator_init(self):
        """测试发行说明生成器初始化"""
        from generate_notes import ReleaseNotesGenerator
        
        generator = ReleaseNotesGenerator()
        self.assertIsNotNone(generator.config)
        self.assertIn('commit_classification', generator.config)
    
    def test_commit_classification(self):
        """测试提交分类"""
        from generate_notes import ReleaseNotesGenerator
        
        generator = ReleaseNotesGenerator()
        classified = generator.classify_commits(self.test_logs["commits"])
        
        # 检查分类结果
        self.assertEqual(len(classified["feat"]), 1)
        self.assertEqual(len(classified["fix"]), 1)
        self.assertEqual(len(classified["docs"]), 1)
        
        # 检查具体分类
        self.assertEqual(classified["feat"][0]["revision"], "123")
        self.assertEqual(classified["fix"][0]["revision"], "122")
        self.assertEqual(classified["docs"][0]["revision"], "121")
    
    def test_fallback_notes_generation(self):
        """测试备用发行说明生成"""
        from generate_notes import ReleaseNotesGenerator
        
        generator = ReleaseNotesGenerator()
        
        # 加载测试数据
        logs_data = generator.load_svn_logs(self.temp_logs_file.name)
        self.assertIsNotNone(logs_data)
        
        # 分类提交
        classified = generator.classify_commits(logs_data["commits"])
        
        # 生成备用发行说明
        notes = generator.generate_fallback_notes(
            logs_data, classified, "v1.0.0", "2024-01-01"
        )
        
        # 验证生成结果
        self.assertIn("v1.0.0", notes)
        self.assertIn("2024-01-01", notes)
        self.assertIn("新功能", notes)
        self.assertIn("错误修复", notes)
        self.assertIn("文档更新", notes)
        self.assertIn("alice", notes)
    
    def test_svn_log_extraction(self):
        """测试SVN日志提取"""
        from extract_logs import SVNLogExtractor
        
        extractor = SVNLogExtractor()
        
        # 测试XML解析
        xml_content = '''<?xml version="1.0" encoding="UTF-8"?>
        <log>
        <logentry revision="123">
            <author>test</author>
            <date>2024-01-01T10:00:00.000000Z</date>
            <msg>test commit</msg>
            <paths>
                <path action="M">src/test.cpp</path>
            </paths>
        </logentry>
        </log>'''
        
        parsed = extractor._parse_xml_log(xml_content)
        
        self.assertEqual(len(parsed["commits"]), 1)
        self.assertEqual(parsed["commits"][0]["revision"], "123")
        self.assertEqual(parsed["commits"][0]["author"], "test")
        self.assertEqual(parsed["commits"][0]["message"], "test commit")


class TestSystemIntegration(unittest.TestCase):
    """测试系统集成"""
    
    def test_config_consistency(self):
        """测试配置文件一致性"""
        # 检查所有配置文件都包含LLM服务配置
        config_files = [
            project_root / "llm-service" / "config" / "default.yaml",
            project_root / "client-tools" / "svn-commit-helper" / "config.yaml",
            project_root / "jenkins-modules" / "code-analyzer" / "config" / "analysis_config.yaml"
        ]
        
        for config_file in config_files:
            if config_file.exists():
                with open(config_file, encoding='utf-8') as f:
                    config = yaml.safe_load(f)
                
                # 检查是否包含LLM服务配置
                if 'llm_service' in config:
                    self.assertIn('base_url', config['llm_service'])
    
    def test_api_compatibility(self):
        """测试API兼容性"""
        # 模拟API响应格式
        mock_response = {
            "status": "success",
            "response": "generated text",
            "task_type": "commit_message",
            "metadata": {"prompt_length": 100}
        }
        
        # 验证响应格式符合客户端期望
        self.assertIn("status", mock_response)
        self.assertIn("response", mock_response)
        self.assertEqual(mock_response["status"], "success")
    
    def test_file_structure(self):
        """测试文件结构完整性"""
        # 检查关键文件是否存在
        required_files = [
            "llm-service/app/main.py",
            "llm-service/requirements.txt",
            "client-tools/svn-commit-helper/commit_helper.py",
            "jenkins-modules/code-analyzer/Jenkinsfile",
            "release-generator/scripts/generate_notes.py"
        ]
        
        for file_path in required_files:
            full_path = project_root / file_path
            self.assertTrue(full_path.exists(), f"Missing required file: {file_path}")


def run_tests():
    """运行所有测试"""
    # 创建测试套件
    test_suite = unittest.TestSuite()
    
    # 添加测试类
    test_classes = [
        TestLLMService,
        TestClientTools,
        TestJenkinsModules,
        TestReleaseGenerator,
        TestSystemIntegration
    ]
    
    for test_class in test_classes:
        tests = unittest.TestLoader().loadTestsFromTestCase(test_class)
        test_suite.addTests(tests)
    
    # 运行测试
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(test_suite)
    
    # 返回测试结果
    return result.wasSuccessful()


if __name__ == "__main__":
    print("=== CAE-LLM 单元测试套件 ===")
    print()
    
    success = run_tests()
    
    if success:
        print("\n[SUCCESS] 所有单元测试通过！")
        sys.exit(0)
    else:
        print("\n[FAILED] 部分单元测试失败！")
        sys.exit(1)