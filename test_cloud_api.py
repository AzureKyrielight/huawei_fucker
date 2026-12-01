"""一键联调验证脚本：同时支持测试本地 8080 与 华为云 AgentArts 运行时云端接口

用法示例：
  1. 测试本地:
     python test_cloud_api.py --base-url http://127.0.0.1:8080
  2. 测试华为云 AgentArts 运行时（前缀匹配 PREFIX_MATCH + API Key 认证）:
     python test_cloud_api.py \
       --base-url "https://<你的网关>.cn-southwest-2.huaweicloud-agentarts.com/runtimes/<运行时名>/invocations" \
       --api-key "<你的API_Key>" \
       --session-id "ai-town-demo-session-001"
"""

import argparse
import json
import sys
import requests


def main():
    parser = argparse.ArgumentParser(description="测试赛博小镇本地 / AgentArts 云端接口")
    parser.add_argument("--base-url", default="http://127.0.0.1:8080", help="本地地址或 AgentArts .../invocations 地址")
    parser.add_argument("--api-key", default="", help="AgentArts 运行时 API Key（本地测试留空）")
    parser.add_argument("--session-id", default="ai-town-smoke-test-001", help="X-Hw-Agentarts-Session-Id")
    parser.add_argument("--npc", default="张三", help="测试对话的 NPC 名称")
    parser.add_argument("--message", default="你好，我刚把你的大脑部署到华为云 AgentArts 上了！", help="测试消息")
    args = parser.parse_args()

    base = args.base_url.rstrip("/")
    is_cloud = base.endswith("/invocations")

    headers = {
        "Content-Type": "application/json",
        "X-Hw-Agentarts-Session-Id": args.session_id,
    }
    if args.api_key:
        token = args.api_key if args.api_key.startswith("Bearer ") else f"Bearer {args.api_key}"
        headers["Authorization"] = token

    print(f"🎯 目标地址: {base} ({'华为云 AgentArts 模式' if is_cloud else '本地模式'})")

    # 1. 本地模式验证 /ping；云端模式验证标准 POST /invocations
    if not is_cloud:
        r = requests.get(f"{base}/ping", headers=headers, timeout=15)
        print(f"[1/4] GET /ping -> {r.status_code} {r.text}")
        assert r.status_code == 200 and r.json().get("status") == "Healthy"
    else:
        r = requests.post(base, headers=headers, json={"npc_name": args.npc, "message": args.message}, timeout=60)
        print(f"[1/4] POST /invocations (默认入口) -> {r.status_code} {r.text[:240]}")
        assert r.status_code == 200 and r.json().get("success") is True

    # 2. 验证 GET /npcs（前缀匹配路由）
    r = requests.get(f"{base}/npcs", headers=headers, timeout=30)
    print(f"[2/4] GET /npcs -> {r.status_code} total={r.json().get('total')}")
    assert r.status_code == 200 and r.json().get("total", 0) >= 3

    # 3. 验证 GET /npcs/status（前缀匹配路由）
    r = requests.get(f"{base}/npcs/status", headers=headers, timeout=30)
    print(f"[3/4] GET /npcs/status -> {r.status_code} dialogues={list(r.json().get('dialogues', {}).keys())}")
    assert r.status_code == 200 and "dialogues" in r.json()

    # 4. 验证 POST /chat（Godot 实际调用的对话接口）
    r = requests.post(
        f"{base}/chat",
        headers=headers,
        json={"npc_name": args.npc, "message": args.message},
        timeout=60,
    )
    print(f"[4/4] POST /chat -> {r.status_code} {json.dumps(r.json(), ensure_ascii=False)}")
    assert r.status_code == 200 and r.json().get("success") is True

    print("\n✅ 全部 4 项接口验收通过！可以直接打开 Godot 连接测试了！")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"\n❌ 测试失败: {exc}", file=sys.stderr)
        sys.exit(1)
