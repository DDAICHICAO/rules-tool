#!/usr/bin/env python3
"""从 v2fly/domain-list-community 拉取规则并构建多客户端产物。

支持的客户端分支：
- surge    : domain/{name}.list  (DOMAIN / DOMAIN-SUFFIX / DOMAIN-KEYWORD)
- quanx    : domain/{name}.list  (HOST / HOST-SUFFIX / HOST-KEYWORD)
- egern    : domain/{name}.yaml  (domain_set / domain_suffix_set / domain_keyword_set / domain_regex_set)
- sing-box : domain/{name}.srs   (通过 sing-box rule-set compile 编译)
- mihomo   : domain/{name}.mrs   (通过 mihomo convert-ruleset domain text 编译)
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Dict, List, Optional, Tuple

SCRIPT_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from ip_builder import (
    render_egern_ip,
    render_mihomo_ip_text,
    render_quanx_ip,
    render_singbox_ip_source,
    render_surge_ip,
    resolve_ip_rules,
)
from v2fly_parser import RULE_TYPES, V2FlyDataParser, parse_custom_surge_file


ALL_PLATFORMS = ("surge", "quanx", "egern", "sing-box", "mihomo")
TEXT_PLATFORMS = ("surge", "quanx", "egern")
BINARY_PLATFORMS = ("sing-box", "mihomo")


def run_cmd(cmd: List[str], cwd: Optional[Path] = None) -> str:
    """执行外部命令并在失败时抛出详细异常。"""
    proc = subprocess.run(
        cmd,
        cwd=str(cwd) if cwd else None,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if proc.returncode != 0:
        raise RuntimeError(
            f"命令执行失败 ({proc.returncode}): {' '.join(cmd)}\n"
            f"STDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}"
        )
    return proc.stdout.strip()


def sync_upstream_repo(repo_url: str, branch: str, cache_dir: Path) -> Tuple[Path, str]:
    """浅克隆或更新 v2fly/domain-list-community 仓库，返回 (仓库路径, commit SHA)。"""
    cache_dir.parent.mkdir(parents=True, exist_ok=True)
    if (cache_dir / ".git").is_dir():
        run_cmd(["git", "fetch", "--depth", "1", "origin", branch], cwd=cache_dir)
        run_cmd(["git", "checkout", "-B", branch, "FETCH_HEAD"], cwd=cache_dir)
    else:
        if cache_dir.exists():
            shutil.rmtree(cache_dir)
        run_cmd(
            ["git", "clone", "--depth", "1", "--branch", branch, repo_url, str(cache_dir)]
        )
    commit_sha = run_cmd(["git", "rev-parse", "HEAD"], cwd=cache_dir)
    return cache_dir, commit_sha


def merge_rule_buckets(
    base: Dict[str, List[str]], extra: Dict[str, List[str]]
) -> Dict[str, List[str]]:
    """合并两个规范化规则字典并去重排序。"""
    merged: Dict[str, List[str]] = {}
    for t in RULE_TYPES:
        merged[t] = sorted(set(base.get(t, [])) | set(extra.get(t, [])))
    return merged


def render_surge(rules: Dict[str, List[str]]) -> Tuple[str, int]:
    """渲染 Surge .list 内容（不含正则）。"""
    lines: List[str] = []
    for v in rules["domain_suffix"]:
        lines.append(f"DOMAIN-SUFFIX,{v}")
    for v in rules["domain"]:
        lines.append(f"DOMAIN,{v}")
    for v in rules["domain_keyword"]:
        lines.append(f"DOMAIN-KEYWORD,{v}")
    content = "\n".join(lines) + ("\n" if lines else "")
    return content, len(lines)


def render_quanx(name: str, rules: Dict[str, List[str]]) -> Tuple[str, int]:
    """渲染 Quantumult X .list 内容（不含正则）。"""
    lines: List[str] = []
    for v in rules["domain_suffix"]:
        lines.append(f"HOST-SUFFIX,{v},{name}")
    for v in rules["domain"]:
        lines.append(f"HOST,{v},{name}")
    for v in rules["domain_keyword"]:
        lines.append(f"HOST-KEYWORD,{v},{name}")
    content = "\n".join(lines) + ("\n" if lines else "")
    return content, len(lines)


def _yaml_single_quote(value: str) -> str:
    """将字符串安全地转义为 YAML 单引号字面量。"""
    return "'" + value.replace("'", "''") + "'"


def render_egern(rules: Dict[str, List[str]]) -> Tuple[str, int]:
    """渲染 Egern .yaml 内容（支持精确、后缀、关键词、正则）。"""
    sections: List[str] = []
    mapping = [
        ("domain_set", rules["domain"]),
        ("domain_suffix_set", rules["domain_suffix"]),
        ("domain_keyword_set", rules["domain_keyword"]),
        ("domain_regex_set", rules["domain_regex"]),
    ]
    total = 0
    for key, values in mapping:
        if not values:
            continue
        total += len(values)
        block = [f"{key}:"] + [f"  - {_yaml_single_quote(v)}" for v in values]
        sections.append("\n".join(block))
    content = "\n\n".join(sections) + ("\n" if sections else "")
    return content, total


def render_singbox_source(rules: Dict[str, List[str]]) -> Tuple[Optional[dict], int]:
    """生成 sing-box rule-set v3 源 JSON 对象。"""
    rule_obj: Dict[str, List[str]] = {}
    total = 0
    for key in RULE_TYPES:
        values = rules[key]
        if values:
            rule_obj[key] = values
            total += len(values)
    if total == 0:
        return None, 0
    return {"version": 3, "rules": [rule_obj]}, total


def render_mihomo_text(rules: Dict[str, List[str]]) -> Tuple[str, int]:
    """生成 mihomo domain text 源文件（精确域名 + 后缀 +.domain，不含关键词与正则）。"""
    lines: List[str] = []
    for v in rules["domain"]:
        lines.append(v)
    for v in rules["domain_suffix"]:
        lines.append(f"+.{v}")
    content = "\n".join(lines) + ("\n" if lines else "")
    return content, len(lines)


def render_branch_readme(
    platform: str,
    repo_slug: str,
    upstream_sha: str,
    items: List[Tuple[str, int]],
) -> str:
    """生成各客户端产物分支的 README.md。"""
    meta = {
        "surge": {
            "title": "Surge 规则分支",
            "ext": "list",
            "types": "精确、后缀、关键词（不含正则）",
            "example": (
                "```ini\n"
                "[Rule]\n"
                f"RULE-SET,https://raw.githubusercontent.com/{repo_slug}/surge/domain/cn.list,DIRECT\n"
                f"RULE-SET,https://raw.githubusercontent.com/{repo_slug}/surge/ip/cn.list,DIRECT\n"
                f"RULE-SET,https://raw.githubusercontent.com/{repo_slug}/surge/domain/geolocation-!cn.list,PROXY\n"
                "```"
            ),
        },
        "quanx": {
            "title": "Quantumult X 规则分支",
            "ext": "list",
            "types": "精确、后缀、关键词（不含正则）",
            "example": (
                "```ini\n"
                "[filter_remote]\n"
                f"https://raw.githubusercontent.com/{repo_slug}/quanx/domain/cn.list, tag=CN-DOMAIN, force-policy=direct, enabled=true\n"
                f"https://raw.githubusercontent.com/{repo_slug}/quanx/ip/cn.list, tag=CN-IP, force-policy=direct, enabled=true\n"
                "```"
            ),
        },
        "egern": {
            "title": "Egern 规则分支",
            "ext": "yaml",
            "types": "精确、后缀、关键词、正则",
            "example": (
                "```yaml\n"
                "rules:\n"
                "  - rule_set:\n"
                f'      match: "https://raw.githubusercontent.com/{repo_slug}/egern/domain/cn.yaml"\n'
                "      policy: DIRECT\n"
                "  - rule_set:\n"
                f'      match: "https://raw.githubusercontent.com/{repo_slug}/egern/ip/cn.yaml"\n'
                "      policy: DIRECT\n"
                "```"
            ),
        },
        "sing-box": {
            "title": "sing-box 规则分支",
            "ext": "srs",
            "types": "精确、后缀、关键词、正则",
            "example": (
                "```json\n"
                "{\n"
                '  "route": {\n'
                '    "rule_set": [\n'
                f'      {{ "tag": "cn", "type": "remote", "format": "binary", "url": "https://raw.githubusercontent.com/{repo_slug}/sing-box/domain/cn.srs" }},\n'
                f'      {{ "tag": "cn-ip", "type": "remote", "format": "binary", "url": "https://raw.githubusercontent.com/{repo_slug}/sing-box/ip/cn.srs" }}\n'
                "    ]\n"
                "  }\n"
                "}\n"
                "```"
            ),
        },
        "mihomo": {
            "title": "mihomo 规则分支",
            "ext": "mrs",
            "types": "精确、后缀（不含关键词与通用正则）",
            "example": (
                "```yaml\n"
                "rule-providers:\n"
                "  cn:\n"
                "    type: http\n"
                "    behavior: domain\n"
                "    format: mrs\n"
                f"    url: https://raw.githubusercontent.com/{repo_slug}/mihomo/domain/cn.mrs\n"
                "    interval: 86400\n"
                "  cn-ip:\n"
                "    type: http\n"
                "    behavior: ipcidr\n"
                "    format: mrs\n"
                f"    url: https://raw.githubusercontent.com/{repo_slug}/mihomo/ip/cn.mrs\n"
                "    interval: 86400\n"
                "```"
            ),
        },
    }[platform]

    rows = "\n".join(f"| `{rel_path}` | {count} |" for rel_path, count in sorted(items))
    short_sha = upstream_sha[:12] if upstream_sha else "local"

    return (
        f"# {meta['title']}\n\n"
        f"本分支由 GitHub Actions 自动构建并推送，域名上游为 "
        f"[v2fly/domain-list-community](https://github.com/v2fly/domain-list-community)（`{short_sha}`），"
        "IP 上游聚合自 `china-operator-ip`、`17mon`、`chnroutes2` 与 `iptoasn`。\n\n"
        f"- **产物格式**：`.{meta['ext']}`\n"
        f"- **支持域名规则类型**：{meta['types']}\n"
        f"- **订阅地址格式**：`https://raw.githubusercontent.com/{repo_slug}/{platform}/{{domain|ip}}/{{名称}}.{meta['ext']}`\n\n"
        "## 配置示例\n\n"
        f"{meta['example']}\n\n"
        "## 产物清单\n\n"
        "| 列表 | 条目数 |\n"
        "| --- | ---: |\n"
        f"{rows}\n\n"
        "## 许可与来源\n\n"
        f"- 构建脚本与项目文档见 [main 分支](https://github.com/{repo_slug}/tree/main)。\n"
        "- 域名规则来源于 [v2fly/domain-list-community](https://github.com/v2fly/domain-list-community)（MIT License）。\n"
    )


def build_all(
    config_path: Path,
    output_dir: Path,
    upstream_dir: Optional[Path],
    custom_dir: Optional[Path],
    repo_slug: str,
    compile_binary: bool,
    singbox_bin: str,
    mihomo_bin: str,
    ip_config_path: Optional[Path] = None,
    custom_ip_dir: Optional[Path] = None,
) -> dict:
    """执行完整构建流程，返回 manifest 字典。"""
    config = json.loads(config_path.read_text(encoding="utf-8"))
    upstream_cfg = config["upstream"]
    default_min = int(config.get("default_min_entries", 1))

    if upstream_dir is None:
        cache_dir = output_dir / ".upstream" / "domain-list-community"
        repo_path, upstream_sha = sync_upstream_repo(
            upstream_cfg["repo"], upstream_cfg.get("branch", "master"), cache_dir
        )
    else:
        repo_path = upstream_dir
        if (repo_path / ".git").is_dir():
            upstream_sha = run_cmd(["git", "rev-parse", "HEAD"], cwd=repo_path)
        else:
            upstream_sha = "local"

    data_dir = repo_path / "data"
    parser = V2FlyDataParser(data_dir)

    canonical_rules: Dict[str, Dict[str, List[str]]] = {}
    for rule_cfg in config["rules"]:
        name = rule_cfg["name"]
        sources = rule_cfg["sources"]
        min_entries = int(rule_cfg.get("min_entries", default_min))
        resolved = parser.resolve_sources(sources)
        total = sum(len(resolved[t]) for t in RULE_TYPES)
        if total < min_entries:
            raise ValueError(
                f"规则 {name!r} 健康检查失败：条目数 {total} 小于阈值 {min_entries}"
            )
        canonical_rules[name] = resolved

    # 合并可选的自定义域名规则（sources/custom/domain/*.list）
    if custom_dir and custom_dir.is_dir():
        for custom_file in sorted(custom_dir.glob("*.list")):
            name = custom_file.stem
            custom_data = parse_custom_surge_file(custom_file)
            if sum(len(custom_data[t]) for t in RULE_TYPES) == 0:
                continue
            if name in canonical_rules:
                canonical_rules[name] = merge_rule_buckets(
                    canonical_rules[name], custom_data
                )
            else:
                canonical_rules[name] = custom_data

    dist_dir = output_dir / "dist"
    inter_dir = output_dir / "intermediate"
    if dist_dir.exists():
        shutil.rmtree(dist_dir)
    if inter_dir.exists():
        shutil.rmtree(inter_dir)

    has_singbox = shutil.which(singbox_bin) is not None
    has_mihomo = shutil.which(mihomo_bin) is not None
    if compile_binary:
        if not has_singbox:
            raise FileNotFoundError(f"启用二进制编译但未找到 sing-box 可执行文件: {singbox_bin}")
        if not has_mihomo:
            raise FileNotFoundError(f"启用二进制编译但未找到 mihomo 可执行文件: {mihomo_bin}")

    platform_items: Dict[str, List[Tuple[str, int]]] = {p: [] for p in ALL_PLATFORMS}

    for name, rules in sorted(canonical_rules.items()):
        # 1. Surge
        surge_content, surge_count = render_surge(rules)
        if surge_count > 0:
            rel = f"domain/{name}.list"
            out = dist_dir / "surge" / rel
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(surge_content, encoding="utf-8", newline="\n")
            platform_items["surge"].append((rel, surge_count))

        # 2. Quantumult X
        quanx_content, quanx_count = render_quanx(name, rules)
        if quanx_count > 0:
            rel = f"domain/{name}.list"
            out = dist_dir / "quanx" / rel
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(quanx_content, encoding="utf-8", newline="\n")
            platform_items["quanx"].append((rel, quanx_count))

        # 3. Egern
        egern_content, egern_count = render_egern(rules)
        if egern_count > 0:
            rel = f"domain/{name}.yaml"
            out = dist_dir / "egern" / rel
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(egern_content, encoding="utf-8", newline="\n")
            platform_items["egern"].append((rel, egern_count))

        # 4. sing-box
        sb_obj, sb_count = render_singbox_source(rules)
        if sb_obj is not None and sb_count > 0:
            src_json = inter_dir / "sing-box" / "domain" / f"{name}.json"
            src_json.parent.mkdir(parents=True, exist_ok=True)
            src_json.write_text(
                json.dumps(sb_obj, ensure_ascii=False, indent=2) + "\n",
                encoding="utf-8",
                newline="\n",
            )
            if has_singbox:
                rel = f"domain/{name}.srs"
                out = dist_dir / "sing-box" / rel
                out.parent.mkdir(parents=True, exist_ok=True)
                run_cmd([singbox_bin, "rule-set", "compile", str(src_json), "-o", str(out)])
                platform_items["sing-box"].append((rel, sb_count))

        # 5. mihomo
        mh_content, mh_count = render_mihomo_text(rules)
        if mh_count > 0:
            src_txt = inter_dir / "mihomo" / "domain" / f"{name}.txt"
            src_txt.parent.mkdir(parents=True, exist_ok=True)
            src_txt.write_text(mh_content, encoding="utf-8", newline="\n")
            if has_mihomo:
                rel = f"domain/{name}.mrs"
                out = dist_dir / "mihomo" / rel
                out.parent.mkdir(parents=True, exist_ok=True)
                run_cmd(
                    [mihomo_bin, "convert-ruleset", "domain", "text", str(src_txt), str(out)]
                )
                platform_items["mihomo"].append((rel, mh_count))

    # 构建 IP 规则（如配置了 ip-rules.json）
    canonical_ips: Dict[str, Dict[str, List[str]]] = {}
    if ip_config_path and ip_config_path.is_file():
        ip_cfg = json.loads(ip_config_path.read_text(encoding="utf-8"))
        canonical_ips = resolve_ip_rules(ip_cfg, custom_ip_dir=custom_ip_dir)

    for name, cidrs in sorted(canonical_ips.items()):
        # 1. Surge IP
        surge_content, surge_count = render_surge_ip(cidrs)
        if surge_count > 0:
            rel = f"ip/{name}.list"
            out = dist_dir / "surge" / rel
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(surge_content, encoding="utf-8", newline="\n")
            platform_items["surge"].append((rel, surge_count))

        # 2. Quantumult X IP
        quanx_content, quanx_count = render_quanx_ip(name, cidrs)
        if quanx_count > 0:
            rel = f"ip/{name}.list"
            out = dist_dir / "quanx" / rel
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(quanx_content, encoding="utf-8", newline="\n")
            platform_items["quanx"].append((rel, quanx_count))

        # 3. Egern IP
        egern_content, egern_count = render_egern_ip(cidrs)
        if egern_count > 0:
            rel = f"ip/{name}.yaml"
            out = dist_dir / "egern" / rel
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(egern_content, encoding="utf-8", newline="\n")
            platform_items["egern"].append((rel, egern_count))

        # 4. sing-box IP
        sb_obj, sb_count = render_singbox_ip_source(cidrs)
        if sb_obj is not None and sb_count > 0:
            src_json = inter_dir / "sing-box" / "ip" / f"{name}.json"
            src_json.parent.mkdir(parents=True, exist_ok=True)
            src_json.write_text(
                json.dumps(sb_obj, ensure_ascii=False, indent=2) + "\n",
                encoding="utf-8",
                newline="\n",
            )
            if has_singbox:
                rel = f"ip/{name}.srs"
                out = dist_dir / "sing-box" / rel
                out.parent.mkdir(parents=True, exist_ok=True)
                run_cmd([singbox_bin, "rule-set", "compile", str(src_json), "-o", str(out)])
                platform_items["sing-box"].append((rel, sb_count))

        # 5. mihomo IP
        mh_content, mh_count = render_mihomo_ip_text(cidrs)
        if mh_count > 0:
            src_txt = inter_dir / "mihomo" / "ip" / f"{name}.txt"
            src_txt.parent.mkdir(parents=True, exist_ok=True)
            src_txt.write_text(mh_content, encoding="utf-8", newline="\n")
            if has_mihomo:
                rel = f"ip/{name}.mrs"
                out = dist_dir / "mihomo" / rel
                out.parent.mkdir(parents=True, exist_ok=True)
                run_cmd(
                    [mihomo_bin, "convert-ruleset", "ipcidr", "text", str(src_txt), str(out)]
                )
                platform_items["mihomo"].append((rel, mh_count))

    # 为有产物的平台生成分支 README.md
    built_platforms: Dict[str, dict] = {}
    for platform in ALL_PLATFORMS:
        items = platform_items[platform]
        if not items:
            continue
        readme = render_branch_readme(platform, repo_slug, upstream_sha, items)
        readme_path = dist_dir / platform / "README.md"
        readme_path.write_text(readme, encoding="utf-8", newline="\n")
        built_platforms[platform] = {
            "files": len(items),
            "total_entries": sum(c for _, c in items),
        }

    manifest = {
        "upstream_repo": upstream_cfg["repo"],
        "upstream_sha": upstream_sha,
        "rule_count": len(canonical_rules),
        "ip_rule_count": len(canonical_ips),
        "platforms": built_platforms,
    }
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    return manifest


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="拉取 v2fly/domain-list-community 并构建多客户端分流规则"
    )
    parser.add_argument(
        "--config",
        type=Path,
        default=REPO_ROOT / "config" / "rules.json",
        help="规则配置文件路径",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=REPO_ROOT / ".output",
        help="构建产物输出目录",
    )
    parser.add_argument(
        "--upstream-dir",
        type=Path,
        default=None,
        help="本地已克隆的 domain-list-community 目录（省略则自动拉取）",
    )
    parser.add_argument(
        "--custom-dir",
        type=Path,
        default=REPO_ROOT / "sources" / "custom" / "domain",
        help="自维护 Surge 格式域名规则目录",
    )
    parser.add_argument(
        "--repo-slug",
        type=str,
        default=os.environ.get("GITHUB_REPOSITORY", "DDAICHICAO/rules-tool"),
        help="目标 GitHub 仓库 owner/repo，用于生成订阅链接",
    )
    parser.add_argument(
        "--compile-binary",
        action="store_true",
        help="要求必须编译 sing-box (.srs) 与 mihomo (.mrs) 二进制规则，缺少编译器时报错",
    )
    parser.add_argument(
        "--singbox-bin",
        type=str,
        default=os.environ.get("SINGBOX_BIN", "sing-box"),
        help="sing-box 可执行文件名或路径",
    )
    parser.add_argument(
        "--mihomo-bin",
        type=str,
        default=os.environ.get("MIHOMO_BIN", "mihomo"),
        help="mihomo 可执行文件名或路径",
    )
    parser.add_argument(
        "--ip-config",
        type=Path,
        default=REPO_ROOT / "config" / "ip-rules.json",
        help="IP 规则配置文件路径",
    )
    parser.add_argument(
        "--custom-ip-dir",
        type=Path,
        default=REPO_ROOT / "sources" / "custom" / "ip",
        help="自维护 IP CIDR 规则目录",
    )
    parser.add_argument(
        "--skip-ip",
        action="store_true",
        help="跳过 IP 规则拉取与构建",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    manifest = build_all(
        config_path=args.config,
        output_dir=args.output,
        upstream_dir=args.upstream_dir,
        custom_dir=args.custom_dir,
        repo_slug=args.repo_slug,
        compile_binary=args.compile_binary,
        singbox_bin=args.singbox_bin,
        mihomo_bin=args.mihomo_bin,
        ip_config_path=None if args.skip_ip else args.ip_config,
        custom_ip_dir=None if args.skip_ip else args.custom_ip_dir,
    )
    print(json.dumps(manifest, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
