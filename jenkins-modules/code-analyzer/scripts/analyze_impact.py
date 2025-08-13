#!/usr/bin/env python3
"""
影响分析脚本

对关键文件变更进行影响分析
"""

import argparse
import json
import logging
import sys
import yaml
from pathlib import Path
from typing import Dict, Any, List, Optional

import requests


class ImpactAnalyzer:
    """影响分析器"""
    
    def __init__(self, config_file: str):
        """初始化"""
        self.config = self._load_config(config_file)
        self._setup_logging()
        
        # LLM服务配置
        llm_config = self.config.get('llm_service', {})
        self.llm_url = llm_config.get('base_url', 'http://localhost:8000')
        self.llm_timeout = llm_config.get('timeout', 30)
        
        logger.info("影响分析器初始化完成")
    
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
            'impact_analysis': {
                'dependency_map': {
                    'src/core/*.h': [
                        'src/modules/*',
                        'src/plugins/*',
                        'test/*'
                    ],
                    'include/*.h': [
                        'src/*',
                        'examples/*',
                        'test/*'
                    ],
                    'lib/*.so': [
                        'src/*',
                        'applications/*'
                    ]
                },
                'risk_levels': {
                    'high': ['src/core/*', 'include/*'],
                    'medium': ['src/modules/*', 'lib/*'],
                    'low': ['test/*', 'docs/*']
                }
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
    
    def load_changed_files(self, workspace_dir: str) -> List[str]:
        """加载变更文件列表"""
        files_file = Path(workspace_dir) / "changed_files.txt"
        
        if not files_file.exists():
            logger.warning("未找到变更文件列表")
            return []
        
        try:
            content = files_file.read_text(encoding='utf-8')
            files = []
            
            for line in content.split('\n'):
                line = line.strip()
                if not line:
                    continue
                
                # SVN格式: "M    path/to/file"
                parts = line.split(None, 1)
                if len(parts) >= 2:
                    files.append(parts[1])
            
            logger.info(f"加载了 {len(files)} 个变更文件")
            return files
            
        except Exception as e:
            logger.error(f"加载变更文件失败: {str(e)}")
            return []
    
    def categorize_files_by_risk(self, files: List[str]) -> Dict[str, List[str]]:
        """按风险级别分类文件"""
        risk_config = self.config.get('impact_analysis', {}).get('risk_levels', {})
        
        categorized = {
            'high': [],
            'medium': [],
            'low': [],
            'unknown': []
        }
        
        import fnmatch
        
        for file_path in files:
            matched = False
            
            for risk_level, patterns in risk_config.items():
                for pattern in patterns:
                    if fnmatch.fnmatch(file_path, pattern):
                        categorized[risk_level].append(file_path)
                        matched = True
                        break
                if matched:
                    break
            
            if not matched:
                categorized['unknown'].append(file_path)
        
        return categorized
    
    def find_affected_components(self, files: List[str]) -> List[str]:
        """查找受影响的组件"""
        dependency_map = self.config.get('impact_analysis', {}).get('dependency_map', {})
        
        affected = set()
        import fnmatch
        
        for file_path in files:
            for pattern, dependencies in dependency_map.items():
                if fnmatch.fnmatch(file_path, pattern):
                    affected.update(dependencies)
        
        return list(affected)
    
    def generate_impact_prompt(
        self,
        changed_files: List[str],
        risk_categorized: Dict[str, List[str]],
        affected_components: List[str],
        diff_content: str
    ) -> str:
        """生成影响分析提示"""
        
        prompt = f"""请分析以下代码变更的潜在影响：

变更文件列表：
{chr(10).join(changed_files)}

风险级别分类：
高风险文件 ({len(risk_categorized['high'])}个):
{chr(10).join(f"  - {f}" for f in risk_categorized['high'])}

中风险文件 ({len(risk_categorized['medium'])}个):
{chr(10).join(f"  - {f}" for f in risk_categorized['medium'])}

低风险文件 ({len(risk_categorized['low'])}个):
{chr(10).join(f"  - {f}" for f in risk_categorized['low'])}

可能受影响的组件：
{chr(10).join(f"  - {comp}" for comp in affected_components)}

代码变更详情：
{diff_content[:5000]}...

请从以下角度分析影响：
1. 对系统稳定性的影响
2. 对性能的影响
3. 对其他模块的影响
4. 对API兼容性的影响
5. 建议的测试重点
6. 部署注意事项

请用中文回复，条理清晰。"""

        return prompt
    
    def call_llm_impact_analysis(self, prompt: str) -> Optional[str]:
        """调用LLM进行影响分析"""
        logger.info("调用LLM进行影响分析...")
        
        try:
            url = f"{self.llm_url}/api/v1/generate"
            
            payload = {
                "prompt": prompt,
                "task_type": "code_review",  # 使用代码审查任务类型
                "config": {
                    "temperature": 0.4,
                    "max_tokens": 3000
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
                analysis_text = result.get("response", "")
                logger.info(f"LLM影响分析完成，返回内容长度: {len(analysis_text)}")
                return analysis_text
            else:
                logger.error(f"LLM影响分析返回错误: {result}")
                return None
                
        except requests.exceptions.RequestException as e:
            logger.error(f"LLM API请求失败: {str(e)}")
            return None
        except Exception as e:
            logger.error(f"LLM影响分析异常: {str(e)}")
            return None
    
    def analyze_impact(
        self,
        revision: str,
        repository: str,
        workspace_dir: str
    ) -> Optional[str]:
        """执行影响分析"""
        logger.info(f"开始影响分析，版本: {revision}")
        
        try:
            # 加载变更文件
            changed_files = self.load_changed_files(workspace_dir)
            if not changed_files:
                logger.warning("没有变更文件，跳过影响分析")
                return None
            
            # 按风险级别分类
            risk_categorized = self.categorize_files_by_risk(changed_files)
            
            # 检查是否有高风险文件
            if not risk_categorized['high'] and not risk_categorized['medium']:
                logger.info("没有高/中风险文件，跳过影响分析")
                return None
            
            # 查找受影响组件
            affected_components = self.find_affected_components(changed_files)
            
            # 加载diff内容
            diff_file = Path(workspace_dir) / "changes.diff"
            diff_content = ""
            if diff_file.exists():
                diff_content = diff_file.read_text(encoding='utf-8')
            
            # 生成分析提示
            prompt = self.generate_impact_prompt(
                changed_files,
                risk_categorized,
                affected_components,
                diff_content
            )
            
            # 调用LLM分析
            analysis_result = self.call_llm_impact_analysis(prompt)
            
            if analysis_result:
                logger.info("影响分析完成")
                return analysis_result
            else:
                logger.error("影响分析失败")
                return None
                
        except Exception as e:
            logger.error(f"影响分析异常: {str(e)}", exc_info=True)
            return None
    
    def save_impact_analysis(self, analysis: str, output_file: str):
        """保存影响分析结果"""
        logger.info(f"保存影响分析结果到: {output_file}")
        
        try:
            with open(output_file, 'w', encoding='utf-8') as f:
                f.write(analysis)
            
            logger.info("影响分析结果保存成功")
            
        except Exception as e:
            logger.error(f"保存影响分析结果失败: {str(e)}")
            raise


def main():
    """主函数"""
    parser = argparse.ArgumentParser(description="关键文件影响分析脚本")
    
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
        args.output = Path(args.workspace) / "impact_analysis.txt"
    
    try:
        # 创建分析器
        analyzer = ImpactAnalyzer(args.config)
        
        # 执行影响分析
        analysis_result = analyzer.analyze_impact(
            revision=args.revision,
            repository=args.repository,
            workspace_dir=args.workspace
        )
        
        if analysis_result:
            # 保存结果
            analyzer.save_impact_analysis(analysis_result, args.output)
            print("影响分析成功完成")
            return 0
        else:
            print("影响分析未执行或失败")
            return 1
            
    except Exception as e:
        print(f"脚本执行异常: {str(e)}")
        logger.error(f"脚本执行异常: {str(e)}", exc_info=True)
        return 1


if __name__ == "__main__":
    # 设置全局logger
    logger = logging.getLogger(__name__)
    sys.exit(main())