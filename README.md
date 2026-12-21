# muse-kit

一套 Muse 自定义技能、连接器、提示词和脚本的打包仓库，主要作备份：账号被封/重置后，在新账号上一次性把技能装回来；也给其他 Muse 账号一次性装齐用。内容已脱敏：不含任何密钥、订阅链接、节点配置和个人记忆，账号相关的邮箱/域名/ID 已替换成占位符，装完后各自在安全存储里填自己的凭据。

## 一次性安装

```bash
git clone https://github.com/bfzyd/muse-kit.git ~/workspace/muse-kit
bash ~/workspace/muse-kit/install.sh
```

或者把 [INSTALL-PROMPT.md](INSTALL-PROMPT.md) 里的提示词整段发给目标 Muse，让它自己装、自己验收。

## 内容

- `custom-skills/` — 10 个自定义技能：生图（Moark）、ImageFree 生图站、muse-video、视频提示词、直测节点、自动审批+mihomo 维护、密钥配置清理、删旁聊、CueShot 两个 starter。muse-video 的参考帧图片（jpg/xlsx）未包含，案例文字和脚本都在。
- `custom-connectors/` — 7 个自定义连接器：Moark、Fish Audio、Tavily、dl.new、Telegram，以及两个 Cloudflare 模板（`custom.cloudflare` / `custom.cloudflare-main`，需把占位符换成自己账号的邮箱和 account/zone ID）。
- `prompts/` — `AGENTS.md`、`SOUL.md` 人设与执行规范，`USER.template.md` 用户信息模板（按自己情况填，不覆盖已有 USER.md）。
- `scripts/` — 自动审批自愈（heal.sh + systemd units）、看门狗与 home-init 钩子、init.sh、每周备份脚本 make_backup.py 与恢复说明 RESTORE.md。

## 装完还要自己做的

1. 各连接器的 API Key 通过 Muse 安全存储逐个注册（Moark、Fish Audio、Tavily、dl.new、Telegram、Cloudflare），仓库里没有也不该有密钥。
2. Cloudflare 模板连接器：把 `<your-email@example.com>`、`<ACCOUNT_OR_ZONE_ID>` 等占位符换成自己账号的真实值（邮箱和 ID 是标识符不是密钥；Global API Key 只进安全存储）。
3. 自动审批本体不在本仓：按 he1pu/muse-team-kit 的 start.md 安装，本仓只带自愈/看门狗脚本。
4. Fish Audio 默认音色 reference_id 是公共库免费音色，可直接用或换自己的。

## 更新

源头账号改了技能/脚本后，重新同步到本仓再推；目标账号 `git -C ~/workspace/muse-kit pull && bash ~/workspace/muse-kit/install.sh` 即可（install.sh 会先备份被覆盖的旧文件）。
