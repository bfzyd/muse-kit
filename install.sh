#!/usr/bin/env bash
# muse-kit one-shot installer: copies skills, connectors, prompts and scripts
# into place, backing up anything it overwrites. No credentials are installed;
# register each connector's API key through Muse secure storage afterwards.
set -euo pipefail
SRC="$(cd "$(dirname "$0")" && pwd)"
SKIP_PROMPTS=0
[ "${1:-}" = "--skip-prompts" ] && SKIP_PROMPTS=1
BACKUP="$HOME/workspace/muse-kit-backup-$(date +%Y%m%d-%H%M%S)"
mkdir -p "$BACKUP"

copy_tree() { # src_dir dst_dir
  mkdir -p "$2"
  (cd "$1" && find . -type f -print0) | while IFS= read -r -d '' f; do
    mkdir -p "$2/$(dirname "$f")"
    if [ -e "$2/$f" ] && ! cmp -s "$1/$f" "$2/$f"; then
      mkdir -p "$BACKUP/$(dirname "$2/$f" | sed "s|^$HOME/||")"
      cp -p "$2/$f" "$BACKUP/$(echo "$2/$f" | sed "s|^$HOME/||")"
    fi
    cp -p "$1/$f" "$2/$f"
  done
}

copy_tree "$SRC/custom-skills" "$HOME/workspace/custom-skills"
copy_tree "$SRC/custom-connectors" "$HOME/workspace/custom-connectors"
copy_tree "$SRC/scripts/autoapprove-setup" "$HOME/workspace/autoapprove-setup"
copy_tree "$SRC/scripts/hooks/scripts" "$HOME/hooks/scripts"
copy_tree "$SRC/scripts/hooks/definitions" "$HOME/hooks/definitions"
copy_tree "$SRC/scripts/backup" "$HOME/workspace/backup"
cp -p "$SRC/scripts/init.sh" "$HOME/init.sh"; chmod 700 "$HOME/init.sh"

if [ "$SKIP_PROMPTS" = "0" ]; then
  for f in AGENTS.md SOUL.md; do
    if [ -e "$HOME/$f" ] && ! cmp -s "$SRC/prompts/$f" "$HOME/$f"; then
      cp -p "$HOME/$f" "$BACKUP/$f"
    fi
    cp -p "$SRC/prompts/$f" "$HOME/$f"
  done
fi
# USER.md / MEMORY.md are never overwritten; template is left for reference.
cp -p "$SRC/prompts/USER.template.md" "$HOME/workspace/USER.template.md"

find "$HOME/workspace/custom-skills" "$HOME/workspace/custom-connectors" \
  "$HOME/workspace/autoapprove-setup" "$HOME/hooks/scripts" \
  -name '*.sh' -o -path '*/bin/*.py' | xargs -r chmod +x

echo "muse-kit installed. Overwritten files backed up to: $BACKUP"
echo "Next steps:"
echo " 1. Register API keys via Muse secure storage: Moark, Fish Audio, Tavily, dl.new, Telegram, Cloudflare."
echo " 2. Cloudflare template connectors: replace <your-email@example.com> and <ACCOUNT_OR_ZONE_ID> placeholders."
echo " 3. Auto-approve daemon itself: install per he1pu/muse-team-kit start.md (this repo only ships heal/watchdog scripts)."
echo " 4. Fill ~/workspace/USER.template.md into ~/USER.md if needed."
