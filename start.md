---
name: muse-kit-start
description: "muse-kit 统一安装入口：先纯只读盘点本机已装技能/连接器/提示词现状，再 clone 仓库跑 install.sh 一次性装齐，逐项验收汇报。适用于新账号恢复（封号/重置后装回技能）和给其他 Muse 账号装齐。"
version: 1.0.0
---

# muse-kit 安装入口

> 只需这一份文件：先只读盘点，再安装，再验收。仓库里没有密钥，凭据装完后逐个通过 Muse 安全存储注册。

## 执行原则

1. **先只读盘点，不先动手**：不改文件、不覆盖提示词，先报现状。
2. **不索要密钥**：API Key 只走安全存储卡片，绝不让用户把 Key 发在聊天里，也不自己编造。
3. **覆盖前有备份**：`install.sh` 会把被覆盖的旧文件备份到 `~/workspace/muse-kit-backup-<时间戳>/`；盘点时发现已有同名技能/连接器且内容明显不同，先列给用户确认再装。
4. **验收报实际结果**：逐项数清、逐项报，不要只说「装好了」。

## 步骤 1：纯只读盘点

```bash
echo "== custom-skills =="; ls ~/workspace/custom-skills 2>/dev/null || echo "(无)"
echo "== custom-connectors =="; ls ~/workspace/custom-connectors 2>/dev/null || echo "(无)"
echo "== prompts =="; ls -l ~/AGENTS.md ~/SOUL.md ~/USER.md 2>/dev/null
echo "== muse-kit 本地仓 =="; git -C ~/workspace/muse-kit log --oneline -1 2>/dev/null || echo "(未克隆)"
```

把盘点结果简短报给用户：已有几个技能/连接器、提示词是否已有内容、本地仓是否存在。用户已明确说直接装的，盘点完直接进步骤 2，不再等确认。

## 步骤 2：拉仓库并安装

```bash
if [ -d ~/workspace/muse-kit/.git ]; then
  git -C ~/workspace/muse-kit pull
else
  git clone https://github.com/bfzyd/muse-kit.git ~/workspace/muse-kit
fi
bash ~/workspace/muse-kit/install.sh
```

- 不想覆盖现有 `~/AGENTS.md` / `~/SOUL.md` 时改跑 `bash ~/workspace/muse-kit/install.sh --skip-prompts`。
- `~/USER.md` / `~/MEMORY.md` 永不被覆盖；用户模板在 `~/workspace/USER.template.md`，按实际情况填进 USER.md。

## 步骤 3：验收（逐项报实际数字）

```bash
ls ~/workspace/custom-skills | wc -l        # 应为 16
ls ~/workspace/custom-connectors | wc -l    # 应为 9
ls ~/AGENTS.md ~/SOUL.md ~/init.sh          # 提示词与 init 就位
ls ~/workspace/autoapprove-setup ~/hooks/scripts ~/workspace/backup/make_backup.py
```

预期技能（16）：classical_figure_oil_painting、seek-vault-universal、cueshot-review-room-starter、cueshot-shot-designer-starter、direct_network_probe、github_fork_upstream_sync、image_generation、imagefree_image_generation、muse-video、muse-video-prompt-skill、muse_auto_approve_mihomo、muse_network_dispatch、paired_device_capability_probe、secret_config_edit_cleanup、side_chat_deletion、skill_creator。
预期连接器（9）：custom.25ch-muse、custom.cloudflare、custom.cloudflare-main、custom.dl-new、custom.fish-audio、custom.moark、custom.qq-mail、custom.tavily、custom.telegram。

## 步骤 4：装完后的人工项（列给用户，不要擅自做）

1. **注册凭据**：Moark、Fish Audio、Tavily、dl.new、Telegram、Cloudflare 的 API Key 逐个通过安全存储注册，注册一个验一个（用无害的只读调用验证）；QQ 邮箱授权码与 2.5channel 凭据按各自 CONNECTOR.md 补齐。
2. **Cloudflare 模板占位符**：两个 Cloudflare 连接器里的 `<your-email@example.com>`、`<ACCOUNT_OR_ZONE_ID>` 等换成自己账号的值（邮箱/ID 是标识符不是密钥；Global API Key 只进安全存储）。只用一个 Cloudflare 账号的，另一个模板连接器可删。
3. **自动审批本体**已随仓在 `scripts/muse-team-kit/`（MuseAutoApprove/MuseClient/muse-core，源自 https://github.com/he1pu/muse-team-kit 并含本地加固）；data/（cookies/订阅/mihomo 配置/token）与日志不进仓，恢复时按其 start.md 补齐。不要擅自启用守护进程，等用户确认。
4. **记忆与对话**不在本仓：靠每周 Drive 全量备份恢复（见 scripts/backup/RESTORE.md）。

## 更新

```bash
git -C ~/workspace/muse-kit pull && bash ~/workspace/muse-kit/install.sh --skip-prompts   # 更新不覆盖已改提示词
```
