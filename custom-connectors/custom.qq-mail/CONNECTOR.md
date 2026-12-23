# QQ Mail (custom.qq-mail)

QQ 邮箱经 IMAP/SMTP 全管理。Muse 无 QQ 连接器、保险库只支持 HTTPS 密钥，
故用 QQ 客户端授权码（16 位，非 QQ 密码，可在 QQ 设置里随时吊销）。

- 凭据：`qq-mail.secret`（同目录，JSON `{"email","auth_code"}`，600，目录 700）。
  已排除出 Drive 全量备份（backup/state.json secret_exclude_paths）；
  muse-kit sync 按 .secret 扩展名排除。永不进聊天/仓库/邮件。
- 通道：沙箱直连 imap.qq.com:993 握手超时，必须经本地 mihomo 代理
  127.0.0.1:7890 CONNECT 转发（2026-12-23 实测握手成功、服务器应答）。
  代理节点全挂时 QQ 邮箱也连不上。
- 助手：`python3 ~/workspace/custom-connectors/custom.qq-mail/bin/qq_mail.py <cmd>`
  - `check` 登录验证 + 文件夹列表 + 收件箱总数/未读
  - `list [--folder INBOX] [--limit 20]` / `search <关键词>`
  - `get <uid>` 读正文（BODY.PEEK，不改已读状态）
  - `trash <uid...>` / `move <uid> <dest>`（先 copy 再删，回收站名自动兜底）
  - `send --to --subject --body-file` 经 smtp.qq.com:465 发信，
    发信前按邮件规矩给用户看确切收件人/主题/正文并确认。
- 授权码生成：QQ 邮箱网页版 设置 → 账号与安全 → POP3/IMAP/SMTP 服务 →
  开启 IMAP/SMTP → 验证（扫码/短信）→ 生成授权码。改 QQ 密码后授权码失效，
  重新生成并替换 qq-mail.secret。
