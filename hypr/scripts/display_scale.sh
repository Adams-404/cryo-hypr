#!/usr/bin/env bash
# cryo-hypr Display Scale Configuration Engine (Persistent)

CONFIG_DIR="$HOME/.config/hypr"
SCALE_FILE="$CONFIG_DIR/display_scale"
SCALE_LUA="$CONFIG_DIR/display_scale.lua"
mkdir -p "$CONFIG_DIR"

apply_scale() {
    local scale_val="$1"
    local label="$1"
    local lua_val="$1"

    case "$scale_val" in
        1|1.0|100|native)
            scale_val="1"
            lua_val="1"
            label="100% (Native 1.0x)"
            ;;
        1.25|125)
            scale_val="1.25"
            lua_val="1.25"
            label="125% (1.25x)"
            ;;
        1.5|150)
            scale_val="1.5"
            lua_val="1.5"
            label="150% (1.5x)"
            ;;
        auto)
            scale_val="auto"
            lua_val='"auto"'
            label="Auto (Hyprland Default)"
            ;;
        *)
            echo "Usage: $0 [1|1.25|1.5|auto|menu|restore]"
            exit 1
            ;;
    esac

    echo "$scale_val" > "$SCALE_FILE"

    cat <<EOF > "$SCALE_LUA"
-- cryo-hypr Persistent Display Scale Configuration ($label)
hl.monitor({
    output   = "",
    mode     = "preferred",
    position = "auto",
    scale    = $lua_val,
})
EOF

    if [ "$2" != "no-reload" ]; then
        hyprctl reload >/dev/null 2>&1
        notify-send "Display Scale" "Applied: $label (saved & persistent)"
    fi
}

case "$1" in
    restore)
        SCALE="1"
        [ -f "$SCALE_FILE" ] && SCALE=$(cat "$SCALE_FILE")
        apply_scale "$SCALE" "no-reload"
        ;;
    1|1.0|100|native|1.25|125|1.5|150|auto)
        apply_scale "$1"
        ;;
    menu|select|"")
        CURRENT="1"
        [ -f "$SCALE_FILE" ] && CURRENT=$(cat "$SCALE_FILE")

        OPTIONS="󰍹   100% — Native 1:1 (Crisp, matches GNOME)\n󰍹   125% — Medium Fractional\n󰍹   150% — Large Fractional\n󰍹   Auto — Hyprland Default"

        CHOSEN=$(printf "%b" "$OPTIONS" | wofi --dmenu --prompt "Display Scale (current: ${CURRENT}x)..." --width 420 --height 240)

        case "$CHOSEN" in
            *"100%"*) apply_scale "1" ;;
            *"125%"*) apply_scale "1.25" ;;
            *"150%"*) apply_scale "1.5" ;;
            *"Auto"*) apply_scale "auto" ;;
        esac
        ;;
    *)
        echo "Usage: $0 [1|1.25|1.5|auto|menu|restore]"
        exit 1
        ;;
esac
