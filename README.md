# Surge 规则分支

本分支由 GitHub Actions 自动构建并推送，域名上游为 [v2fly/domain-list-community](https://github.com/v2fly/domain-list-community)（`5f39b26c07d3`），IP 上游聚合自 `china-operator-ip`、`17mon`、`chnroutes2` 与 `iptoasn`。

- **产物格式**：`.list`
- **支持域名规则类型**：精确、后缀、关键词（不含正则）
- **订阅地址格式**：`https://raw.githubusercontent.com/DDAICHICAO/rules-tool/surge/{domain|ip}/{名称}.list`

## 配置示例

```ini
[Rule]
RULE-SET,https://raw.githubusercontent.com/DDAICHICAO/rules-tool/surge/domain/cn.list,DIRECT
RULE-SET,https://raw.githubusercontent.com/DDAICHICAO/rules-tool/surge/ip/cn.list,DIRECT
RULE-SET,https://raw.githubusercontent.com/DDAICHICAO/rules-tool/surge/domain/geolocation-!cn.list,PROXY
```

## 产物清单

| 列表 | 条目数 |
| --- | ---: |
| `domain/anthropic.list` | 21 |
| `domain/apple-intelligence.list` | 5 |
| `domain/apple.list` | 1701 |
| `domain/apple@cn.list` | 302 |
| `domain/bahamut.list` | 5 |
| `domain/bilibili.list` | 53 |
| `domain/category-ads-all.list` | 909 |
| `domain/category-ai-chat-!cn.list` | 219 |
| `domain/cloudflare.list` | 76 |
| `domain/cn.list` | 8568 |
| `domain/discord.list` | 28 |
| `domain/disney.list` | 228 |
| `domain/epicgames.list` | 30 |
| `domain/facebook.list` | 397 |
| `domain/geolocation-!cn.list` | 25902 |
| `domain/geolocation-!cn@cn.list` | 1120 |
| `domain/github.list` | 66 |
| `domain/google-gemini.list` | 50 |
| `domain/google.list` | 1124 |
| `domain/google@cn.list` | 124 |
| `domain/hbo.list` | 65 |
| `domain/icloud.list` | 55 |
| `domain/instagram.list` | 74 |
| `domain/microsoft.list` | 765 |
| `domain/microsoft@cn.list` | 189 |
| `domain/netflix.list` | 24 |
| `domain/openai.list` | 24 |
| `domain/oracle.list` | 19 |
| `domain/paypal.list` | 245 |
| `domain/primevideo.list` | 24 |
| `domain/private.list` | 132 |
| `domain/reddit.list` | 12 |
| `domain/speedtest.list` | 20 |
| `domain/spotify.list` | 28 |
| `domain/steam.list` | 61 |
| `domain/steam@cn.list` | 17 |
| `domain/telegram.list` | 21 |
| `domain/tiktok.list` | 40 |
| `domain/twitter.list` | 24 |
| `domain/whatsapp.list` | 11 |
| `domain/xai.list` | 5 |
| `domain/youtube.list` | 178 |
| `ip/apple.list` | 21 |
| `ip/cn.list` | 10432 |
| `ip/google.list` | 1067 |
| `ip/private.list` | 18 |
| `ip/telegram.list` | 12 |

## 许可与来源

- 构建脚本与项目文档见 [main 分支](https://github.com/DDAICHICAO/rules-tool/tree/main)。
- 域名规则来源于 [v2fly/domain-list-community](https://github.com/v2fly/domain-list-community)（MIT License）。
