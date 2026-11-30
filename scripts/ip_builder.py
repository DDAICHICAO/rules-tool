#!/usr/bin/env python3
"""IP CIDR 规则拉取、ASN 提取、聚合去重与多客户端渲染模块。"""

from __future__ import annotations

import gzip
import ipaddress
import urllib.request
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Sequence, Set, Tuple, Union


IPNetwork = Union[ipaddress.IPv4Network, ipaddress.IPv6Network]


def fetch_url_bytes(url: str, timeout: int = 120) -> bytes:
    """下载上游数据文件。"""
    req = urllib.request.Request(url, headers={"User-Agent": "rules-tool-sync/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def parse_cidr_lines(lines: Iterable[str]) -> Tuple[List[ipaddress.IPv4Network], List[ipaddress.IPv6Network]]:
    """解析纯文本 CIDR 列表（忽略注释与空行，兼容 IP-CIDR,x.x.x.x/n 格式）。"""
    v4: List[ipaddress.IPv4Network] = []
    v6: List[ipaddress.IPv6Network] = []
    for raw in lines:
        line = raw.split("#", 1)[0].strip()
        if not line:
            continue
        if "," in line:
            parts = [p.strip() for p in line.split(",")]
            if parts[0].upper() in ("IP-CIDR", "IP-CIDR6", "IP6-CIDR") and len(parts) >= 2:
                line = parts[1]
            else:
                continue
        try:
            net = ipaddress.ip_network(line, strict=False)
        except ValueError:
            continue
        if isinstance(net, ipaddress.IPv4Network):
            v4.append(net)
        else:
            v6.append(net)
    return v4, v6


def collapse_cidrs(
    v4_nets: Iterable[ipaddress.IPv4Network],
    v6_nets: Iterable[ipaddress.IPv6Network],
) -> Dict[str, List[str]]:
    """合并重叠/相邻的 IPv4 与 IPv6 CIDR 并返回排序后的字符串列表。"""
    collapsed_v4 = [str(n) for n in ipaddress.collapse_addresses(v4_nets)]
    collapsed_v6 = [str(n) for n in ipaddress.collapse_addresses(v6_nets)]
    return {"ipv4": collapsed_v4, "ipv6": collapsed_v6}


def extract_asn_ranges_v4(
    raw_tsv_gz: bytes, target_asns: Set[int]
) -> Dict[int, List[ipaddress.IPv4Network]]:
    """从 iptoasn ip2asn-v4-u32.tsv.gz 中按 ASN 提取 IPv4 网段。"""
    result: Dict[int, List[ipaddress.IPv4Network]] = {asn: [] for asn in target_asns}
    text = gzip.decompress(raw_tsv_gz).decode("utf-8", errors="replace")
    for line in text.splitlines():
        if not line:
            continue
        parts = line.split("\t")
        if len(parts) < 3:
            continue
        try:
            asn = int(parts[2])
        except ValueError:
            continue
        if asn not in target_asns:
            continue
        try:
            start_ip = ipaddress.IPv4Address(int(parts[0]))
            end_ip = ipaddress.IPv4Address(int(parts[1]))
        except ValueError:
            continue
        if start_ip <= end_ip:
            result[asn].extend(ipaddress.summarize_address_range(start_ip, end_ip))
    return result


def extract_asn_ranges_v6(
    raw_tsv_gz: bytes, target_asns: Set[int]
) -> Dict[int, List[ipaddress.IPv6Network]]:
    """从 iptoasn ip2asn-v6.tsv.gz 中按 ASN 提取 IPv6 网段。"""
    result: Dict[int, List[ipaddress.IPv6Network]] = {asn: [] for asn in target_asns}
    text = gzip.decompress(raw_tsv_gz).decode("utf-8", errors="replace")
    for line in text.splitlines():
        if not line:
            continue
        parts = line.split("\t")
        if len(parts) < 3:
            continue
        try:
            asn = int(parts[2])
        except ValueError:
            continue
        if asn not in target_asns:
            continue
        try:
            start_ip = ipaddress.IPv6Address(parts[0])
            end_ip = ipaddress.IPv6Address(parts[1])
        except ValueError:
            continue
        if start_ip <= end_ip:
            result[asn].extend(ipaddress.summarize_address_range(start_ip, end_ip))
    return result


def resolve_ip_rules(
    ip_config: dict,
    custom_ip_dir: Optional[Path] = None,
) -> Dict[str, Dict[str, List[str]]]:
    """根据 config/ip-rules.json 拉取并聚合全部 IP 规则。"""
    upstreams = ip_config.get("upstreams", {})
    rules_cfg = ip_config.get("rules", [])

    # 1. 统计需要拉取的文本源和 ASN 集合
    needed_text_sources: Set[str] = set()
    needed_asns: Set[int] = set()
    for r in rules_cfg:
        needed_text_sources.update(r.get("sources", []))
        needed_asns.update(int(a) for a in r.get("asns", []))

    parsed_sources: Dict[str, Tuple[List[ipaddress.IPv4Network], List[ipaddress.IPv6Network]]] = {}
    for src_name in sorted(needed_text_sources):
        src_cfg = upstreams[src_name]
        raw = fetch_url_bytes(src_cfg["url"])
        v4, v6 = parse_cidr_lines(raw.decode("utf-8", errors="replace").splitlines())
        total = len(v4) + len(v6)
        min_entries = int(src_cfg.get("min_entries", 1))
        if total < min_entries:
            raise ValueError(
                f"IP 上游 {src_name!r} 健康检查失败：条目数 {total} 小于阈值 {min_entries}"
            )
        parsed_sources[src_name] = (v4, v6)

    asn_v4_map: Dict[int, List[ipaddress.IPv4Network]] = {}
    asn_v6_map: Dict[int, List[ipaddress.IPv6Network]] = {}
    if needed_asns:
        if "iptoasn-ipv4" in upstreams:
            raw_v4 = fetch_url_bytes(upstreams["iptoasn-ipv4"]["url"])
            asn_v4_map = extract_asn_ranges_v4(raw_v4, needed_asns)
        if "iptoasn-ipv6" in upstreams:
            raw_v6 = fetch_url_bytes(upstreams["iptoasn-ipv6"]["url"])
            asn_v6_map = extract_asn_ranges_v6(raw_v6, needed_asns)

    canonical_ips: Dict[str, Dict[str, List[str]]] = {}
    for r in rules_cfg:
        name = r["name"]
        v4_all: List[ipaddress.IPv4Network] = []
        v6_all: List[ipaddress.IPv6Network] = []

        for src_name in r.get("sources", []):
            s_v4, s_v6 = parsed_sources[src_name]
            v4_all.extend(s_v4)
            v6_all.extend(s_v6)

        if r.get("static_cidrs"):
            st_v4, st_v6 = parse_cidr_lines(r["static_cidrs"])
            v4_all.extend(st_v4)
            v6_all.extend(st_v6)

        for asn in r.get("asns", []):
            asn_int = int(asn)
            v4_all.extend(asn_v4_map.get(asn_int, []))
            v6_all.extend(asn_v6_map.get(asn_int, []))

        collapsed = collapse_cidrs(v4_all, v6_all)
        total = len(collapsed["ipv4"]) + len(collapsed["ipv6"])
        min_entries = int(r.get("min_entries", 1))
        if total < min_entries:
            raise ValueError(
                f"IP 规则 {name!r} 健康检查失败：条目数 {total} 小于阈值 {min_entries}"
            )
        canonical_ips[name] = collapsed

    # 2. 合并可选的自维护 IP 规则（sources/custom/ip/*.txt 或 *.list）
    if custom_ip_dir and custom_ip_dir.is_dir():
        custom_files = sorted(
            list(custom_ip_dir.glob("*.txt")) + list(custom_ip_dir.glob("*.list"))
        )
        for cf in custom_files:
            name = cf.stem
            c_v4, c_v6 = parse_cidr_lines(cf.read_text(encoding="utf-8").splitlines())
            if not c_v4 and not c_v6:
                continue
            if name in canonical_ips:
                base_v4, base_v6 = parse_cidr_lines(
                    canonical_ips[name]["ipv4"] + canonical_ips[name]["ipv6"]
                )
                canonical_ips[name] = collapse_cidrs(base_v4 + c_v4, base_v6 + c_v6)
            else:
                canonical_ips[name] = collapse_cidrs(c_v4, c_v6)

    return canonical_ips


def render_surge_ip(cidrs: Dict[str, List[str]]) -> Tuple[str, int]:
    """渲染 Surge IP .list（IP-CIDR / IP-CIDR6 + no-resolve）。"""
    lines: List[str] = [f"IP-CIDR,{c},no-resolve" for c in cidrs["ipv4"]]
    lines.extend(f"IP-CIDR6,{c},no-resolve" for c in cidrs["ipv6"])
    content = "\n".join(lines) + ("\n" if lines else "")
    return content, len(lines)


def render_quanx_ip(name: str, cidrs: Dict[str, List[str]]) -> Tuple[str, int]:
    """渲染 Quantumult X IP .list（IP-CIDR / IP6-CIDR + tag）。"""
    lines: List[str] = [f"IP-CIDR,{c},{name}" for c in cidrs["ipv4"]]
    lines.extend(f"IP6-CIDR,{c},{name}" for c in cidrs["ipv6"])
    content = "\n".join(lines) + ("\n" if lines else "")
    return content, len(lines)


def render_egern_ip(cidrs: Dict[str, List[str]]) -> Tuple[str, int]:
    """渲染 Egern IP .yaml（no_resolve + ip_cidr_set / ip_cidr6_set）。"""
    sections: List[str] = ["no_resolve: true"]
    total = 0
    if cidrs["ipv4"]:
        total += len(cidrs["ipv4"])
        sections.append(
            "\n".join(["ip_cidr_set:"] + [f"  - '{c}'" for c in cidrs["ipv4"]])
        )
    if cidrs["ipv6"]:
        total += len(cidrs["ipv6"])
        sections.append(
            "\n".join(["ip_cidr6_set:"] + [f"  - '{c}'" for c in cidrs["ipv6"]])
        )
    if total == 0:
        return "", 0
    return "\n\n".join(sections) + "\n", total


def render_singbox_ip_source(cidrs: Dict[str, List[str]]) -> Tuple[Optional[dict], int]:
    """生成 sing-box rule-set v3 IP 源 JSON 对象。"""
    all_cidrs: Sequence[str] = cidrs["ipv4"] + cidrs["ipv6"]
    if not all_cidrs:
        return None, 0
    return {"version": 3, "rules": [{"ip_cidr": list(all_cidrs)}]}, len(all_cidrs)


def render_mihomo_ip_text(cidrs: Dict[str, List[str]]) -> Tuple[str, int]:
    """生成 mihomo ipcidr text 源文件。"""
    all_cidrs = cidrs["ipv4"] + cidrs["ipv6"]
    content = "\n".join(all_cidrs) + ("\n" if all_cidrs else "")
    return content, len(all_cidrs)
