#!/usr/bin/env bash
set -euo pipefail

# Prevent duplicate menus if clicked while already open
if pgrep -x '\.?wofi(-wrapped)?' >/dev/null 2>&1; then
  pkill -x '\.?wofi(-wrapped)?'
  exit 0
fi

choice=$(printf "󰐥  Shutdown\n󰜉  Reboot\n󰤄  Suspend\n󰍃  Logout" | \
  wofi --dmenu \
       --prompt "Power" \
       --width 220 \
       --height 190 \
       --cache-file /dev/null \
       --insensitive)

case "$choice" in
  *Shutdown*) systemctl poweroff ;;
  *Reboot*)   systemctl reboot ;;
  *Suspend*)  systemctl suspend ;;
  *Logout*)   hyprctl dispatch 'hl.dsp.exit()' ;;
esac
