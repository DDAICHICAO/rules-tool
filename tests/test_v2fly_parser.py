#!/usr/bin/env python3
"""v2fly 解析器与多客户端构建流程单元测试。"""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "scripts"))

from build_rules import (  # noqa: E402
    build_all,
    render_egern,
    render_mihomo_text,
    render_quanx,
    render_singbox_source,
    render_surge,
)
from ip_builder import (  # noqa: E402
    collapse_cidrs,
    parse_cidr_lines,
    render_egern_ip,
    render_mihomo_ip_text,
    render_quanx_ip,
    render_singbox_ip_source,
    render_surge_ip,
)
from v2fly_parser import V2FlyDataParser, parse_custom_surge_file  # noqa: E402


class TestV2FlyParserAndBuilder(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.data_dir = self.root / "data"
        self.data_dir.mkdir(parents=True, exist_ok=True)

        (self.data_dir / "base").write_text(
            "\n".join(
                [
                    "# 基础测试规则",
                    "example.com",
                    "domain:Sub.Example.Org. # 行内注释",
                    "full:API.Example.Com @cn",
                    "keyword:tracker @ads",
                    "regexp:^chat-[0-9]+\\.example\\.net$",
                ]
            )
            + "\n",
            encoding="utf-8",
        )
        (self.data_dir / "child").write_text(
            "\n".join(
                [
                    "include:base",
                    "extra.cn @cn",
                    "include:child # 防止循环引用导致死循环",
                ]
            )
            + "\n",
            encoding="utf-8",
        )
        (self.data_dir / "cn-only").write_text(
            "include:base @cn\n",
            encoding="utf-8",
        )

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_recursive_include_and_attr_filter(self) -> None:
        parser = V2FlyDataParser(self.data_dir)
        all_rules = parser.resolve_sources(["child"])
        self.assertEqual(all_rules["domain"], ["api.example.com"])
        self.assertEqual(
            all_rules["domain_suffix"],
            ["example.com", "extra.cn", "sub.example.org"],
        )
        self.assertEqual(all_rules["domain_keyword"], ["tracker"])
        self.assertEqual(all_rules["domain_regex"], [r"^chat-[0-9]+\.example\.net$"])

        cn_subset = parser.resolve_sources(["child@cn"])
        self.assertEqual(cn_subset["domain"], ["api.example.com"])
        self.assertEqual(cn_subset["domain_suffix"], ["extra.cn"])
        self.assertEqual(cn_subset["domain_keyword"], [])

        inc_attr = parser.resolve_sources(["cn-only"])
        self.assertEqual(inc_attr["domain"], ["api.example.com"])
        self.assertEqual(inc_attr["domain_suffix"], [])

    def test_platform_renderers(self) -> None:
        rules = {
            "domain": ["api.example.com"],
            "domain_suffix": ["example.com"],
            "domain_keyword": ["tracker"],
            "domain_regex": [r"^chat-[0-9]+\.example\.net$"],
        }

        surge_txt, surge_cnt = render_surge(rules)
        self.assertEqual(surge_cnt, 3)
        self.assertIn("DOMAIN-SUFFIX,example.com", surge_txt)
        self.assertIn("DOMAIN,api.example.com", surge_txt)
        self.assertIn("DOMAIN-KEYWORD,tracker", surge_txt)

        qx_txt, qx_cnt = render_quanx("demo", rules)
        self.assertEqual(qx_cnt, 3)
        self.assertIn("HOST-SUFFIX,example.com,demo", qx_txt)
        self.assertIn("HOST,api.example.com,demo", qx_txt)

        eg_txt, eg_cnt = render_egern(rules)
        self.assertEqual(eg_cnt, 4)
        self.assertIn("domain_regex_set:", eg_txt)

        sb_obj, sb_cnt = render_singbox_source(rules)
        self.assertEqual(sb_cnt, 4)
        self.assertEqual(sb_obj["version"], 3)

        mh_txt, mh_cnt = render_mihomo_text(rules)
        self.assertEqual(mh_cnt, 2)
        self.assertEqual(mh_txt.splitlines(), ["api.example.com", "+.example.com"])

    def test_custom_surge_file_and_build_all(self) -> None:
        custom_dir = self.root / "custom"
        custom_dir.mkdir()
        (custom_dir / "child.list").write_text(
            "DOMAIN,custom.example.com\nDOMAIN-SUFFIX,MyCustom.Dev\n",
            encoding="utf-8",
        )
        parsed = parse_custom_surge_file(custom_dir / "child.list")
        self.assertEqual(parsed["domain"], ["custom.example.com"])
        self.assertEqual(parsed["domain_suffix"], ["mycustom.dev"])

        cfg_path = self.root / "rules.json"
        cfg_path.write_text(
            json.dumps(
                {
                    "upstream": {"repo": "local", "branch": "master"},
                    "rules": [
                        {"name": "child", "sources": ["child"], "min_entries": 2},
                        {"name": "child@cn", "sources": ["child@cn"], "min_entries": 1},
                    ],
                }
            ),
            encoding="utf-8",
        )
        out_dir = self.root / "out"
        manifest = build_all(
            config_path=cfg_path,
            output_dir=out_dir,
            upstream_dir=self.root,
            custom_dir=custom_dir,
            repo_slug="DDAICHICAO/rules-tool",
            compile_binary=False,
            singbox_bin="nonexistent-singbox-bin",
            mihomo_bin="nonexistent-mihomo-bin",
        )
        self.assertEqual(manifest["rule_count"], 2)
        self.assertTrue((out_dir / "dist" / "surge" / "domain" / "child.list").is_file())
        self.assertTrue((out_dir / "dist" / "quanx" / "domain" / "child.list").is_file())
        self.assertTrue((out_dir / "dist" / "egern" / "domain" / "child.yaml").is_file())
        self.assertTrue((out_dir / "dist" / "surge" / "README.md").is_file())
        surge_content = (out_dir / "dist" / "surge" / "domain" / "child.list").read_text(
            encoding="utf-8"
        )
        self.assertIn("DOMAIN,custom.example.com", surge_content)
        self.assertIn("DOMAIN-SUFFIX,mycustom.dev", surge_content)

    def test_ip_collapse_and_renderers(self) -> None:
        v4, v6 = parse_cidr_lines(
            [
                "192.168.0.0/25",
                "192.168.0.128/25",
                "IP-CIDR,10.0.0.0/8,no-resolve",
                "IP-CIDR6,fc00::/7,no-resolve",
                "# 注释",
            ]
        )
        collapsed = collapse_cidrs(v4, v6)
        self.assertEqual(collapsed["ipv4"], ["10.0.0.0/8", "192.168.0.0/24"])
        self.assertEqual(collapsed["ipv6"], ["fc00::/7"])

        surge_txt, surge_cnt = render_surge_ip(collapsed)
        self.assertEqual(surge_cnt, 3)
        self.assertIn("IP-CIDR,192.168.0.0/24,no-resolve", surge_txt)
        self.assertIn("IP-CIDR6,fc00::/7,no-resolve", surge_txt)

        qx_txt, qx_cnt = render_quanx_ip("private", collapsed)
        self.assertEqual(qx_cnt, 3)
        self.assertIn("IP6-CIDR,fc00::/7,private", qx_txt)

        eg_txt, eg_cnt = render_egern_ip(collapsed)
        self.assertEqual(eg_cnt, 3)
        self.assertIn("no_resolve: true", eg_txt)
        self.assertIn("ip_cidr6_set:", eg_txt)

        sb_obj, sb_cnt = render_singbox_ip_source(collapsed)
        self.assertEqual(sb_cnt, 3)
        self.assertEqual(sb_obj["rules"][0]["ip_cidr"], ["10.0.0.0/8", "192.168.0.0/24", "fc00::/7"])

        mh_txt, mh_cnt = render_mihomo_ip_text(collapsed)
        self.assertEqual(mh_cnt, 3)
        self.assertEqual(mh_txt.splitlines(), ["10.0.0.0/8", "192.168.0.0/24", "fc00::/7"])


if __name__ == "__main__":
    unittest.main()
