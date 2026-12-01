# sing-box 规则分支

本分支由 GitHub Actions 自动构建并推送，域名上游为 [v2fly/domain-list-community](https://github.com/v2fly/domain-list-community)（`929dd312c562`），IP 上游聚合自 `china-operator-ip`、`17mon`、`chnroutes2` 与 `iptoasn`。

- **产物格式**：`.srs`
- **支持域名规则类型**：精确、后缀、关键词、正则
- **订阅地址格式**：`https://raw.githubusercontent.com/DDAICHICAO/rules-tool/sing-box/{domain|ip}/{名称}.srs`

## 配置示例

```json
{
  "route": {
    "rule_set": [
      { "tag": "cn", "type": "remote", "format": "binary", "url": "https://raw.githubusercontent.com/DDAICHICAO/rules-tool/sing-box/domain/cn.srs" },
      { "tag": "cn-ip", "type": "remote", "format": "binary", "url": "https://raw.githubusercontent.com/DDAICHICAO/rules-tool/sing-box/ip/cn.srs" }
    ]
  }
}
```

## 产物清单

| 列表 | 条目数 |
| --- | ---: |
| `domain/anthropic.srs` | 21 |
| `domain/apple-intelligence.srs` | 5 |
| `domain/apple-tvplus.srs` | 8 |
| `domain/apple.srs` | 1706 |
| `domain/apple@cn.srs` | 302 |
| `domain/bahamut.srs` | 5 |
| `domain/bilibili.srs` | 53 |
| `domain/binance.srs` | 45 |
| `domain/category-ads-all.srs` | 910 |
| `domain/category-ai-chat-!cn.srs` | 220 |
| `domain/category-pt.srs` | 127 |
| `domain/cloudflare.srs` | 76 |
| `domain/cn.srs` | 8574 |
| `domain/cursor.srs` | 5 |
| `domain/dazn.srs` | 8 |
| `domain/deepseek.srs` | 2 |
| `domain/discord.srs` | 28 |
| `domain/disney.srs` | 229 |
| `domain/dmm.srs` | 18 |
| `domain/docker.srs` | 6 |
| `domain/dropbox.srs` | 25 |
| `domain/epicgames.srs` | 33 |
| `domain/facebook.srs` | 397 |
| `domain/geolocation-!cn.srs` | 26066 |
| `domain/geolocation-!cn@cn.srs` | 1127 |
| `domain/github-copilot.srs` | 7 |
| `domain/github.srs` | 66 |
| `domain/google-drive.srs` | 6 |
| `domain/google-gemini.srs` | 50 |
| `domain/google.srs` | 1126 |
| `domain/google@cn.srs` | 126 |
| `domain/hbo.srs` | 65 |
| `domain/hulu.srs` | 48 |
| `domain/icloud.srs` | 56 |
| `domain/instagram.srs` | 74 |
| `domain/linkedin.srs` | 12 |
| `domain/mega.srs` | 7 |
| `domain/microsoft.srs` | 765 |
| `domain/microsoft@cn.srs` | 189 |
| `domain/netflix.srs` | 28 |
| `domain/nintendo.srs` | 124 |
| `domain/npmjs.srs` | 3 |
| `domain/onedrive.srs` | 11 |
| `domain/openai.srs` | 25 |
| `domain/oracle.srs` | 19 |
| `domain/paypal.srs` | 245 |
| `domain/perplexity.srs` | 5 |
| `domain/pikpak.srs` | 7 |
| `domain/playstation.srs` | 5 |
| `domain/primevideo.srs` | 24 |
| `domain/private.srs` | 133 |
| `domain/reddit.srs` | 12 |
| `domain/speedtest.srs` | 21 |
| `domain/spotify.srs` | 28 |
| `domain/steam.srs` | 61 |
| `domain/steam@cn.srs` | 18 |
| `domain/telegram.srs` | 21 |
| `domain/tiktok.srs` | 40 |
| `domain/twitch.srs` | 35 |
| `domain/twitter.srs` | 24 |
| `domain/whatsapp.srs` | 11 |
| `domain/xai.srs` | 5 |
| `domain/xbox.srs` | 42 |
| `domain/youtube.srs` | 178 |
| `ip/apple.srs` | 21 |
| `ip/cn.srs` | 10421 |
| `ip/google.srs` | 1067 |
| `ip/private.srs` | 18 |
| `ip/telegram.srs` | 12 |

## 许可与来源

- 构建脚本与项目文档见 [main 分支](https://github.com/DDAICHICAO/rules-tool/tree/main)。
- 域名规则来源于 [v2fly/domain-list-community](https://github.com/v2fly/domain-list-community)（MIT License）。
