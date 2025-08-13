"""
LLM API客户端工具
"""
import requests
import json
from typing import Dict, Any, Optional
import logging

logger = logging.getLogger(__name__)


class LLMAPIClient:
    """LLM API客户端"""
    
    def __init__(self, base_url: str = "http://localhost:8000", timeout: int = 30):
        """
        初始化API客户端
        
        Args:
            base_url: API服务地址
            timeout: 请求超时时间(秒)
        """
        self.base_url = base_url.rstrip('/')
        self.timeout = timeout
        self.session = requests.Session()
    
    def generate_text(
        self,
        prompt: str,
        task_type: str = "commit_message",
        config: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        生成文本
        
        Args:
            prompt: 输入提示
            task_type: 任务类型
            config: 生成配置
            
        Returns:
            str: 生成的文本
            
        Raises:
            Exception: API调用失败
        """
        try:
            url = f"{self.base_url}/api/v1/generate"
            
            payload = {
                "prompt": prompt,
                "task_type": task_type
            }
            
            if config:
                payload["config"] = config
            
            logger.debug(f"调用API: {url}")
            logger.debug(f"请求数据: {json.dumps(payload, ensure_ascii=False)}")
            
            response = self.session.post(
                url,
                json=payload,
                timeout=self.timeout,
                headers={"Content-Type": "application/json"}
            )
            
            response.raise_for_status()
            result = response.json()
            
            if result.get("status") == "success":
                return result.get("response", "")
            else:
                raise Exception(f"API返回错误: {result}")
                
        except requests.exceptions.RequestException as e:
            logger.error(f"API请求失败: {str(e)}")
            raise Exception(f"无法连接到LLM服务: {str(e)}")
        except Exception as e:
            logger.error(f"生成文本失败: {str(e)}")
            raise
    
    def health_check(self) -> bool:
        """
        健康检查
        
        Returns:
            bool: 服务是否健康
        """
        try:
            url = f"{self.base_url}/api/v1/health"
            response = self.session.get(url, timeout=5)
            response.raise_for_status()
            
            result = response.json()
            return result.get("status") == "healthy"
            
        except Exception as e:
            logger.error(f"健康检查失败: {str(e)}")
            return False
    
    def get_supported_tasks(self) -> Dict[str, Any]:
        """
        获取支持的任务类型
        
        Returns:
            Dict: 任务信息
        """
        try:
            url = f"{self.base_url}/api/v1/tasks"
            response = self.session.get(url, timeout=self.timeout)
            response.raise_for_status()
            
            return response.json()
            
        except Exception as e:
            logger.error(f"获取任务类型失败: {str(e)}")
            return {}