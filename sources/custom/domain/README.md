# 自定义域名规则目录

在此目录下新增 `.list` 文件即可补充自定义域名规则（采用 Surge 经典格式）：

```text
DOMAIN,example.com
DOMAIN-SUFFIX,example.org
DOMAIN-KEYWORD,mykeyword
DOMAIN-REGEX,^foo-[0-9]+\.example\.net$
```

- 如果文件名与 `config/rules.json` 中的某条规则同名（例如 `openai.list`），构建时会自动与上游规则合并去重。
- 如果为新名称（例如 `my-custom.list`），会自动作为独立规则发布到所有客户端分支。
