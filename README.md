# rules-tool

<p align="center">
  <a href="https://github.com/DDAICHICAO/rules-tool/actions/workflows/sync-rules.yml"><img alt="Sync Rules" src="https://github.com/DDAICHICAO/rules-tool/actions/workflows/sync-rules.yml/badge.svg?branch=main"></a>
  <img alt="Platforms" src="https://img.shields.io/badge/platforms-Surge%20%7C%20Quantumult%20X%20%7C%20Egern%20%7C%20sing--box%20%7C%20mihomo-2f6f6f">
  <img alt="License" src="https://img.shields.io/badge/license-MIT-blue">
</p>

自动拉取 [v2fly/domain-list-community](https://github.com/v2fly/domain-list-community) 上游规则并构建多客户端分流规则集，支持 **Surge**、**Quantumult X**、**Egern**、**sing-box** 与 **mihomo**。

> `main` 分支仅存放同步构建脚本与配置，**请通过下方对应的客户端产物分支订阅规则**。

## 订阅指南

| 客户端 | 产物分支 | 格式 | 支持的域名规则类型 |
| --- | --- | --- | --- |
| Surge | [`surge`](https://github.com/DDAICHICAO/rules-tool/tree/surge) | `.list` | 精确、后缀、关键词（不含正则） |
| Quantumult X | [`quanx`](https://github.com/DDAICHICAO/rules-tool/tree/quanx) | `.list` | 精确、后缀、关键词（不含正则） |
| Egern | [`egern`](https://github.com/DDAICHICAO/rules-tool/tree/egern) | `.yaml` | 精确、后缀、关键词、正则 |
| sing-box | [`sing-box`](https://github.com/DDAICHICAO/rules-tool/tree/sing-box) | `.srs` | 精确、后缀、关键词、正则 |
| mihomo | [`mihomo`](https://github.com/DDAICHICAO/rules-tool/tree/mihomo) | `.mrs` | 精确、后缀（不含关键词与通用正则） |

订阅地址格式：

```text
https://raw.githubusercontent.com/DDAICHICAO/rules-tool/{分支}/{domain|ip}/{名称}.{后缀}
```

- 各产物分支根目录下的 `README.md` 均自动生成完整的**产物清单**与实时条目数。
- 如需固定到特定快照版本，可将 `{分支}` 替换为该分支的指定 Commit SHA。

<details>
<summary>查看各客户端配置示例</summary>

**Surge**

```ini
[Rule]
RULE-SET,https://raw.githubusercontent.com/DDAICHICAO/rules-tool/surge/domain/cn.list,DIRECT
RULE-SET,https://raw.githubusercontent.com/DDAICHICAO/rules-tool/surge/domain/geolocation-!cn@cn.list,DIRECT
RULE-SET,https://raw.githubusercontent.com/DDAICHICAO/rules-tool/surge/domain/geolocation-!cn.list,PROXY
```

**Quantumult X**

```ini
[filter_remote]
https://raw.githubusercontent.com/DDAICHICAO/rules-tool/quanx/domain/cn.list, tag=CN, force-policy=direct, enabled=true
https://raw.githubusercontent.com/DDAICHICAO/rules-tool/quanx/domain/geolocation-!cn.list, tag=PROXY, force-policy=proxy, enabled=true
```

**Egern**

```yaml
rules:
  - rule_set:
      match: "https://raw.githubusercontent.com/DDAICHICAO/rules-tool/egern/domain/cn.yaml"
      policy: DIRECT
  - rule_set:
      match: "https://raw.githubusercontent.com/DDAICHICAO/rules-tool/egern/domain/geolocation-!cn.yaml"
      policy: PROXY
```

**sing-box**

```json
{
  "route": {
    "rule_set": [
      { "tag": "cn", "type": "remote", "format": "binary", "url": "https://raw.githubusercontent.com/DDAICHICAO/rules-tool/sing-box/domain/cn.srs" },
      { "tag": "geolocation-!cn", "type": "remote", "format": "binary", "url": "https://raw.githubusercontent.com/DDAICHICAO/rules-tool/sing-box/domain/geolocation-!cn.srs" }
    ]
  }
}
```

**mihomo**

```yaml
rule-providers:
  cn:
    type: http
    behavior: domain
    format: mrs
    url: https://raw.githubusercontent.com/DDAICHICAO/rules-tool/mihomo/domain/cn.mrs
    interval: 86400
  geolocation-!cn:
    type: http
    behavior: domain
    format: mrs
    url: https://raw.githubusercontent.com/DDAICHICAO/rules-tool/mihomo/domain/geolocation-!cn.mrs
    interval: 86400
```

</details>

## 常用规则说明

| 路径 | 内容说明 | 推荐策略 |
| --- | --- | --- |
| `domain/cn` | 中国大陆域名（合并 `tld-cn` 与 `geolocation-cn`） | 直连 |
| `domain/geolocation-!cn` | 境外常用域名合集 | 代理 |
| `domain/geolocation-!cn@cn` | 境外服务在中国大陆可直连的域名 | 直连（置于 `geolocation-!cn` 之前） |
| `domain/{service}` | 主流服务域名（`apple`、`google`、`microsoft`、`openai`、`anthropic`、`github`、`telegram`、`youtube` 等） | 按需分流 |
| `domain/{service}@cn` | 对应服务在大陆可直连的域名（`apple@cn`、`google@cn`、`microsoft@cn`、`steam@cn`） | 直连（置于对应服务规则之前） |
| `domain/category-ai-chat-!cn` | 境外主流 AI 对话服务域名合集 | 代理 |
| `domain/category-ads-all` | 常见广告与追踪域名合集 | 拒绝 |
| `domain/private` | 局域网与保留域名 | 直连 |
| `ip/cn` | 中国大陆 IPv4 / IPv6 地址段（聚合 `china-operator-ip`、`17mon`、`chnroutes2`） | 直连 |
| `ip/private` | 局域网与保留地址段 | 直连 |
| `ip/apple`、`ip/google`、`ip/telegram` | 对应服务的 ASN 路由地址段（来源 `iptoasn`） | 按需分流 |

> **分流顺序提示**：带有 `@cn` 后缀的直连子集必须排列在对应代理规则之前，否则会被代理规则提前匹配。

## 自动更新机制

GitHub Actions 工作流（[`.github/workflows/sync-rules.yml`](.github/workflows/sync-rules.yml)）会：

1. 每 **6 小时**自动检查一次 `v2fly/domain-list-community` 最新提交（推送 `main` 分支或手动触发 `workflow_dispatch` 也会执行）。
2. 递归解析 `include:` 与 `@attr` 属性，执行规范化、去重与最小条目健康检查。
3. 使用官方最新版 `sing-box` 与 `mihomo` 编译器分别生成 `.srs` 和 `.mrs` 二进制规则，并生成 `surge` / `quanx` / `egern` 文本规则与各分支 `README.md`。
4. 仅当规则文件内容发生实质变更时，才向对应客户端产物分支创建提交并推送，避免无意义的历史提交。

## 目录结构

```text
.github/workflows/sync-rules.yml   定时同步、构建与分支发布工作流
config/rules.json                  需要同步与合并的上游域名规则清单及健康阈值
config/ip-rules.json               IP 上游数据源、ASN 列表与 CIDR 规则配置
sources/custom/domain/             可选的自维护域名规则（Surge 经典格式 .list）
sources/custom/ip/                 可选的自维护 IP CIDR 规则（.txt / .list）
scripts/v2fly_parser.py            v2fly/domain-list-community 完整语法递归解析器
scripts/ip_builder.py              IP CIDR 拉取、ASN 提取、聚合去重与渲染模块
scripts/build_rules.py             上游拉取、规范化、多客户端构建脚本
scripts/publish_branches.py        产物分支差异检测与自动推送脚本
tests/test_v2fly_parser.py         单元测试
```

## 自定义增减规则

- **增减上游规则**：编辑 [`config/rules.json`](config/rules.json)，在 `rules` 数组中添加任意 `v2fly/domain-list-community/data/` 下的列表名（支持多列表合并与 `@cn` 属性过滤）。
- **追加自定义规则**：在 `sources/custom/domain/` 下新建 `{名称}.list`（使用 `DOMAIN` / `DOMAIN-SUFFIX` / `DOMAIN-KEYWORD` / `DOMAIN-REGEX` 格式），同名会自动合并到上游规则中，新名称会生成独立规则文件。

## 本地运行与测试

```bash
# 运行单元测试
python -m unittest discover -s tests -v

# 拉取上游并构建本地文本规则（Windows / macOS / Linux 均可直接运行）
python scripts/build_rules.py

# 如已安装 sing-box 与 mihomo，可开启二进制编译
python scripts/build_rules.py --compile-binary
```

## 许可与来源

- 本仓库构建脚本与配置采用 [MIT License](LICENSE) 开源。
- 域名规则数据来源于 [v2fly/domain-list-community](https://github.com/v2fly/domain-list-community)（MIT License）。
