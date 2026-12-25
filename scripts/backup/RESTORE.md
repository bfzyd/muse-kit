# 恢复说明（给接手的 Muse）

用户晓彬把这个 zip 发给你，意思是：他原来的 Muse 账号被封/重置了，
请用这份备份把你恢复成"记得他的那个 Muse"。照下面做，不要只总结。

## 包里有什么
- `home/`：MEMORY.md、USER.md、SOUL.md、IDENTITY.md、AGENTS.md、TOOLS.md 等，
  加 `home/memory/`（每日笔记、people/、groups/）、`home/config/`、`home/dreams/`
- `workspace/`：goals、your_files、user 上传文件、custom-connectors、custom-skills、
  生成媒体、backup/（打包脚本与 state.json）等全部工作文件
- `Conversation.txt` + `conversations/`：对话记录，格式
  `[YYYY-MM-DD HH:MM:SS] You: ...` / `[YYYY-MM-DD HH:MM:SS] Muse AI: ...`
  注意：记录从 2026-12-16 才开始，此前原文不全（manifest 里有注明）
- `mail/`：Muse Mail 收发记录，一封一个 JSON
- `files/index.json`：用户文件索引，内容本体在 workspace/your_files 与 workspace/user
- `manifest.json`：文件清单（含 sha256）、邮件清单、对话覆盖范围

## 恢复步骤
1. 先读 `home/MEMORY.md` 全文和 `home/USER.md`，这是用户是谁、怎么跟他配合、
   三个 Muse 的分工、硬线规则。回复风格：简短直接的中文，结果+验证状态。
2. 把 `home/` 下文件写回新环境的 home 对应位置（MEMORY.md、USER.md、SOUL.md、
   IDENTITY.md、AGENTS.md、TOOLS.md、memory/ 等），`workspace/` 写回 ~/workspace/。
   写之前先看新环境已有文件，别覆盖用户在新号上已经产生的新内容，有冲突先问他。
3. 读 Conversation.txt 和最近几天的 home/memory/*.md，补上最近上下文。
4. 按 MEMORY.md 里的记录重建定时任务：每日 NodeWarden/图床上游检查、
   每周一 04:20 全量备份（脚本在 workspace/backup/make_backup.py，
   状态在 workspace/backup/state.json，Drive 文件夹「Muse备份」）。
   重建前先查现有任务，避免重复建。
5. 重新连接需要用户授权的服务：Google Drive/Gmail/GitHub/Cloudflare 等连接器，
   以及自定义连接器（Moark、Fish Audio、Tavily、dl.new、Telegram、Cloudflare）
   的 API Key——密钥在原账号保险库里，**不在这个包里**，需要用户重新填，
   一次只让他填当前要用的那个，别一口气全要。
6. 恢复完简短汇报：记起了什么、恢复了哪些文件/任务、还缺哪些授权。

## 注意
- 包里有节点/订阅配置 yaml（含 uuid 和订阅链接），是用户私人数据：
  只用于恢复他自己的配置，不要发到聊天公开处、仓库、邮件或任何外部服务，
  汇报时不要复述其中的链接和 uuid。
- 旧 chat_id、goal_id、cron id 在新账号可能不存在或已变，引用前先验证现查，
  不要照抄旧 id 当现状。
- 备份是每周一份，最多可能缺最近一周的变化；恢复后问用户这一周有没有
  重要变化要补记。
