#!/usr/bin/env bash
hyprctl eval 'hl.dispatch(hl.dsp.submap("reset"))' >/dev/null 2>&1

if pgrep -x "wofi" > /dev/null; then
    killall -q wofi
    pkill -f "wofi_backdrop.py" 2>/dev/null
    exit 0
fi

pkill -f "wofi_backdrop.py" 2>/dev/null
"$HOME/.config/hypr/scripts/wofi_backdrop.py" &
BACKDROP_PID=$!

if [ -n "$1" ]; then
    wofi --show drun --search "$1"
else
    wofi --show drun
fi

kill "$BACKDROP_PID" 2>/dev/null
pkill -f "wofi_backdrop.py" 2>/dev/null
