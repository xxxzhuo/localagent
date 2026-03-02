"""联网搜索工具 - 使用 DuckDuckGo 实现"""
from langchain_core.tools import tool
from duckduckgo_search import DDGS

from app.config import settings


@tool
def search_chip_info(query: str) -> str:
    """搜索存储芯片的品牌规格、技术参数等信息。当需要查找某个品牌或芯片型号的详细规格时使用此工具。
    
    Args:
        query: 搜索关键词，例如 "镁光 NAND FLASH 规格" 或 "三星 DDR5 参数"
    
    Returns:
        搜索结果的摘要信息
    """
    try:
        search_query = f"{query} 存储芯片 规格 参数"
        
        with DDGS() as ddgs:
            results = list(ddgs.text(
                search_query,
                max_results=settings.search_max_results,
                region="cn-zh"
            ))
        
        if not results:
            return f"未找到与 '{query}' 相关的芯片信息。"
        
        output_lines = [f"搜索 '{query}' 的结果：\n"]
        for i, r in enumerate(results, 1):
            title = r.get('title', '无标题')
            body = r.get('body', '无摘要')
            href = r.get('href', '')
            output_lines.append(f"**{i}. {title}**")
            output_lines.append(f"   {body}")
            if href:
                output_lines.append(f"   链接: {href}")
            output_lines.append("")
        
        return '\n'.join(output_lines)
    
    except Exception as e:
        return f"搜索芯片信息时出错：{str(e)}"


@tool
def search_chip_news(query: str) -> str:
    """搜索存储芯片的最新产品发布信息和行业新闻。当需要了解最新产品发布或市场动态时使用此工具。
    
    Args:
        query: 搜索关键词，例如 "镁光最新NAND" 或 "三星DDR5新品"
    
    Returns:
        最新的芯片新闻和产品发布信息
    """
    try:
        search_query = f"{query} 存储芯片 新品 发布"
        
        with DDGS() as ddgs:
            results = list(ddgs.news(
                search_query,
                max_results=settings.search_max_results,
                region="cn-zh"
            ))
        
        if not results:
            # 回退到普通文本搜索
            with DDGS() as ddgs:
                results = list(ddgs.text(
                    search_query,
                    max_results=settings.search_max_results,
                    region="cn-zh"
                ))
        
        if not results:
            return f"未找到与 '{query}' 相关的芯片新闻。"
        
        output_lines = [f"关于 '{query}' 的最新资讯：\n"]
        for i, r in enumerate(results, 1):
            title = r.get('title', '无标题')
            body = r.get('body', r.get('excerpt', '无摘要'))
            date = r.get('date', '')
            source = r.get('source', '')
            href = r.get('url', r.get('href', ''))
            
            output_lines.append(f"**{i}. {title}**")
            if date:
                output_lines.append(f"   日期: {date}")
            if source:
                output_lines.append(f"   来源: {source}")
            output_lines.append(f"   {body}")
            if href:
                output_lines.append(f"   链接: {href}")
            output_lines.append("")
        
        return '\n'.join(output_lines)
    
    except Exception as e:
        return f"搜索芯片新闻时出错：{str(e)}"


@tool
def web_search(query: str) -> str:
    """通用联网搜索工具。当需要搜索任何互联网上的信息时使用此工具。
    
    Args:
        query: 搜索关键词
    
    Returns:
        搜索结果的摘要信息
    """
    try:
        with DDGS() as ddgs:
            results = list(ddgs.text(
                query,
                max_results=settings.search_max_results,
                region="cn-zh"
            ))
        
        if not results:
            return f"未找到与 '{query}' 相关的信息。"
        
        output_lines = [f"搜索 '{query}' 的结果：\n"]
        for i, r in enumerate(results, 1):
            title = r.get('title', '无标题')
            body = r.get('body', '无摘要')
            href = r.get('href', '')
            output_lines.append(f"**{i}. {title}**")
            output_lines.append(f"   {body}")
            if href:
                output_lines.append(f"   链接: {href}")
            output_lines.append("")
        
        return '\n'.join(output_lines)
    
    except Exception as e:
        return f"联网搜索时出错：{str(e)}"
