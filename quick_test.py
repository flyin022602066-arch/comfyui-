"""
快速API连接测试
"""
import requests
import json

api_key = "sk-wzqMNg9lTgpMrKsWaaZ30MUJGJEs5iiNjYid2zz7OD7rLACS"
base_url = "https://ai.t8star.cn/v1/chat/completions"

# 测试模型列表
models = [
    "gemini-3-pro-preview-thinking-001",
    "gemini-3-pro-preview-thinking",
    "gemini-3-pro-thinking-001",
]

headers = {
    "Content-Type": "application/json",
    "Authorization": f"Bearer {api_key}"
}

for model in models:
    print(f"\n测试模型: {model}")
    payload = {
        "model": model,
        "messages": [{"role": "user", "content": "Hi"}],
        "max_tokens": 10
    }
    try:
        r = requests.post(base_url, headers=headers, json=payload, timeout=10)
        print(f"状态码: {r.status_code}")
        if r.status_code == 200:
            print("✅ 成功!")
            result = r.json()
            print(json.dumps(result, indent=2, ensure_ascii=False))
            if "choices" in result and len(result["choices"]) > 0:
                content = result["choices"][0].get("message", {}).get("content", "")
                print(f"\n模型回复: {content}")
            break
        else:
            print(f"❌ 失败: {r.text[:100]}")
    except Exception as e:
        print(f"❌ 异常: {str(e)[:100]}")

