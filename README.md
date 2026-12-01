# Egern 规则分支

本分支由 GitHub Actions 自动构建并推送，域名上游为 [v2fly/domain-list-community](https://github.com/v2fly/domain-list-community)（`929dd312c562`），IP 上游聚合自 `china-operator-ip`、`17mon`、`chnroutes2` 与 `iptoasn`。

- **产物格式**：`.yaml`
- **支持域名规则类型**：精确、后缀、关键词、正则
- **订阅地址格式**：`https://raw.githubusercontent.com/DDAICHICAO/rules-tool/egern/{domain|ip}/{名称}.yaml`

## 配置示例

```yaml
rules:
  - rule_set:
      match: "https://raw.githubusercontent.com/DDAICHICAO/rules-tool/egern/domain/cn.yaml"
      policy: DIRECT
  - rule_set:
      match: "https://raw.githubusercontent.com/DDAICHICAO/rules-tool/egern/ip/cn.yaml"
      policy: DIRECT
```

## 产物清单

| 列表 | 条目数 |
| --- | ---: |
| `domain/anthropic.yaml` | 21 |
| `domain/apple-intelligence.yaml` | 5 |
| `domain/apple-tvplus.yaml` | 8 |
| `domain/apple.yaml` | 1706 |
| `domain/apple@cn.yaml` | 302 |
| `domain/bahamut.yaml` | 5 |
| `domain/bilibili.yaml` | 53 |
| `domain/binance.yaml` | 45 |
| `domain/category-ads-all.yaml` | 910 |
| `domain/category-ai-chat-!cn.yaml` | 220 |
| `domain/category-pt.yaml` | 127 |
| `domain/cloudflare.yaml` | 76 |
| `domain/cn.yaml` | 8574 |
| `domain/cursor.yaml` | 5 |
| `domain/dazn.yaml` | 8 |
| `domain/deepseek.yaml` | 2 |
| `domain/discord.yaml` | 28 |
| `domain/disney.yaml` | 229 |
| `domain/dmm.yaml` | 18 |
| `domain/docker.yaml` | 6 |
| `domain/dropbox.yaml` | 25 |
| `domain/epicgames.yaml` | 33 |
| `domain/facebook.yaml` | 397 |
| `domain/geolocation-!cn.yaml` | 26066 |
| `domain/geolocation-!cn@cn.yaml` | 1127 |
| `domain/github-copilot.yaml` | 7 |
| `domain/github.yaml` | 66 |
| `domain/google-drive.yaml` | 6 |
| `domain/google-gemini.yaml` | 50 |
| `domain/google.yaml` | 1126 |
| `domain/google@cn.yaml` | 126 |
| `domain/hbo.yaml` | 65 |
| `domain/hulu.yaml` | 48 |
| `domain/icloud.yaml` | 56 |
| `domain/instagram.yaml` | 74 |
| `domain/linkedin.yaml` | 12 |
| `domain/mega.yaml` | 7 |
| `domain/microsoft.yaml` | 765 |
| `domain/microsoft@cn.yaml` | 189 |
| `domain/netflix.yaml` | 28 |
| `domain/nintendo.yaml` | 124 |
| `domain/npmjs.yaml` | 3 |
| `domain/onedrive.yaml` | 11 |
| `domain/openai.yaml` | 25 |
| `domain/oracle.yaml` | 19 |
| `domain/paypal.yaml` | 245 |
| `domain/perplexity.yaml` | 5 |
| `domain/pikpak.yaml` | 7 |
| `domain/playstation.yaml` | 5 |
| `domain/primevideo.yaml` | 24 |
| `domain/private.yaml` | 133 |
| `domain/reddit.yaml` | 12 |
| `domain/speedtest.yaml` | 21 |
| `domain/spotify.yaml` | 28 |
| `domain/steam.yaml` | 61 |
| `domain/steam@cn.yaml` | 18 |
| `domain/telegram.yaml` | 21 |
| `domain/tiktok.yaml` | 40 |
| `domain/twitch.yaml` | 35 |
| `domain/twitter.yaml` | 24 |
| `domain/whatsapp.yaml` | 11 |
| `domain/xai.yaml` | 5 |
| `domain/xbox.yaml` | 42 |
| `domain/youtube.yaml` | 178 |
| `ip/apple.yaml` | 21 |
| `ip/cn.yaml` | 10421 |
| `ip/google.yaml` | 1067 |
| `ip/private.yaml` | 18 |
| `ip/telegram.yaml` | 12 |

## 许可与来源

- 构建脚本与项目文档见 [main 分支](https://github.com/DDAICHICAO/rules-tool/tree/main)。
- 域名规则来源于 [v2fly/domain-list-community](https://github.com/v2fly/domain-list-community)（MIT License）。
