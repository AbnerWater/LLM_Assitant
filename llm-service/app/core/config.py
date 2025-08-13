"""
配置管理模块
"""
from typing import Optional, Dict, Any
from pydantic import BaseModel
from pydantic_settings import BaseSettings
import yaml
import os
from pathlib import Path


class ServerConfig(BaseModel):
    host: str = "0.0.0.0"
    port: int = 8000
    workers: int = 1
    log_level: str = "info"


class ModelConfig(BaseModel):
    name: str = "microsoft/DialoGPT-medium"
    device: str = "auto"
    max_length: int = 1024
    temperature: float = 0.7
    top_p: float = 0.9
    do_sample: bool = True


class TaskConfig(BaseModel):
    max_tokens: int = 1024
    temperature: float = 0.7


class TasksConfig(BaseModel):
    code_review: TaskConfig = TaskConfig(max_tokens=2048, temperature=0.3)
    commit_message: TaskConfig = TaskConfig(max_tokens=200, temperature=0.5)
    release_notes: TaskConfig = TaskConfig(max_tokens=4096, temperature=0.6)


class APIConfig(BaseModel):
    title: str = "CAE-LLM推理服务"
    description: str = "企业内网LLM推理API服务"
    version: str = "1.0.0"
    docs_url: str = "/docs"
    redoc_url: str = "/redoc"


class SecurityConfig(BaseModel):
    api_key_header: str = "X-API-Key"
    allowed_hosts: list = ["*"]


class LoggingConfig(BaseModel):
    level: str = "INFO"
    format: str = "{time} | {level} | {message}"
    rotation: str = "10 MB"
    retention: str = "30 days"


class Settings(BaseSettings):
    """应用配置类"""
    server: ServerConfig = ServerConfig()
    model: ModelConfig = ModelConfig()
    tasks: TasksConfig = TasksConfig()
    api: APIConfig = APIConfig()
    security: SecurityConfig = SecurityConfig()
    logging: LoggingConfig = LoggingConfig()
    
    # 环境变量
    environment: str = "development"
    api_key: Optional[str] = None
    
    class Config:
        env_file = ".env"
        case_sensitive = False


def load_config(config_path: Optional[str] = None) -> Settings:
    """
    加载配置文件
    
    Args:
        config_path: 配置文件路径，默认加载default.yaml
        
    Returns:
        Settings: 配置对象
    """
    if config_path is None:
        # 默认配置文件路径
        config_dir = Path(__file__).parent.parent / "config"
        config_path = config_dir / "default.yaml"
        
        # 检查是否有环境特定配置
        env = os.getenv("ENVIRONMENT", "development")
        env_config_path = config_dir / f"{env}.yaml"
        if env_config_path.exists():
            config_path = env_config_path
    
    # 加载YAML配置
    if os.path.exists(config_path):
        with open(config_path, 'r', encoding='utf-8') as f:
            config_data = yaml.safe_load(f)
    else:
        config_data = {}
    
    # 创建Settings实例
    settings = Settings(**config_data)
    return settings


# 全局配置实例
settings = load_config()