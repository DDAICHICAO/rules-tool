#!/usr/bin/env python3
"""v2fly/domain-list-community 规则语法解析器。

完整支持 data/ 目录下的以下语法：
- domain:example.com 或裸域名 example.com（后缀匹配）
- full:example.com（精确匹配）
- keyword:example（关键词匹配）
- regexp:...（正则匹配）
- include:other-list [@attr ...]（递归引用并支持属性过滤）
- 行尾属性 @attr（例如 @cn、@!cn、@ads）以及行内 # 注释
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Set, Tuple


RULE_TYPES = ("domain", "domain_suffix", "domain_keyword", "domain_regex")


@dataclass(frozen=True)
class RuleEntry:
    """单条规范化域名规则及其属性集合。"""

    rule_type: str  # domain | domain_suffix | domain_keyword | domain_regex
    value: str
    attrs: frozenset[str] = frozenset()


def _strip_comment(line: str) -> str:
    """移除行内 # 注释并去除首尾空白。"""
    if "#" in line:
        line = line.split("#", 1)[0]
    return line.strip()


def _normalize_value(rule_type: str, raw_value: str) -> str:
    """规范化规则值：非正则类型统一转为小写并去掉末尾点号。"""
    value = raw_value.strip()
    if rule_type in ("domain", "domain_suffix"):
        return value.lower().rstrip(".")
    if rule_type == "domain_keyword":
        return value.lower()
    return value


def _parse_selector(selector: str) -> Tuple[str, List[str]]:
    """解析规则选择器，例如 'apple@cn' -> ('apple', ['cn'])。"""
    parts = [p.strip() for p in selector.split("@") if p.strip()]
    if not parts:
        raise ValueError(f"无效的规则选择器: {selector!r}")
    return parts[0], [attr.lower() for attr in parts[1:]]


def _matches_attrs(entry_attrs: frozenset[str], required_attrs: Iterable[str]) -> bool:
    """判断条目属性是否满足全部筛选条件。

    支持：
    - 'cn'：必须包含属性 'cn'
    - '!cn'：包含显式属性 '!cn' 或不包含属性 'cn'（仅在显式匹配失败时由调用方区分；
      按照 v2fly domain-list-community 约定，属性列表中可能同时存在显式 '@!cn'）。
    """
    for req in required_attrs:
        if req.startswith("-"):
            forbidden = req[1:]
            if forbidden in entry_attrs:
                return False
        else:
            if req not in entry_attrs:
                return False
    return True


class V2FlyDataParser:
    """递归解析 v2fly/domain-list-community/data 目录。"""

    def __init__(self, data_dir: Path) -> None:
        self.data_dir = Path(data_dir)
        if not self.data_dir.is_dir():
            raise FileNotFoundError(f"未找到 v2fly data 目录: {self.data_dir}")
        self._cache: Dict[str, List[RuleEntry]] = {}

    def available_lists(self) -> List[str]:
        """返回 data 目录中所有可用的规则文件名列表。"""
        return sorted(
            p.name for p in self.data_dir.iterdir() if p.is_file() and not p.name.startswith(".")
        )

    def parse_list(self, name: str, _stack: Optional[Set[str]] = None) -> List[RuleEntry]:
        """递归解析指定列表文件，返回保留属性的规则条目列表。"""
        key = name.strip()
        if key in self._cache:
            return self._cache[key]

        stack = set() if _stack is None else set(_stack)
        if key in stack:
            return []
        stack.add(key)

        file_path = self.data_dir / key
        if not file_path.is_file():
            raise FileNotFoundError(f"未找到上游规则文件: {file_path}")

        entries: List[RuleEntry] = []
        raw_lines = file_path.read_text(encoding="utf-8").splitlines()

        for line_no, raw_line in enumerate(raw_lines, start=1):
            cleaned = _strip_comment(raw_line)
            if not cleaned:
                continue

            tokens = cleaned.split()
            head = tokens[0]
            attrs: Set[str] = set()
            for tok in tokens[1:]:
                if tok.startswith("@") and len(tok) > 1:
                    attrs.add(tok[1:].lower())
            frozen_attrs = frozenset(attrs)

            if head.startswith("include:"):
                target_name = head[len("include:") :].strip()
                if not target_name:
                    continue
                included = self.parse_list(target_name, _stack=stack)
                if frozen_attrs:
                    # 在 v2fly 中，include:xxx @attr 表示仅引入带有指定属性的条目
                    # 或附加属性；按 v2fly main.go 规则，include 后的 @attr 是过滤条件
                    for item in included:
                        if _matches_attrs(item.attrs, frozen_attrs):
                            entries.append(item)
                else:
                    entries.extend(included)
                continue

            if head.startswith("full:"):
                rule_type = "domain"
                raw_val = head[len("full:") :]
            elif head.startswith("domain:"):
                rule_type = "domain_suffix"
                raw_val = head[len("domain:") :]
            elif head.startswith("keyword:"):
                rule_type = "domain_keyword"
                raw_val = head[len("keyword:") :]
            elif head.startswith("regexp:"):
                rule_type = "domain_regex"
                raw_val = head[len("regexp:") :]
            elif ":" in head:
                # 忽略未知前缀（保留向前兼容）
                continue
            else:
                rule_type = "domain_suffix"
                raw_val = head

            val = _normalize_value(rule_type, raw_val)
            if not val:
                continue
            entries.append(RuleEntry(rule_type=rule_type, value=val, attrs=frozen_attrs))

        self._cache[key] = entries
        return entries

    def resolve_selector(self, selector: str) -> List[RuleEntry]:
        """根据选择器（支持 'name' 或 'name@attr'）解析规则条目。"""
        base_name, required_attrs = _parse_selector(selector)
        entries = self.parse_list(base_name)
        if not required_attrs:
            return entries
        return [item for item in entries if _matches_attrs(item.attrs, required_attrs)]

    def resolve_sources(self, selectors: Iterable[str]) -> Dict[str, List[str]]:
        """合并多个选择器并按类型去重、排序，返回规范化字典。"""
        buckets: Dict[str, Set[str]] = {t: set() for t in RULE_TYPES}
        for selector in selectors:
            for item in self.resolve_selector(selector):
                buckets[item.rule_type].add(item.value)

        return {t: sorted(buckets[t]) for t in RULE_TYPES}


def parse_custom_surge_file(file_path: Path) -> Dict[str, List[str]]:
    """解析自维护的 Surge 经典格式域名规则文件（支持 DOMAIN / DOMAIN-SUFFIX / DOMAIN-KEYWORD / DOMAIN-REGEX）。"""
    buckets: Dict[str, Set[str]] = {t: set() for t in RULE_TYPES}
    mapping = {
        "DOMAIN": "domain",
        "DOMAIN-SUFFIX": "domain_suffix",
        "DOMAIN-KEYWORD": "domain_keyword",
        "DOMAIN-REGEX": "domain_regex",
    }
    for raw_line in file_path.read_text(encoding="utf-8").splitlines():
        cleaned = _strip_comment(raw_line)
        if not cleaned:
            continue
        parts = [p.strip() for p in cleaned.split(",", 2)]
        if len(parts) < 2:
            continue
        rule_type = mapping.get(parts[0].upper())
        if not rule_type:
            continue
        val = _normalize_value(rule_type, parts[1])
        if val:
            buckets[rule_type].add(val)
    return {t: sorted(buckets[t]) for t in RULE_TYPES}
