#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""同花顺 iFinD 债券 MCP 客户端：批量抓取债券中债估值。

数据来源：同花顺 iFinD MCP 服务 hexin-ifind-ds-bond-mcp 的 bond_market_data 工具，
返回字段：估价收益率(%)（中债）、估价净价（中债）、日间估价全价（中债）。

MCP 地址：https://api-mcp.51ifind.com:8643/ds-mcp-servers/hexin-ifind-ds-bond-mcp

Token 读取顺序：
1. 环境变量 IFIND_MCP_TOKEN
2. ~/.joycode/config.toml 中 [mcp_servers.ifind-bond.http_headers] 的 Authorization

用法示例：
    python3 scripts/ifind_bond_mcp.py --codes 273067.SH,082680657.IB \
        --start 20261216 --end 20261222 --out out.csv
"""
import argparse
import csv
import json
import os
import ssl
import sys
import urllib.request
from pathlib import Path

try:
    import tomllib
except ImportError:  # Python < 3.11
    tomllib = None

MCP_URL = "https://api-mcp.51ifind.com:8643/ds-mcp-servers/hexin-ifind-ds-bond-mcp"
PROTOCOL_VERSION = "2025-03-26"


def get_token() -> str:
    token = os.environ.get("IFIND_MCP_TOKEN", "").strip()
    if token:
        return token
    cfg = Path.home() / ".joycode" / "config.toml"
    if cfg.exists() and tomllib is not None:
        with open(cfg, "rb") as f:
            data = tomllib.load(f)
        srv = data.get("mcp_servers", {}).get("ifind-bond", {})
        token = (srv.get("http_headers", {}).get("Authorization", "") or "").strip()
        if token:
            return token
    raise SystemExit("未找到 iFinD MCP Token：请设置环境变量 IFIND_MCP_TOKEN，或检查 ~/.joycode/config.toml")


class IFindBondMCP:
    def __init__(self, token: str, url: str = MCP_URL):
        self.url = url
        self.token = token
        self.session_id = None
        self._next_id = 1
        self._ctx = ssl.create_default_context()
        self._ctx.check_hostname = False
        self._ctx.verify_mode = ssl.CERT_NONE
        self._initialize()

    def _post(self, payload: dict):
        headers = {
            "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream",
            "Authorization": self.token,
        }
        if self.session_id:
            headers["Mcp-Session-Id"] = self.session_id
        req = urllib.request.Request(self.url, data=json.dumps(payload).encode("utf-8"),
                                     headers=headers, method="POST")
        resp = urllib.request.urlopen(req, timeout=120, context=self._ctx)
        sid = resp.headers.get("Mcp-Session-Id")
        if sid:
            self.session_id = sid
        raw = resp.read().decode("utf-8", "ignore")
        return raw

    def _initialize(self):
        raw = self._post({
            "jsonrpc": "2.0", "id": self._next_id, "method": "initialize",
            "params": {"protocolVersion": PROTOCOL_VERSION, "capabilities": {},
                       "clientInfo": {"name": "abs-toolbox", "version": "1.0"}},
        })
        self._next_id += 1
        data = json.loads(raw)
        if "error" in data:
            raise RuntimeError(f"MCP initialize 失败: {data['error']}")
        try:
            self._post({"jsonrpc": "2.0", "method": "notifications/initialized"})
        except Exception:
            pass

    def call_tool(self, name: str, arguments: dict) -> dict:
        raw = self._post({
            "jsonrpc": "2.0", "id": self._next_id, "method": "tools/call",
            "params": {"name": name, "arguments": arguments},
        })
        self._next_id += 1
        data = json.loads(raw)
        if "error" in data:
            raise RuntimeError(f"MCP tools/call 失败: {data['error']}")
        content = data["result"]["content"][0]["text"]
        return json.loads(content)


def _clean(cell: str) -> str:
    return cell.replace("\\t", "").strip()


def parse_markdown_table(answer: str):
    lines = [l.strip() for l in answer.splitlines() if l.strip().startswith("|")]
    if len(lines) < 3:
        return [], []
    headers = [c.strip() for c in lines[0].strip("|").split("|")]
    rows = []
    for line in lines[2:]:
        cells = [_clean(c) for c in line.strip("|").split("|")]
        if len(cells) != len(headers):
            continue
        rows.append(dict(zip(headers, cells)))
    return headers, rows


def normalize_rows(headers, rows):
    def find(*keys):
        for h in headers:
            if all(k in h for k in keys):
                return h
        return None
    c_code = find("证券代码")
    c_name = find("证券简称")
    c_date = find("日期")
    c_ytm = find("估价收益率", "中债")
    c_clean = find("估价净价", "中债")
    c_full = find("日间估价全价", "中债")
    out = []
    for r in rows:
        d = r.get(c_date, "")
        if len(d) == 8 and d.isdigit():
            d = f"{d[:4]}-{d[4:6]}-{d[6:]}"
        out.append({
            "日期": d,
            "证券代码": r.get(c_code, ""),
            "证券简称": r.get(c_name, ""),
            "中债估值收益率(%)": r.get(c_ytm, "") if c_ytm else "",
            "中债估值净价(元)": r.get(c_clean, "") if c_clean else "",
            "中债估值全价(元)": r.get(c_full, "") if c_full else "",
        })
    out.sort(key=lambda x: (x["证券代码"], x["日期"]))
    return out


def fetch_bond_valuation(codes, start: str, end: str, batch_size: int = 4):
    """批量抓取中债估值；代码与日期格式 YYYYMMDD。"""
    client = IFindBondMCP(get_token())
    all_rows = []
    for i in range(0, len(codes), batch_size):
        batch = codes[i:i + batch_size]
        query = f"{'、'.join(batch)}在{start}-{end}的估价收益率(%)（中债）、估价净价（中债）、日间估价全价（中债）"
        res = client.call_tool("bond_market_data", {"query": query})
        if res.get("code") != 1:
            raise RuntimeError(f"iFinD 查询失败: {res.get('msg')} | {query}")
        answer = res.get("data", {}).get("answer", "")
        headers, rows = parse_markdown_table(answer)
        all_rows.extend(normalize_rows(headers, rows))
    return all_rows


def main():
    ap = argparse.ArgumentParser(description="同花顺 iFinD 债券 MCP：抓取中债估值")
    ap.add_argument("--codes", required=True, help="债券代码，逗号分隔，如 273067.SH,082680657.IB")
    ap.add_argument("--start", required=True, help="开始日期 YYYYMMDD")
    ap.add_argument("--end", required=True, help="结束日期 YYYYMMDD")
    ap.add_argument("--out", help="输出 CSV 路径")
    args = ap.parse_args()
    codes = [c.strip() for c in args.codes.split(",") if c.strip()]
    rows = fetch_bond_valuation(codes, args.start, args.end)
    if args.out:
        with open(args.out, "w", encoding="utf-8-sig", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            w.writeheader(); w.writerows(rows)
    print(f"共 {len(rows)} 行：{len(codes)} 只债券 × {args.start}-{args.end}")
    for r in rows:
        print(f"{r['日期']} {r['证券代码']:<12} {r['证券简称']:<22} "
              f"收益率={r['中债估值收益率(%)'] or '-':<8} 净价={r['中债估值净价(元)'] or '-'}")


if __name__ == "__main__":
    main()
