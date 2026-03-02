"""项目配置文件"""
from typing import Literal
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """应用配置"""
    
    # 服务配置
    app_name: str = "存储芯片专家小芯 Agent"
    app_host: str = "0.0.0.0"
    app_port: int = 8000
    debug: bool = True
    
    # Ollama LLM 配置
    ollama_host: str = "http://localhost:11434"
    ollama_llm_model: str = "qwen2.5:7b"
    ollama_temperature: float = 0.1
    ollama_num_ctx: int = 8192
    
    # Embedding 服务配置
    embedding_service: Literal["openai", "ollama"] = "ollama"
    
    # OpenAI Embedding 配置
    openai_api_key: str = ""
    embedding_model: str = "text-embedding-3-large"
    embedding_batch_size: int = 32
    
    # Ollama Embedding 配置
    ollama_embedding_model: str = "embeddinggemma"
    
    # 联网搜索配置
    search_max_results: int = 5
    search_timeout: int = 10
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


settings = Settings()
