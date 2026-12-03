#!/local/swbak
#> syntax "<backend_name|list>"
#> short_help "Switch the current backend"

#? This command switches the backend BotWave uses
#? to broadcast audio.
#?
#? If <backend_name> is provided, switch to it. The
#? change applies right away and is stored in the
#? /opt/BotWave/.env file, so it persists after a restart.
#? If "list" is provided, show all the available backends.
#?
#? Backends: https://github.com/dpipstudio/botwave/wiki/Integrating-custom-backends
#? Repository: https://github.com/dpipstudio/botwave

| bash /opt/BotWave/scripts/bw_examples/switch-backend.sh