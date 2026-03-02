"""FastAPI 后端服务入口"""
import uuid
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from app.config import settings
from app.agent import ChatSession

# 日志配置
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)
logger = logging.getLogger(__name__)

# 全局聊天会话管理器
chat_session: ChatSession | None = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    global chat_session
    logger.info("正在初始化 Agent...")
    chat_session = ChatSession()
    logger.info(f"Agent 初始化完成 | 模型: {settings.ollama_llm_model}")
    logger.info(f"服务地址: http://{settings.app_host}:{settings.app_port}")
    yield
    logger.info("服务正在关闭...")


app = FastAPI(
    title=settings.app_name,
    description="存储芯片专家小芯 - 基于 Ollama + LangChain 的 Agent 服务",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS 配置
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ======================== 请求/响应模型 ========================

class ChatRequest(BaseModel):
    """聊天请求"""
    message: str = Field(..., description="用户消息", min_length=1)
    session_id: str = Field(default="", description="会话ID，留空自动生成")
    stream: bool = Field(default=False, description="是否使用流式响应")


class ChatResponse(BaseModel):
    """聊天响应"""
    session_id: str = Field(..., description="会话ID")
    response: str = Field(..., description="AI 回复内容")


class SessionInfo(BaseModel):
    """会话信息"""
    session_id: str
    message_count: int
    history: list


class HealthResponse(BaseModel):
    """健康检查响应"""
    status: str
    model: str
    tools: list[str]


# ======================== API 路由 ========================

@app.get("/", summary="服务首页")
async def root():
    return {
        "service": settings.app_name,
        "version": "1.0.0",
        "docs": "/docs",
        "endpoints": {
            "chat": "POST /api/chat",
            "health": "GET /api/health",
            "sessions": "GET /api/sessions/{session_id}",
            "clear": "DELETE /api/sessions/{session_id}",
        }
    }


@app.get("/api/health", response_model=HealthResponse, summary="健康检查")
async def health_check():
    """检查服务状态"""
    return HealthResponse(
        status="ok",
        model=settings.ollama_llm_model,
        tools=["query_part_number", "search_chip_info", "search_chip_news", "web_search"]
    )


@app.post("/api/chat", summary="聊天接口")
async def chat(request: ChatRequest):
    """
    与存储芯片专家小芯对话。
    
    - **message**: 用户消息（必填）
    - **session_id**: 会话ID，留空自动生成新会话
    - **stream**: 是否使用流式响应（SSE）
    """
    if chat_session is None:
        raise HTTPException(status_code=503, detail="服务正在初始化，请稍后重试")
    
    session_id = request.session_id or str(uuid.uuid4())[:8]
    
    if request.stream:
        # 流式响应 (SSE)
        async def event_generator():
            yield f"data: {{\"session_id\": \"{session_id}\", \"type\": \"start\"}}\n\n"
            async for chunk in chat_session.chat_stream(session_id, request.message):
                # 转义换行符以适配 SSE
                escaped = chunk.replace("\n", "\\n").replace("\r", "\\r")
                yield f"data: {{\"type\": \"chunk\", \"content\": \"{escaped}\"}}\n\n"
            yield f"data: {{\"type\": \"end\"}}\n\n"
        
        return StreamingResponse(
            event_generator(),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "X-Accel-Buffering": "no",
            }
        )
    else:
        # 普通响应
        response = await chat_session.chat(session_id, request.message)
        return ChatResponse(session_id=session_id, response=response)


@app.get("/api/sessions/{session_id}", response_model=SessionInfo, summary="获取会话历史")
async def get_session(session_id: str):
    """获取指定会话的聊天历史"""
    if chat_session is None:
        raise HTTPException(status_code=503, detail="服务正在初始化")
    
    history = chat_session.get_session_history(session_id)
    return SessionInfo(
        session_id=session_id,
        message_count=len(history),
        history=history
    )


@app.delete("/api/sessions/{session_id}", summary="清除会话")
async def clear_session(session_id: str):
    """清除指定会话的聊天历史"""
    if chat_session is None:
        raise HTTPException(status_code=503, detail="服务正在初始化")
    
    chat_session.clear_session(session_id)
    return {"message": f"会话 {session_id} 已清除"}


# ======================== 启动入口 ========================

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host=settings.app_host,
        port=settings.app_port,
        reload=settings.debug,
    )
