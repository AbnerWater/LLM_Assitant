"""
API路由端点
"""
from fastapi import APIRouter, HTTPException, Depends
from typing import Dict, Any
import logging

from .models import (
    GenerationRequest, 
    GenerationResponse, 
    HealthResponse, 
    ErrorResponse,
    TaskType
)
from ...core.inference import inference_engine
from ...core.config import settings
from ...utils.prompts import prompt_manager

logger = logging.getLogger(__name__)
router = APIRouter()


@router.post(
    "/generate",
    response_model=GenerationResponse,
    summary="生成文本",
    description="根据输入的提示文本和任务类型生成相应的文本内容"
)
async def generate_text(request: GenerationRequest) -> GenerationResponse:
    """
    生成文本接口
    
    Args:
        request: 生成请求
        
    Returns:
        GenerationResponse: 生成结果
    """
    try:
        logger.info(f"收到生成请求，任务类型: {request.task_type}")
        
        # 构建完整的prompt
        full_prompt = prompt_manager.build_prompt(
            task_type=request.task_type.value,
            content=request.prompt
        )
        
        # 准备生成参数
        generation_kwargs = {}
        if request.config:
            if request.config.temperature is not None:
                generation_kwargs["temperature"] = request.config.temperature
            if request.config.max_tokens is not None:
                generation_kwargs["max_new_tokens"] = request.config.max_tokens
            if request.config.top_p is not None:
                generation_kwargs["top_p"] = request.config.top_p
        
        # 生成文本
        result = inference_engine.generate(
            prompt=full_prompt,
            task_type=request.task_type.value,
            **generation_kwargs
        )
        
        # 后处理结果
        processed_result = prompt_manager.post_process(
            result=result,
            task_type=request.task_type.value
        )
        
        logger.info("文本生成成功")
        
        return GenerationResponse(
            response=processed_result,
            task_type=request.task_type.value,
            status="success",
            metadata={
                "prompt_length": len(request.prompt),
                "response_length": len(processed_result)
            }
        )
        
    except Exception as e:
        logger.error(f"生成文本失败: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"生成失败: {str(e)}"
        )


@router.get(
    "/health",
    response_model=HealthResponse,
    summary="健康检查",
    description="检查服务和模型状态"
)
async def health_check() -> HealthResponse:
    """
    健康检查接口
    
    Returns:
        HealthResponse: 健康状态
    """
    try:
        model_loaded = inference_engine.health_check()
        
        return HealthResponse(
            status="healthy" if model_loaded else "unhealthy",
            model_loaded=model_loaded,
            device=inference_engine.device,
            model_name=settings.model.name
        )
        
    except Exception as e:
        logger.error(f"健康检查失败: {str(e)}")
        return HealthResponse(
            status="unhealthy",
            model_loaded=False,
            device="unknown",
            model_name=settings.model.name
        )


@router.get(
    "/tasks",
    summary="获取支持的任务类型",
    description="返回所有支持的任务类型及其配置"
)
async def get_supported_tasks() -> Dict[str, Any]:
    """
    获取支持的任务类型
    
    Returns:
        Dict: 任务类型信息
    """
    return {
        "tasks": [task.value for task in TaskType],
        "task_configs": {
            "code_review": {
                "description": "代码审查和质量分析",
                "max_tokens": settings.tasks.code_review.max_tokens,
                "temperature": settings.tasks.code_review.temperature
            },
            "commit_message": {
                "description": "智能提交信息生成",
                "max_tokens": settings.tasks.commit_message.max_tokens,
                "temperature": settings.tasks.commit_message.temperature
            },
            "release_notes": {
                "description": "发行说明生成",
                "max_tokens": settings.tasks.release_notes.max_tokens,
                "temperature": settings.tasks.release_notes.temperature
            }
        }
    }


@router.get(
    "/prompts/{task_type}",
    summary="获取任务提示词模板",
    description="返回指定任务类型的提示词模板"
)
async def get_prompt_template(task_type: TaskType) -> Dict[str, str]:
    """
    获取提示词模板
    
    Args:
        task_type: 任务类型
        
    Returns:
        Dict: 提示词模板信息
    """
    try:
        template = prompt_manager.get_template(task_type.value)
        return {
            "task_type": task_type.value,
            "template": template
        }
    except Exception as e:
        raise HTTPException(
            status_code=404,
            detail=f"未找到任务类型 {task_type.value} 的模板"
        )