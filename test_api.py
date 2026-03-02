#!/usr/bin/env python3
"""
API 测试脚本
测试本地模型服务的各个API端点
"""
import requests
import json
import time

# 服务地址
BASE_URL = "http://localhost:8000"

def test_health_check():
    """测试健康检查接口"""
    print("=== 测试健康检查接口 ===")
    url = f"{BASE_URL}/api/health"
    response = requests.get(url)
    
    print(f"状态码: {response.status_code}")
    print(f"响应内容: {json.dumps(response.json(), indent=2, ensure_ascii=False)}")
    print()
    
    return response.status_code == 200

def test_chat():
    """测试聊天接口"""
    print("=== 测试聊天接口 ===")
    url = f"{BASE_URL}/api/chat"
    
    # 测试普通聊天
    data = {
        "message": "你好，你是谁？",
        "stream": False
    }
    
    response = requests.post(url, json=data)
    print(f"普通聊天 - 状态码: {response.status_code}")
    if response.status_code == 200:
        result = response.json()
        print(f"会话ID: {result['session_id']}")
        print(f"响应: {result['response']}")
        session_id = result['session_id']
    else:
        print(f"错误: {response.text}")
        session_id = None
    print()
    
    return session_id

def test_chat_stream():
    """测试流式聊天接口"""
    print("=== 测试流式聊天接口 ===")
    url = f"{BASE_URL}/api/chat"
    
    data = {
        "message": "什么是存储芯片？",
        "stream": True
    }
    
    response = requests.post(url, json=data, stream=True)
    print(f"流式聊天 - 状态码: {response.status_code}")
    
    if response.status_code == 200:
        print("流式响应:")
        for line in response.iter_lines():
            if line:
                line = line.decode('utf-8')
                if line.startswith('data: '):
                    data_part = line[6:]
                    try:
                        data_json = json.loads(data_part)
                        if 'content' in data_json:
                            print(data_json['content'], end='', flush=True)
                    except json.JSONDecodeError:
                        pass
        print()
    else:
        print(f"错误: {response.text}")
    print()

def test_session_history(session_id):
    """测试获取会话历史"""
    if not session_id:
        print("=== 跳过会话历史测试（无会话ID） ===")
        print()
        return
    
    print("=== 测试获取会话历史 ===")
    url = f"{BASE_URL}/api/sessions/{session_id}"
    response = requests.get(url)
    
    print(f"状态码: {response.status_code}")
    if response.status_code == 200:
        result = response.json()
        print(f"会话ID: {result['session_id']}")
        print(f"消息数量: {result['message_count']}")
        print("历史记录:")
        for msg in result['history']:
            print(f"  - {msg['role']}: {msg['content'][:50]}..." if len(msg['content']) > 50 else f"  - {msg['role']}: {msg['content']}")
    else:
        print(f"错误: {response.text}")
    print()

def test_clear_session(session_id):
    """测试清除会话"""
    if not session_id:
        print("=== 跳过分清除会话测试（无会话ID） ===")
        print()
        return
    
    print("=== 测试清除会话 ===")
    url = f"{BASE_URL}/api/sessions/{session_id}"
    response = requests.delete(url)
    
    print(f"状态码: {response.status_code}")
    print(f"响应内容: {response.json()}")
    print()

def test_root():
    """测试服务首页"""
    print("=== 测试服务首页 ===")
    url = f"{BASE_URL}/"
    response = requests.get(url)
    
    print(f"状态码: {response.status_code}")
    print(f"响应内容: {json.dumps(response.json(), indent=2, ensure_ascii=False)}")
    print()

def main():
    """主测试函数"""
    print("开始测试本地模型服务 API...\n")
    
    # 测试服务首页
    test_root()
    
    # 测试健康检查
    health_ok = test_health_check()
    
    if health_ok:
        # 测试普通聊天
        session_id = test_chat()
        
        # 测试流式聊天
        test_chat_stream()
        
        # 测试获取会话历史
        test_session_history(session_id)
        
        # 测试清除会话
        test_clear_session(session_id)
    else:
        print("服务健康检查失败，跳过其他测试")
    
    print("测试完成！")

if __name__ == "__main__":
    main()
