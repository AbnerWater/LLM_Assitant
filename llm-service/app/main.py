"""
FastAPI应用主入口
"""
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import logging
from contextlib import asynccontextmanager

from .core.config import settings
from .core.inference import inference_engine
from .api.v1.endpoints import router as api_v1_router


# 配置日志
logging.basicConfig(
    level=getattr(logging, settings.logging.level),
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s"
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    logger.info("启动LLM推理服务...")
    
    # 启动时初始化
    try:
        # 检查模型是否正常加载
        if not inference_engine.health_check():
            logger.warning("模型健康检查失败，但服务仍会启动")
        else:
            logger.info("模型加载成功，服务准备就绪")
    except Exception as e:
        logger.error(f"服务启动时出现错误: {str(e)}")
    
    yield
    
    # 关闭时清理
    logger.info("关闭LLM推理服务...")


# 创建FastAPI应用
app = FastAPI(
    title=settings.api.title,
    description=settings.api.description,
    version=settings.api.version,
    docs_url=settings.api.docs_url,
    redoc_url=settings.api.redoc_url,
    lifespan=lifespan
)

# 添加CORS中间件
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.security.allowed_hosts,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 注册API路由
app.include_router(
    api_v1_router,
    prefix="/api/v1",
    tags=["LLM推理"]
)


@app.get("/")
async def root():
    """根路径"""
    return {
        "message": "CAE-LLM推理服务",
        "version": settings.api.version,
        "status": "running",
        "docs": settings.api.docs_url
    }


@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    """全局异常处理"""
    logger.error(f"未处理的异常: {str(exc)}")
    return JSONResponse(
        status_code=500,
        content={
            "error": "内部服务器错误",
            "status": "error",
            "details": str(exc) if settings.environment == "development" else None
        }
    )


if __name__ == "__main__":
    import uvicorn
    
    uvicorn.run(
        "app.main:app",
        host=settings.server.host,
        port=settings.server.port,
        workers=settings.server.workers,
        log_level=settings.server.log_level.lower()
    )