"""
API数据模型
"""
from pydantic import BaseModel, Field
from typing import Optional, Dict, Any
from enum import Enum


class TaskType(str, Enum):
    """任务类型枚举"""
    CODE_REVIEW = "code_review"
    COMMIT_MESSAGE = "commit_message"
    RELEASE_NOTES = "release_notes"


class GenerationConfig(BaseModel):
    """生成配置"""
    temperature: Optional[float] = Field(None, ge=0.0, le=2.0, description="生成温度")
    max_tokens: Optional[int] = Field(None, ge=1, le=8192, description="最大token数")
    top_p: Optional[float] = Field(None, ge=0.0, le=1.0, description="核采样参数")


class GenerationRequest(BaseModel):
    """生成请求模型"""
    prompt: str = Field(..., min_length=1, description="输入提示文本")
    task_type: TaskType = Field(TaskType.CODE_REVIEW, description="任务类型")
    config: Optional[GenerationConfig] = Field(None, description="生成配置")


class GenerationResponse(BaseModel):
    """生成响应模型"""
    response: str = Field(..., description="生成的文本")
    task_type: str = Field(..., description="任务类型")
    status: str = Field("success", description="状态")
    metadata: Optional[Dict[str, Any]] = Field(None, description="元数据")


class HealthResponse(BaseModel):
    """健康检查响应"""
    status: str = Field(..., description="服务状态")
    model_loaded: bool = Field(..., description="模型是否已加载")
    device: str = Field(..., description="推理设备")
    model_name: str = Field(..., description="模型名称")


class ErrorResponse(BaseModel):
    """错误响应模型"""
    error: str = Field(..., description="错误信息")
    status: str = Field("error", description="状态")
    details: Optional[str] = Field(None, description="详细错误信息")