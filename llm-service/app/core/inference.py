"""
LLM推理引擎
"""
import torch
from transformers import AutoTokenizer, AutoModelForCausalLM, pipeline
from typing import Dict, Any, Optional
import logging
from pathlib import Path

from ..core.config import settings


logger = logging.getLogger(__name__)


class LLMInferenceEngine:
    """LLM推理引擎类"""
    
    def __init__(self):
        self.model = None
        self.tokenizer = None
        self.generator = None
        self.device = self._get_device()
        self._load_model()
    
    def _get_device(self) -> str:
        """获取推理设备"""
        if settings.model.device == "auto":
            if torch.cuda.is_available():
                return "cuda"
            else:
                return "cpu"
        return settings.model.device
    
    def _load_model(self):
        """加载模型和分词器"""
        try:
            logger.info(f"正在加载模型: {settings.model.name}")
            logger.info(f"使用设备: {self.device}")
            
            # 加载分词器
            self.tokenizer = AutoTokenizer.from_pretrained(
                settings.model.name,
                trust_remote_code=True
            )
            
            # 设置pad_token
            if self.tokenizer.pad_token is None:
                self.tokenizer.pad_token = self.tokenizer.eos_token
            
            # 加载模型
            self.model = AutoModelForCausalLM.from_pretrained(
                settings.model.name,
                torch_dtype=torch.float16 if self.device == "cuda" else torch.float32,
                device_map="auto" if self.device == "cuda" else None,
                trust_remote_code=True
            )
            
            if self.device == "cpu":
                self.model = self.model.to(self.device)
            
            # 创建生成pipeline
            self.generator = pipeline(
                "text-generation",
                model=self.model,
                tokenizer=self.tokenizer,
                device=0 if self.device == "cuda" else -1
            )
            
            logger.info("模型加载完成")
            
        except Exception as e:
            logger.error(f"模型加载失败: {str(e)}")
            raise
    
    def generate(
        self,
        prompt: str,
        task_type: str = "code_review",
        **kwargs
    ) -> str:
        """
        生成文本
        
        Args:
            prompt: 输入提示
            task_type: 任务类型 (code_review, commit_message, release_notes)
            **kwargs: 其他生成参数
            
        Returns:
            str: 生成的文本
        """
        try:
            # 获取任务配置
            task_config = getattr(settings.tasks, task_type)
            
            # 合并参数
            generation_kwargs = {
                "max_new_tokens": task_config.max_tokens,
                "temperature": task_config.temperature,
                "top_p": settings.model.top_p,
                "do_sample": settings.model.do_sample,
                "pad_token_id": self.tokenizer.eos_token_id,
                "eos_token_id": self.tokenizer.eos_token_id,
                "return_full_text": False,
                **kwargs
            }
            
            logger.info(f"开始生成，任务类型: {task_type}")
            
            # 生成文本
            result = self.generator(
                prompt,
                **generation_kwargs
            )
            
            # 提取生成的文本
            generated_text = result[0]["generated_text"].strip()
            
            logger.info(f"生成完成，长度: {len(generated_text)}")
            return generated_text
            
        except Exception as e:
            logger.error(f"文本生成失败: {str(e)}")
            raise
    
    def health_check(self) -> bool:
        """健康检查"""
        try:
            if self.model is None or self.tokenizer is None:
                return False
            
            # 简单的推理测试
            test_prompt = "Hello"
            result = self.generate(test_prompt, max_new_tokens=10)
            return len(result) > 0
            
        except Exception:
            return False


# 全局推理引擎实例
inference_engine = LLMInferenceEngine()