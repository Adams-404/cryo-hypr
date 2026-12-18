#!/usr/bin/env bash
# Toggle between 24h and 12h time format for Waybar

STATE_FILE="$HOME/.cache/clock_12h"

if [ "$1" = "toggle" ]; then
    if [ -f "$STATE_FILE" ]; then
        rm -f "$STATE_FILE"
    else
        touch "$STATE_FILE"
    fi
    pkill -SIGRTMIN+8 waybar 2>/dev/null
    exit 0
fi

if [ -f "$STATE_FILE" ]; then
    date +"  %I:%M %p"
else
    date +"  %H:%M"
fi
