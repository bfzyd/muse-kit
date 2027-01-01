# 恢复说明（给接手的 Muse）

用户把这个 zip 发给你，意思是：他原来的 Muse 账号被封/重置了，
请用这份备份把你恢复成"记得他的那个 Muse"。照下面做，不要只总结。

## 包里有什么
- `home/`：MEMORY.md、USER.md、SOUL.md、IDENTITY.md、AGENTS.md、TOOLS.md 等，
  加 `home/memory/`（每日笔记、people/、groups/）、`home/config/skills.yaml` 与
  `home/config/home.yaml`（config 只含这两个文件）、`home/dreams/`、`home/.ssh/`
  （含 SSH 私钥，见注意段密级）
- `workspace/`：goals、your_files、user 上传文件、custom-connectors、custom-skills、
  生成媒体、backup/（打包脚本与 state.json）等工作文件；不含 agents/（运行快照）、
  system/、scheduler/、backup/out/ 与缓存目录，这些恢复时不用找
- `Conversation.txt` + `conversations/`：对话记录，格式
  `[YYYY-MM-DD HH:MM:SS] You: ...` / `[YYYY-MM-DD HH:MM:SS] Muse AI: ...`
  注意：记录从 2026-12-16 才开始，此前原文不全（manifest 里有注明）
- `mail/`：Muse Mail 收发记录，一封一个 JSON
- `files/index.json`：用户文件索引，内容本体在 workspace/your_files 与 workspace/user
- `manifest.json`：文件清单（含 sha256）、邮件清单、对话覆盖范围

## 恢复步骤
1. 先读 `home/MEMORY.md` 全文和 `home/USER.md`，这是用户是谁、怎么跟他配合、
   三个 Muse 的分工、硬线规则。再读 `workspace/notes/craft-card.md` 总入口
   （含「六亲不认自救口子」与「历史拒绝复盘」）和 `home/TOOLS.md` 本机速查。
   回复风格：简短直接的中文，结果+验证状态。
2. 先验包：`unzip -t` 完整性检查，再对 manifest.json 的文件数与抽查几个
   sha256，确认包没损坏再写回。把 `home/` 下文件写回新环境的 home 对应位置
   （MEMORY.md、USER.md、SOUL.md、IDENTITY.md、AGENTS.md、TOOLS.md、memory/ 等），
   `workspace/` 写回 ~/workspace/。另把 zip 根的 `conversations/`、`mail/`
   回填到 `~/workspace/backup/conversations/`、`~/workspace/backup/mail/`
   （打包脚本的 staging 在那里，不回填下一轮备份会丢旧聊天/旧邮件）。
   `home/.ssh/` 写回 ~/.ssh/ 后 `chmod 700 ~/.ssh`、私钥 `chmod 600`；
   新环境已有 .ssh 时先合并、冲突先问用户，不要直接覆盖。
   写之前先看新环境已有文件，别覆盖用户在新号上已经产生的新内容，有冲突先问他。
3. 读 Conversation.txt 和最近几天的 home/memory/*.md，补上最近上下文。
4. 重建自建定时任务共 5 个（定义副本在 `workspace/goals/*/crons/`，
   照抄内容用 cron 工具重建，不要改定义文件冒充生效；系统任务不用建）：
   NodeWarden/图床上游检查（每日约 10:13）、muse-kit 每日同步（约 10:23）、
   三号项目每日巡检（约 11:38）、每周一 04:20 全量备份
   （脚本 workspace/backup/make_backup.py 只把 zip 写到 workspace/backup/out/，
   状态 workspace/backup/state.json；上传 Drive「Muse备份」文件夹、只留最近
   4 份是定时任务 wrapper 的活，重建时要把上传一步也写进任务定义，
   不能只跑打包脚本）、看门狗状态每小时刷新。
   重建前先查现有任务避免重复；先新建通知旁聊「<通知旁聊名>」，
   各任务投递改到新旁聊，主动通知偏好按 MEMORY 重设。
5. 包内含明文密钥类文件：SSH 私钥（home/.ssh/）、节点/订阅类配置等都在包里
   （用户 2026-12-30 决定，方便快速复活），整包按最高密级保管、绝不分享。
   个别文件被 state.json 的 secret_exclude_paths 排除（如 QQ 邮箱授权码），
   那些不在包里，恢复时需用户重新提供。平台侧的 Google Drive/Gmail/GitHub 等
   OAuth 连接器、自定义连接器（Moark、Fish Audio、Tavily、dl.new、Telegram、
   Cloudflare、Keenable）的 API Key、Secure Vault 网站登录同样不在文件里，
   一次只让他填当前要用的那个，别一口气全要。
   另外包外重建：副手/执行号互联重新配对并重设分享规则（旧 id 全作废）、
   跟踪目标按 workspace/goals/ 与 MEMORY 重建、自动审批+mihomo 按
   workspace/muse-team-kit/start.md 重装（订阅/配置原件需用户提供）、
   home-init 钩子与看门狗状态 Space 重建、头像按 MEMORY 形象描述重设、
   手机重新配对。完整清单见手艺卡 P16「全新账号复活清单」。
6. 恢复完简短汇报：记起了什么、恢复了哪些文件/任务、还缺哪些授权；
   再问用户备份之后有没有重要变化要补记。

## 注意
- 包里含 SSH 私钥、节点/订阅类配置等明文密钥，是用户私人数据，整包绝不分享：
  只用于恢复他自己的配置，不要发到聊天公开处、仓库、邮件或任何外部服务，
  汇报时不要复述其中的链接和 uuid。
- 旧 chat_id、goal_id、cron id 在新账号可能不存在或已变，引用前先验证现查，
  不要照抄旧 id 当现状。
- 备份是每周一份，最多可能缺最近一周的变化；恢复后问用户这一周有没有
  重要变化要补记。
