#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
汇川杯官网设备外借监控
仅使用 Python 标准库（urllib / json / os / time），零 pip 依赖。
"""

import json
import os
import sys
import time

# Windows GBK 控制台兼容：强制输出流用 UTF-8，避免打印中文/符号时报错
if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
import urllib.parse
import urllib.request
import urllib.error

# ──────────────────────────────────────────────
# 配置
# ──────────────────────────────────────────────
URLS = {
    "大赛文件": "https://inocup.inovance.com/api/portal/contents"
                "?contentType=MATERIAL&categoryCode=competition_document"
                "&page=1&pageSize=100",
    "赛事动态": "https://inocup.inovance.com/api/portal/contents"
                "?contentType=NEWS&categoryCode=event_updates"
                "&page=1&pageSize=100",
}

KEYWORDS = ["外借", "设备借用", "实训箱"]

MATERIALS_PAGE = "https://inocup.inovance.com/materials"
OFFICIAL_SITE  = "https://inocup.inovance.com/"

SEEN_FILE = "seen.json"

SENDKEY       = os.environ.get("SENDKEY", "").strip()
ALWAYS_NOTIFY = os.environ.get("ALWAYS_NOTIFY", "1").strip() not in ("0", "false", "False", "no", "No")

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) InocupMonitor/1.0"
TIMEOUT = 30
MAX_RETRIES = 2


# ──────────────────────────────────────────────
# 网络请求（带重试）
# ──────────────────────────────────────────────
def fetch_json(url: str) -> dict:
    """GET 请求，返回解析后的 JSON dict；失败重试 MAX_RETRIES 次。"""
    last_err = None
    for attempt in range(1, MAX_RETRIES + 1):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
                raw = resp.read().decode("utf-8")
                return json.loads(raw)
        except Exception as e:
            last_err = e
            print(f"  [重试 {attempt}/{MAX_RETRIES}] 请求失败: {e}")
            if attempt < MAX_RETRIES:
                time.sleep(2 * attempt)
    raise RuntimeError(f"请求最终失败: {url}  原因: {last_err}")


# ──────────────────────────────────────────────
# 数据拉取
# ──────────────────────────────────────────────
def fetch_all_items() -> list[dict]:
    """返回 [{column, id, title, summary, publishedAt, attachments, _matched_keyword}, ...]"""
    all_items = []
    for column, url in URLS.items():
        print(f"\n▶ 正在拉取【{column}】...")
        try:
            data = fetch_json(url)
        except RuntimeError as e:
            print(f"  ✗ {e}")
            continue

        if data.get("code") != 200:
            print(f"  ✗ 接口返回 code={data.get('code')}，跳过")
            continue

        records = (data.get("data") or {}).get("records") or []
        print(f"  ✓ 共 {len(records)} 条")

        for rec in records:
            item = {
                "column":      column,
                "id":          str(rec.get("id", "")),
                "title":       rec.get("title", ""),
                "summary":     rec.get("summary", ""),
                "publishedAt": rec.get("publishedAt", ""),
                "attachments": [a.get("displayName", "") for a in (rec.get("attachments") or [])],
                "_matched_keyword": None,
            }
            all_items.append(item)
    return all_items


# ──────────────────────────────────────────────
# 关键词匹配
# ──────────────────────────────────────────────
def match_keywords(items: list[dict]) -> list[dict]:
    """在 title / summary / attachments 中查找关键词，命中的 item 打上 _matched_keyword。"""
    matched = []
    for item in items:
        haystack = " ".join([
            item["title"],
            item["summary"],
            " ".join(item["attachments"]),
        ])
        for kw in KEYWORDS:
            if kw in haystack:
                item["_matched_keyword"] = kw
                matched.append(item)
                break
    return matched


# ──────────────────────────────────────────────
# seen.json 持久化
# ──────────────────────────────────────────────
def load_seen() -> set:
    if not os.path.exists(SEEN_FILE):
        return set()
    try:
        with open(SEEN_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        return set(data) if isinstance(data, list) else set()
    except Exception as e:
        print(f"  [警告] 读取 {SEEN_FILE} 失败，当作空处理: {e}")
        return set()


def save_seen(ids: set):
    with open(SEEN_FILE, "w", encoding="utf-8") as f:
        json.dump(sorted(ids), f, ensure_ascii=False, indent=2)
    print(f"\n✓ 已保存 {len(ids)} 条 id 到 {SEEN_FILE}")


# ──────────────────────────────────────────────
# 推送
# ──────────────────────────────────────────────
def build_body(matched: list[dict], all_items: list[dict]) -> str:
    """构造推送正文。"""
    lines = []

    if matched:
        lines.append("【命中条目】")
        for m in matched:
            lines.append(f"  栏目：{m['column']}")
            lines.append(f"  标题：{m['title']}")
            if m["summary"]:
                lines.append(f"  摘要：{m['summary']}")
            lines.append(f"  发布时间：{m['publishedAt']}")
            if m["attachments"]:
                lines.append(f"  附件：{', '.join(m['attachments'])}")
            lines.append(f"  命中关键词：{m['_matched_keyword']}")
            lines.append("")
    else:
        lines.append("本次未发现设备外借相关新消息。")
        lines.append("")

    lines.append("══════════════════════════════════════")
    lines.append("【官网当前完整列表】")
    for item in all_items:
        att = f"  [附件: {', '.join(item['attachments'])}]" if item["attachments"] else ""
        lines.append(f"[{item['column']}] {item['title']}  ({item['publishedAt']}){att}")

    lines.append("")
    lines.append(f"资料中心：{MATERIALS_PAGE}")
    lines.append(f"官网首页：{OFFICIAL_SITE}")
    return "\n".join(lines)


def send_notify(title: str, body: str):
    """根据 SENDKEY 选择推送渠道；未配置时仅打印。"""
    print(f"\n{'='*50}")
    print(f"推送标题: {title}")
    print(f"推送正文:\n{body}")
    print(f"{'='*50}")

    if not SENDKEY:
        print("\n[提示] 未配置 SENDKEY，仅打印，不推送。")
        return

    # Server酱
    if SENDKEY.upper().startswith("SCT"):
        params = urllib.parse.urlencode({
            "title": title,
            "desp":  body,
        })
        url = f"https://sctapi.ftqq.com/{SENDKEY}.send?{params}"
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        try:
            with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
                result = json.loads(resp.read().decode("utf-8"))
            print(f"\n✓ Server酱推送完成: {result}")
        except Exception as e:
            print(f"\n✗ Server酱推送失败: {e}")

    # pushplus
    else:
        payload = json.dumps({
            "token":    SENDKEY,
            "title":    title,
            "content":  body,
            "template": "txt",
        }).encode("utf-8")
        req = urllib.request.Request(
            "https://www.pushplus.plus/send",
            data=payload,
            headers={
                "User-Agent":   UA,
                "Content-Type": "application/json",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
                result = json.loads(resp.read().decode("utf-8"))
            print(f"\n✓ pushplus 推送完成: {result}")
        except Exception as e:
            print(f"\n✗ pushplus 推送失败: {e}")


# ──────────────────────────────────────────────
# 主流程
# ──────────────────────────────────────────────
def main():
    print("=" * 60)
    print("  汇川杯官网设备外借监控")
    print("=" * 60)

    # 1. 拉取
    all_items = fetch_all_items()
    if not all_items:
        print("\n✗ 未获取到任何条目，请检查网络或接口。")
        sys.exit(1)

    # 2. 打印全部条目
    print(f"\n共获取 {len(all_items)} 条：")
    for item in all_items:
        print(f"  [{item['column']}] {item['title']}  ({item['publishedAt']})")

    # 3. 关键词匹配
    matched = match_keywords(all_items)
    print(f"\n命中关键词的条目: {len(matched)} 条")

    # 4. 加载历史 seen
    seen = load_seen()

    # 5. 过滤出新命中的（id 不在 seen 中）
    new_matched = [m for m in matched if m["id"] not in seen]
    print(f"其中新消息（id 不在 seen.json 中）: {len(new_matched)} 条")

    # 6. 推送
    if new_matched:
        title = "【汇川杯】发现设备外借相关新消息，速去官网！"
        body  = build_body(new_matched, all_items)
        send_notify(title, body)
    elif ALWAYS_NOTIFY:
        title = "汇川杯监控正常：暂无设备外借消息"
        body  = build_body([], all_items)
        send_notify(title, body)
    else:
        print("\n[提示] 无新命中消息，ALWAYS_NOTIFY 未开启，跳过推送。")

    # 7. 保存全部 id 到 seen.json
    all_ids = seen | {item["id"] for item in all_items}
    save_seen(all_ids)

    print("\n✓ 本次运行结束。")


if __name__ == "__main__":
    main()
