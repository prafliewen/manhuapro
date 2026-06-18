"""快速测试 SenseNova API 连接"""
import httpx, os, json, sys

key = os.environ.get("SENSENOVA_API_KEY", "")
if not key:
    print("❌ SENSENOVA_API_KEY 未设置")
    sys.exit(1)

client = httpx.Client(
    base_url="https://token.sensenova.cn/v1",
    headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
    timeout=30,
)

# Test 1: 模型列表
print("=== Test 1: 模型列表 ===")
r = client.get("/models")
print(f"  Status: {r.status_code}")
if r.status_code == 200:
    models = r.json().get("data", [])
    for m in models:
        print(f"  ✓ {m['id']} — {m.get('description', '')[:50]}")
else:
    print(f"  ✗ {r.text[:200]}")
    sys.exit(1)

# Test 2: 简单对话
print("\n=== Test 2: DeepSeek 简单对话 ===")
r = client.post("/chat/completions", json={
    "model": "deepseek-v4-flash",
    "messages": [{"role": "user", "content": "用一句话证明你是AI"}],
    "max_tokens": 100,
})
print(f"  Status: {r.status_code}")
if r.status_code == 200:
    msg = r.json()["choices"][0]["message"]["content"]
    print(f"  回复: {msg[:100]}")
else:
    print(f"  ✗ {r.text[:200]}")

# Test 3: JSON 模式
print("\n=== Test 3: DeepSeek JSON 模式 ===")
r = client.post("/chat/completions", json={
    "model": "deepseek-v4-flash",
    "messages": [
        {"role": "system", "content": "Output JSON only."},
        {"role": "user", "content": "Return {\"status\": \"ok\"}"}
    ],
    "max_tokens": 100,
    "response_format": {"type": "json_object"},
})
print(f"  Status: {r.status_code}")
if r.status_code == 200:
    print(f"  回复: {r.json()['choices'][0]['message']['content'][:100]}")
else:
    print(f"  ✗ {r.text[:200]}")

# Test 4: U1 Fast 图像生成
print("\n=== Test 4: U1 Fast 图像生成 ===")
r = client.post("/images/generations", json={
    "model": "sensenova-u1-fast",
    "prompt": "一张蓝色背景的可爱猫咪信息图，左上角标题「测试猫咪」，中间一个卡通猫图标，右下角文字「可爱」",
    "size": "1824x2272",
    "n": 1,
})
print(f"  Status: {r.status_code}")
if r.status_code == 200:
    url = r.json()["data"][0]["url"]
    print(f"  ✓ 图片 URL: {url[:80]}...")
else:
    print(f"  ✗ {r.text[:200]}")

print("\n✅ 全部测试完成！")
