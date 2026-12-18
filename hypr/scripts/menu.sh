#!/usr/bin/env bash
if pgrep -x "wofi" > /dev/null; then
    killall -q wofi
    pkill -f "[w]ofi_backdrop.py" 2>/dev/null
    exit 0
fi

pkill -f "[w]ofi_backdrop.py" 2>/dev/null
"$HOME/.config/hypr/scripts/wofi_backdrop.py" &
BACKDROP_PID=$!

if [ -n "$1" ]; then
    wofi --show drun --search "$1"
else
    wofi --show drun
fi

kill "$BACKDROP_PID" 2>/dev/null
pkill -f "[w]ofi_backdrop.py" 2>/dev/null
