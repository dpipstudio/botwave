#!/bin/bash

BW_DIR="/opt/BotWave"
BACKEND_DIR="$BW_DIR/backends"

list_backends() {
    echo "< echo Available backends:"

    find "$BACKEND_DIR" -type f -executable -not -path '*/.*' -printf "< echo \"'  - %f'\"\n"
}

main() {
    if [ -z "$BW_ARGV1" ]; then
        # the inner single quotes need to survive botwaves shlex.split() pass,
        # else the '<', '|' and '>' reach /bin/sh unquoted and break the command
        echo "< echo \"'Usage: swbak <backend_name|list>'\""
        exit
    fi

    if [[ "$BW_ARGV1" == "list" ]]; then
        list_backends
        exit
    fi

    BACKEND_PATH="$(find "$BACKEND_DIR" -type f -executable -not -path '*/.*' -name "$BW_ARGV1" -print -quit)"

    if [ -z "$BACKEND_PATH" ]; then
        echo "< echo Backend not found: $BW_ARGV1"
        exit
    fi

    # set the BACKEND_PATH var for the current session
    echo "set BACKEND_PATH $BACKEND_PATH"

    # and also set it in the corresponding file
    echo "$BACKEND_PATH" > "$BW_DIR/backend_path"

    # update the value in the piwave config file (to avoid BACKEND_BYPASS_CACHE which slows stuff down)
    PIWAVE_DIR=$(echo "$BW_DIR"/venv/lib/*/site-packages/piwave)
    echo "$BACKEND_PATH" > "$PIWAVE_DIR/${BW_ARGV1}_path"

    echo "< echo BotWave will now use the $BW_ARGV1 backend"
}

main