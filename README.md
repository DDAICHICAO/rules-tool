# sing-box 规则分支

本分支由 GitHub Actions 自动构建并推送，域名上游为 [v2fly/domain-list-community](https://github.com/v2fly/domain-list-community)（`5f39b26c07d3`），IP 上游聚合自 `china-operator-ip`、`17mon`、`chnroutes2` 与 `iptoasn`。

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
| `domain/apple.srs` | 1701 |
| `domain/apple@cn.srs` | 302 |
| `domain/bahamut.srs` | 5 |
| `domain/bilibili.srs` | 53 |
| `domain/category-ads-all.srs` | 910 |
| `domain/category-ai-chat-!cn.srs` | 220 |
| `domain/cloudflare.srs` | 76 |
| `domain/cn.srs` | 8571 |
| `domain/discord.srs` | 28 |
| `domain/disney.srs` | 229 |
| `domain/epicgames.srs` | 33 |
| `domain/facebook.srs` | 397 |
| `domain/geolocation-!cn.srs` | 26060 |
| `domain/geolocation-!cn@cn.srs` | 1127 |
| `domain/github.srs` | 66 |
| `domain/google-gemini.srs` | 50 |
| `domain/google.srs` | 1126 |
| `domain/google@cn.srs` | 126 |
| `domain/hbo.srs` | 65 |
| `domain/icloud.srs` | 55 |
| `domain/instagram.srs` | 74 |
| `domain/microsoft.srs` | 765 |
| `domain/microsoft@cn.srs` | 189 |
| `domain/netflix.srs` | 28 |
| `domain/openai.srs` | 25 |
| `domain/oracle.srs` | 19 |
| `domain/paypal.srs` | 245 |
| `domain/primevideo.srs` | 24 |
| `domain/private.srs` | 133 |
| `domain/reddit.srs` | 12 |
| `domain/speedtest.srs` | 21 |
| `domain/spotify.srs` | 28 |
| `domain/steam.srs` | 61 |
| `domain/steam@cn.srs` | 17 |
| `domain/telegram.srs` | 21 |
| `domain/tiktok.srs` | 40 |
| `domain/twitter.srs` | 24 |
| `domain/whatsapp.srs` | 11 |
| `domain/xai.srs` | 5 |
| `domain/youtube.srs` | 178 |
| `ip/apple.srs` | 21 |
| `ip/cn.srs` | 10432 |
| `ip/google.srs` | 1067 |
| `ip/private.srs` | 18 |
| `ip/telegram.srs` | 12 |

## 许可与来源

- 构建脚本与项目文档见 [main 分支](https://github.com/DDAICHICAO/rules-tool/tree/main)。
- 域名规则来源于 [v2fly/domain-list-community](https://github.com/v2fly/domain-list-community)（MIT License）。
