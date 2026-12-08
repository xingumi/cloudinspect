# -*- coding: utf-8 -*-
"""contract_diff.py —— 合并日用的接口结构比对工具。

用法一（推荐）：比对 mock fixtures 与真实后端抓下来的响应
    python scripts/contract_diff.py --fixtures mock/fixtures --captured captured

用法二：直接对真实后端拉 GET 接口，与 fixture 比对
    python scripts/contract_diff.py --fixtures mock/fixtures --base-url http://127.0.0.1:8000

只比结构（键名与嵌套层级），不比具体值。
退出码：0 全一致；1 有差异；2 参数或读取错误。
"""
import argparse
import json
import os
import sys
import urllib.request
import urllib.error

GET_ENDPOINTS = {
    "health.json": "/health",
    "inspections_list.json": "/api/inspections?limit=1",
}

SKIP_LIST_KEYS = {"items", "matches", "new_issues"}  # 数组只比第一个元素的形状


def shape(obj):
    """把任意 JSON 归一成结构描述。"""
    if isinstance(obj, dict):
        return {k: shape(v) for k, v in sorted(obj.items())}
    if isinstance(obj, list):
        if not obj:
            return ["<empty>"]
        return [shape(obj[0])]
    if isinstance(obj, bool):
        return "bool"
    if isinstance(obj, (int, float)):
        return "number"
    if obj is None:
        return "null"
    return "string"


def diff(exp, got, path="$"):
    """返回差异列表，每条是 (路径, 期望, 实际)。"""
    out = []
    if isinstance(exp, dict) and isinstance(got, dict):
        for k in exp:
            if k not in got:
                out.append((f"{path}.{k}", "存在", "缺失"))
            else:
                out += diff(exp[k], got[k], f"{path}.{k}")
        for k in got:
            if k not in exp:
                out.append((f"{path}.{k}", "不存在", "多出"))
        return out
    if isinstance(exp, list) and isinstance(got, list):
        if exp and got:
            return diff(exp[0], got[0], f"{path}[0]")
        if len(exp) != len(got):
            return [(path, f"数组形状 {exp}", f"数组形状 {got}")]
        return out
    if exp != got:
        out.append((path, exp, got))
    return out


def load(path):
    # utf-8-sig：兼容 Windows 记事本/PowerShell 写出带 BOM 的 JSON
    with open(path, encoding="utf-8-sig") as f:
        return json.load(f)


def fetch(base_url, path, timeout=10):
    url = base_url.rstrip("/") + path
    req = urllib.request.Request(url, headers={"Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def compare_pair(name, exp_raw, got_raw):
    problems = diff(shape(exp_raw), shape(got_raw))
    if not problems:
        print(f"  [OK]   {name}")
        return []
    print(f"  [DIFF] {name}  {len(problems)} 处")
    for p, e, g in problems[:12]:
        print(f"         {p}\n           期望: {e}\n           实际: {g}")
    if len(problems) > 12:
        print(f"         ... 还有 {len(problems) - 12} 处")
    return problems


def selftest():
    a = {"id": 1, "items": [{"x": 1, "y": True}], "meta": None}
    b = {"id": 2, "items": [{"x": 3, "y": False}], "meta": None}
    assert not diff(shape(a), shape(b)), "同结构应无差异"
    c = {"id": 1, "items": [{"x": 1}], "meta": None}
    d = diff(shape(a), shape(c))
    assert d and d[0][0].endswith("items[0].y"), f"应发现缺字段，实际 {d}"
    e = {"id": 1, "items": [{"x": 1, "y": True, "z": 0}], "meta": None}
    d2 = diff(shape(a), shape(e))
    assert any("多出" in str(x) for x in d2), "应发现多字段"
    print("selftest OK")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--fixtures")
    ap.add_argument("--captured")
    ap.add_argument("--base-url")
    ap.add_argument("--selftest", action="store_true")
    args = ap.parse_args()

    if args.selftest:
        selftest()
        return 0

    if not args.fixtures or (not args.captured and not args.base_url):
        ap.print_help()
        return 2

    total = []
    fx = args.fixtures

    if args.captured:
        print(f"比对目录：{fx}  vs  {args.captured}")
        names = sorted(n for n in os.listdir(fx) if n.endswith(".json"))
        if not names:
            print("fixtures 目录为空，退出")
            return 2
        for n in names:
            got_path = os.path.join(args.captured, n)
            if not os.path.exists(got_path):
                print(f"  [MISS] {n}  真实响应缺失")
                total.append((n, "missing"))
                continue
            total += [(n, p) for p in compare_pair(n, load(os.path.join(fx, n)), load(got_path))]

    if args.base_url:
        print(f"拉取真实接口：{args.base_url}")
        for fname, path in GET_ENDPOINTS.items():
            fpath = os.path.join(fx, fname)
            if not os.path.exists(fpath):
                print(f"  [SKIP] {fname} 无 fixture")
                continue
            try:
                got = fetch(args.base_url, path)
            except urllib.error.HTTPError as e:
                print(f"  [FAIL] {path} HTTP {e.code}")
                total.append((fname, f"HTTP {e.code}"))
                continue
            except Exception as e:
                print(f"  [FAIL] {path} {e}")
                total.append((fname, str(e)))
                continue
            total += [(fname, p) for p in compare_pair(f"{fname} <- {path}", load(fpath), got)]

    print()
    if total:
        print(f"结论：有 {len(total)} 处差异，先改错的一方再合并。")
        return 1
    print("结论：结构完全一致，可以合并。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
