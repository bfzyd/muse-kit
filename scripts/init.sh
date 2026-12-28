#!/bin/bash
# /home/<user>/init.sh — 开机钩子入口：沙盒每次启动后由 home-init hook 自动运行一次。
# 幂等：直接复用现有的 heal.sh（恢复 systemd unit、起 mihomo 并切 GLOBAL=PROXY、
# 起 MuseAutoApprove；尊重 data/muse-daemon.stop 与 data/LOGIN_BLOCKED 标记）。
# 每启动只跑一次、失败不重试，失败兜底由 autoapprove-watchdog hook 负责。
set -uo pipefail
export HOME=/home/<user>
exec /bin/bash /home/<user>/workspace/autoapprove-setup/heal.sh
