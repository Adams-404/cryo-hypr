#!/usr/bin/env bash

# Stop mako (including systemd D-Bus activation) and existing swaync/waybar
systemctl --user stop mako.service 2>/dev/null
killall waybar 2>/dev/null
killall mako swaync 2>/dev/null

# Start notification daemon early so it claims org.freedesktop.Notifications before mako can
swaync & disown

# Restore persistent glass preset (applies blur without spawning extra bars)
"$HOME/.config/hypr/scripts/glass.sh" restore

WALLPAPER_DIR="$HOME/Pictures/Wallpapers"
DEFAULT_WALL="$WALLPAPER_DIR/glowing-rings-5120x2880-24778.png"

WALLPAPER=""
if [ -f "$DEFAULT_WALL" ]; then
    WALLPAPER="$DEFAULT_WALL"
elif [ -d "$WALLPAPER_DIR" ]; then
    WALLPAPER=$(find "$WALLPAPER_DIR" -maxdepth 1 -type f \( -name "*.png" -o -name "*.jpg" -o -name "*.jpeg" \) | head -n 1)
fi

# Extract dynamic palette from wallpaper
if [ -n "$WALLPAPER" ] && [ -f "$HOME/.config/hypr/scripts/extract_colors.py" ]; then
    python3 "$HOME/.config/hypr/scripts/extract_colors.py" "$WALLPAPER"
fi

# Start status bar with dynamic theme and IPC compatibility shim
"$HOME/.config/hypr/scripts/launch_waybar.sh" & disown

# Start wallpaper daemon if not running
if ! pgrep -x "awww-daemon" > /dev/null; then
    awww-daemon & disown
    sleep 0.5
fi

# Set wallpaper
if [ -n "$WALLPAPER" ]; then
    awww img "$WALLPAPER" --transition-type wipe --transition-angle 30 --transition-step 90 & disown
fi
