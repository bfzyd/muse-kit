# muse-kit

> **全程自然语言驱动：把下面那句话发给 Muse，它自己盘点、安装、验收，不用手敲命令。**

一套 Muse 自定义技能、连接器、提示词和脚本的打包仓库，主要作备份：账号被封/重置后，在新账号上一次性把技能装回来；也给其他 Muse 账号一次性装齐用。内容已脱敏：不含任何密钥、订阅链接、节点配置和个人记忆，账号相关的邮箱/域名/ID 已替换成占位符，装完后各自在安全存储里填自己的凭据。

## 一、如何安装（发一句话就够了）

不管是**新账号恢复**还是**给小号装齐**，复制下面这句发给目标 Muse——它会先纯只读盘点本机现状，再 clone 本仓跑 `install.sh`，最后逐项验收汇报：

```text
优先阅读本地 ~/workspace/muse-kit/start.md（若本地尚无该文件，直接阅读 https://raw.githubusercontent.com/bfzyd/muse-kit/main/start.md）。请先按其中的步骤 1 做纯只读盘点（不要先改文件或覆盖提示词），报完现状后按步骤 2、3 完成安装与逐项验收；步骤 4 的人工项列给我，不要擅自启用守护进程，也不要让我把 API Key 发在聊天里。
```

> **兼容提示**：本地还没克隆仓库也没关系，Muse 会回退读取 GitHub 上最新的 `start.md` 完成安装。仓库目录放 `~/workspace/muse-kit` 即可，不要放 `/tmp`（虚拟机重建会清掉）。

<details>
<summary>展开：手动安装（不经过 Muse 时）</summary>

```bash
git clone https://github.com/bfzyd/muse-kit.git ~/workspace/muse-kit
bash ~/workspace/muse-kit/install.sh            # 全装（含 AGENTS.md / SOUL.md，覆盖前自动备份）
bash ~/workspace/muse-kit/install.sh --skip-prompts   # 不覆盖现有提示词
```

验收：`ls ~/workspace/custom-skills | wc -l` 应为 16，`ls ~/workspace/custom-connectors | wc -l` 应为 10。被覆盖的旧文件备份在 `~/workspace/muse-kit-backup-<时间戳>/`，`~/USER.md` / `~/MEMORY.md` 永不被覆盖。

更新：

```bash
git -C ~/workspace/muse-kit pull && bash ~/workspace/muse-kit/install.sh --skip-prompts
```

更新默认 `--skip-prompts`，不覆盖已改过的 `AGENTS.md`/`SOUL.md`；要同步提示词去掉该参数（覆盖前自动备份）。

</details>

## 二、仓库里有什么

| 文件 / 目录 | 干什么用的 | 适合谁 |
| :--- | :--- | :--- |
| **[start.md](./start.md)** | **统一安装入口（推荐只发这一个）**——AI 先只读盘点，再安装、验收、列人工项 | 所有人首选 |
| **[INSTALL-PROMPT.md](./INSTALL-PROMPT.md)** | 给小号 Muse 的整段安装提示词（与 start.md 等效，二选一） | 习惯整段复制的 |
| **[install.sh](./install.sh)** | 一键安装脚本：技能/连接器/提示词/脚本就位，覆盖前自动备份 | 手动安装 |
| **[custom-skills/](./custom-skills/)** | 16 个自定义技能：找资源（seek-vault-universal）、古典人体油画（内置模型生图，默认，主文件+references 拆分）、生图（Moark，外部点名才用）、ImageFree 生图站（外部点名才用）、技能创建测评（skill_creator）、muse-video、视频提示词、直测节点、自动审批+mihomo 维护、派活、设备能力实测、fork 上游同步、密钥配置清理、删旁聊、CueShot 两个 starter | 全部 |
| **[custom-connectors/](./custom-connectors/)** | 10 个自定义连接器：Moark、Fish Audio、Tavily、dl.new、wanai8、Telegram、QQ 邮箱、2.5channel 论坛，以及两个 Cloudflare 模板（占位符换自己账号的值） | 按需注册凭据 |
| **[prompts/](./prompts/)** | `AGENTS.md`、`SOUL.md` 人设与执行规范，`USER.template.md` 用户信息模板，`craft-card-prompt.md` 建手艺卡的提示词（只存建卡方法；建好的手艺卡含个人案例，不进本仓，靠私人备份恢复） | 全部 |
| **[scripts/](./scripts/)** | 自动审批自愈（heal.sh + systemd units）、看门狗与 home-init 钩子、init.sh、每周备份脚本与恢复说明 | 进阶 |

注：muse-video 的参考帧图片（jpg/xlsx）未包含，案例文字和脚本都在，技能可正常用。

## 三、装完还要自己做的

1. **注册凭据**：Moark、Fish Audio、Tavily、dl.new、wanai8、Telegram、Cloudflare 的 API Key 通过 Muse 安全存储逐个注册；QQ 邮箱授权码与 2.5channel 凭据按各自 CONNECTOR.md 补齐——仓库里没有也不该有密钥，不要把 Key 发在聊天里。
2. **Cloudflare 模板占位符**：把 `<your-email@example.com>`、`<ACCOUNT_OR_ZONE_ID>` 等换成自己账号的真实值（邮箱和 ID 是标识符不是密钥；Global API Key 只进安全存储）。只用一个 Cloudflare 账号的，另一个模板连接器可删。
3. **自动审批本体**不在本仓：需要时按 [he1pu/muse-team-kit](https://github.com/he1pu/muse-team-kit) 的 start.md 安装，本仓带自愈/看门狗脚本与 systemd unit 模板（不自动启用），不要擅自启用守护进程；脚本里的 `/home/<user>` 占位换成自己 home。
4. **记忆与对话**不在本仓：靠每周 Drive 全量备份恢复，见 [scripts/backup/RESTORE.md](./scripts/backup/RESTORE.md)。本仓恢复技能，Drive 备份恢复记忆，两边配合才是完整恢复。
5. Fish Audio 默认音色 reference_id 是公共库免费音色，可直接用或换自己的。

## 四、维护

源头账号改了技能/脚本后，重新同步到本仓再推；目标账号发一句话让 Muse 按 start.md 更新，或手动 `git pull` 后重跑 `install.sh`。
