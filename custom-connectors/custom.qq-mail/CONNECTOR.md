# QQ Mail (custom.qq-mail)

QQ 邮箱经 IMAP/SMTP 全管理。Muse 无 QQ 连接器、保险库只支持 HTTPS 密钥，
故用 QQ 客户端授权码（16 位，非 QQ 密码，可在 QQ 设置里随时吊销）。

- 凭据：`~/workspace/custom-connectors/custom.qq-mail/qq-mail.secret`（连接器根目录，JSON `{"email","auth_code"}`，600，目录 700）。
  已排除出 Drive 全量备份（backup/state.json secret_exclude_paths）；
  muse-kit sync 按 .secret 扩展名排除。永不进聊天/仓库/邮件。
- 通道：沙箱直连 imap.qq.com:993 握手超时，IMAP 与 SMTP（smtp.qq.com:465）
  都必须经本地 mihomo 代理 127.0.0.1:7890 CONNECT 转发
  （2026-12-23 实测握手成功、服务器应答）。代理节点全挂时 QQ 邮箱也连不上。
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

## 凭据与通道细节

- 凭据文件绝对路径：`~/workspace/custom-connectors/custom.qq-mail/qq-mail.secret`
  （连接器根目录，不是 bin/），600，目录 700。这是本地 secret 例外，
  不走 dynamic_credentials。已排除出 Drive 全量备份
  （backup/state.json secret_exclude_paths）与 muse-kit sync（.secret 扩展名）；
  workspace 不是 git 仓库，若将来建仓必须先把 `*.secret` 写进 .gitignore
  并核对该文件未被跟踪。永不进聊天/仓库/邮件。
- 通道：IMAP（imap.qq.com:993）和 SMTP（smtp.qq.com:465）都经本地
  mihomo 代理 127.0.0.1:7890 CONNECT 转发。代理节点全挂时收发都连不上；
  先查代理再查授权码。
- 换授权码：替换 secret 后保持文件 600、目录 700，并跑 `check` 验证登录。

## 错误分流与防重复

- 助手所有失败都输出 `{"ok": false, "error": ...}` JSON 并以非零退出码结束，
  不抛 traceback。先看 error 类别：secret 缺失/JSON 坏/权限太开 →
  修 secret 文件；proxy CONNECT failed/连接超时 → 查 mihomo 代理与节点；
  IMAP/SMTP 登录失败（authentication failed）→ 授权码失效，按上面重新生成。
- `send` 超时结果未知：重发前先用 `list --folder "Sent Messages"`（或已发送
  文件夹）按收件人/主题核对是否已发出，确认没有再重发，防重复邮件。
- `trash`/`move` 先 copy 再标 `\Deleted`，只对本次 UID 做 UID EXPUNGE；
  服务器不支持 UIDPLUS 时不做全文件夹 expunge（会误删其他客户端标删的邮件），
  输出 `expunged: false` 并把源邮件留为已标删状态。copy 成功但标删失败时
  目标已有副本、源邮件保留，输出 failed 列表，不要直接重跑整批，
  先查目标文件夹确认副本再决定。
- `trash`/`move` 是破坏性操作：执行前向用户展示确切 UID 与目标文件夹并确认，
  批量 UID 尤其如此。

## 相关技能

- 用 `muse.skill_search` 找其他技能，用 `muse.connector_search` 找其他连接器。
