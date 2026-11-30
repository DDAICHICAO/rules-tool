# mihomo 规则分支

本分支由 GitHub Actions 自动构建并推送，域名上游为 [v2fly/domain-list-community](https://github.com/v2fly/domain-list-community)（`5f39b26c07d3`），IP 上游聚合自 `china-operator-ip`、`17mon`、`chnroutes2` 与 `iptoasn`。

- **产物格式**：`.mrs`
- **支持域名规则类型**：精确、后缀（不含关键词与通用正则）
- **订阅地址格式**：`https://raw.githubusercontent.com/DDAICHICAO/rules-tool/mihomo/{domain|ip}/{名称}.mrs`

## 配置示例

```yaml
rule-providers:
  cn:
    type: http
    behavior: domain
    format: mrs
    url: https://raw.githubusercontent.com/DDAICHICAO/rules-tool/mihomo/domain/cn.mrs
    interval: 86400
  cn-ip:
    type: http
    behavior: ipcidr
    format: mrs
    url: https://raw.githubusercontent.com/DDAICHICAO/rules-tool/mihomo/ip/cn.mrs
    interval: 86400
```

## 产物清单

| 列表 | 条目数 |
| --- | ---: |
| `domain/anthropic.mrs` | 21 |
| `domain/apple-intelligence.mrs` | 5 |
| `domain/apple.mrs` | 1701 |
| `domain/apple@cn.mrs` | 302 |
| `domain/bahamut.mrs` | 5 |
| `domain/bilibili.mrs` | 53 |
| `domain/category-ads-all.mrs` | 909 |
| `domain/category-ai-chat-!cn.mrs` | 219 |
| `domain/cloudflare.mrs` | 76 |
| `domain/cn.mrs` | 8568 |
| `domain/discord.mrs` | 28 |
| `domain/disney.mrs` | 228 |
| `domain/epicgames.mrs` | 30 |
| `domain/facebook.mrs` | 397 |
| `domain/geolocation-!cn.mrs` | 25902 |
| `domain/geolocation-!cn@cn.mrs` | 1120 |
| `domain/github.mrs` | 66 |
| `domain/google-gemini.mrs` | 50 |
| `domain/google.mrs` | 1124 |
| `domain/google@cn.mrs` | 124 |
| `domain/hbo.mrs` | 65 |
| `domain/icloud.mrs` | 55 |
| `domain/instagram.mrs` | 74 |
| `domain/microsoft.mrs` | 765 |
| `domain/microsoft@cn.mrs` | 189 |
| `domain/netflix.mrs` | 24 |
| `domain/openai.mrs` | 24 |
| `domain/oracle.mrs` | 19 |
| `domain/paypal.mrs` | 245 |
| `domain/primevideo.mrs` | 24 |
| `domain/private.mrs` | 132 |
| `domain/reddit.mrs` | 12 |
| `domain/speedtest.mrs` | 20 |
| `domain/spotify.mrs` | 28 |
| `domain/steam.mrs` | 61 |
| `domain/steam@cn.mrs` | 17 |
| `domain/telegram.mrs` | 21 |
| `domain/tiktok.mrs` | 40 |
| `domain/twitter.mrs` | 24 |
| `domain/whatsapp.mrs` | 11 |
| `domain/xai.mrs` | 5 |
| `domain/youtube.mrs` | 178 |
| `ip/apple.mrs` | 21 |
| `ip/cn.mrs` | 10432 |
| `ip/google.mrs` | 1067 |
| `ip/private.mrs` | 18 |
| `ip/telegram.mrs` | 12 |

## 许可与来源

- 构建脚本与项目文档见 [main 分支](https://github.com/DDAICHICAO/rules-tool/tree/main)。
- 域名规则来源于 [v2fly/domain-list-community](https://github.com/v2fly/domain-list-community)（MIT License）。
