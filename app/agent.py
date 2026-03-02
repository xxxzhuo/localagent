"""Agent 核心逻辑 - 基于 LangChain + Ollama"""
import logging
from typing import AsyncIterator

from langchain_ollama import ChatOllama
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage
from langgraph.prebuilt import create_react_agent

from app.config import settings
from app.prompts import SYSTEM_PROMPT
from app.tools.part_number import query_part_number
from app.tools.web_search import search_chip_info, search_chip_news, web_search

logger = logging.getLogger(__name__)


def _create_llm() -> ChatOllama:
    """创建 Ollama LLM 实例"""
    return ChatOllama(
        base_url=settings.ollama_host,
        model=settings.ollama_llm_model,
        temperature=settings.ollama_temperature,
        num_ctx=settings.ollama_num_ctx,
    )


def _get_tools() -> list:
    """获取所有可用工具"""
    return [
        query_part_number,
        search_chip_info,
        search_chip_news,
        web_search,
    ]


def create_agent():
    """创建 ReAct Agent"""
    llm = _create_llm()
    tools = _get_tools()
    
    agent = create_react_agent(
        model=llm,
        tools=tools,
        prompt=SYSTEM_PROMPT,
    )
    
    logger.info(
        f"Agent 创建成功 | 模型: {settings.ollama_llm_model} | 工具数: {len(tools)}"
    )
    return agent


class ChatSession:
    """聊天会话管理"""
    
    def __init__(self):
        self.agent = create_agent()
        # 会话历史: session_id -> messages
        self.sessions: dict[str, list] = {}
    
    def _get_or_create_session(self, session_id: str) -> list:
        """获取或创建会话"""
        if session_id not in self.sessions:
            self.sessions[session_id] = []
        return self.sessions[session_id]
    
    async def chat(self, session_id: str, user_message: str) -> str:
        """处理用户消息并返回回复"""
        history = self._get_or_create_session(session_id)
        
        # 构建消息列表
        messages = []
        for msg in history:
            if msg["role"] == "user":
                messages.append(HumanMessage(content=msg["content"]))
            elif msg["role"] == "assistant":
                messages.append(AIMessage(content=msg["content"]))
        
        messages.append(HumanMessage(content=user_message))
        
        logger.info(f"[{session_id}] 用户消息: {user_message[:100]}...")
        
        try:
            # 调用 Agent
            result = await self.agent.ainvoke({"messages": messages})
            
            # 提取最终回复
            ai_messages = [
                m for m in result["messages"]
                if isinstance(m, AIMessage) and m.content and not m.tool_calls
            ]
            
            if ai_messages:
                response = ai_messages[-1].content
            else:
                # 如果没有纯文本回复，收集所有 AI 消息
                all_ai = [m for m in result["messages"] if isinstance(m, AIMessage) and m.content]
                response = all_ai[-1].content if all_ai else "抱歉，我暂时无法处理您的请求。"
            
            # 保存到会话历史
            history.append({"role": "user", "content": user_message})
            history.append({"role": "assistant", "content": response})
            
            # 限制历史长度（保留最近20轮对话）
            if len(history) > 40:
                history[:] = history[-40:]
            
            logger.info(f"[{session_id}] 回复长度: {len(response)}")
            return response
        
        except Exception as e:
            logger.error(f"[{session_id}] Agent 调用失败: {e}", exc_info=True)
            return f"处理请求时出现错误：{str(e)}"
    
    async def chat_stream(self, session_id: str, user_message: str) -> AsyncIterator[str]:
        """流式处理用户消息"""
        history = self._get_or_create_session(session_id)
        
        messages = []
        for msg in history:
            if msg["role"] == "user":
                messages.append(HumanMessage(content=msg["content"]))
            elif msg["role"] == "assistant":
                messages.append(AIMessage(content=msg["content"]))
        
        messages.append(HumanMessage(content=user_message))
        
        logger.info(f"[{session_id}] 流式请求: {user_message[:100]}...")
        
        full_response = ""
        try:
            async for event in self.agent.astream_events(
                {"messages": messages}, version="v2"
            ):
                kind = event.get("event", "")
                
                # 捕获 LLM 流式输出的 token
                if kind == "on_chat_model_stream":
                    chunk = event.get("data", {}).get("chunk")
                    if chunk and hasattr(chunk, "content") and chunk.content:
                        # 只输出没有 tool_calls 的内容
                        if not (hasattr(chunk, "tool_calls") and chunk.tool_calls):
                            full_response += chunk.content
                            yield chunk.content
                
                # 工具调用事件通知
                elif kind == "on_tool_start":
                    tool_name = event.get("name", "unknown")
                    yield f"\n\n🔧 正在调用工具: {tool_name}...\n\n"
                
                elif kind == "on_tool_end":
                    yield "\n\n✅ 工具调用完成\n\n"
            
            # 保存到会话历史
            if full_response.strip():
                history.append({"role": "user", "content": user_message})
                history.append({"role": "assistant", "content": full_response})
                
                if len(history) > 40:
                    history[:] = history[-40:]
        
        except Exception as e:
            logger.error(f"[{session_id}] 流式调用失败: {e}", exc_info=True)
            yield f"\n处理请求时出现错误：{str(e)}"
    
    def clear_session(self, session_id: str):
        """清除会话历史"""
        if session_id in self.sessions:
            del self.sessions[session_id]
            logger.info(f"会话 {session_id} 已清除")
    
    def get_session_history(self, session_id: str) -> list:
        """获取会话历史"""
        return self.sessions.get(session_id, [])
