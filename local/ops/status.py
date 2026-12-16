import time
from pathlib        import Path
from typing         import Any

from shared.env     import Env
from shared.logger  import Log
from shared.ops     import CliOp

class StatusOp(CliOp):
    """
    The 'status' command OP. Shows the state of the
    local client.
    """

    name = "status"
    syntax = ""
    short_help = "Show current broadcast and remote status"
    long_help = """\
Prints the current broadcast status + information.
If the remote CLI is enabled, also show information about it."""
    examples = [
        "status"
    ]
    env_vars = {}

    async def handle(self, is_cmd: bool = False, cmd_parts: list[str] = []):
        if self.owner.broadcasting and self.owner.current_file:
            Log.print("On Air", "bright_green")
            Log.print(f"File         : {Path(self.owner.current_file).name}", "white")

            if self.owner.piwave:
                pw = self.owner.piwave.get_status()
                Log.print(f"Frequency    : {pw['frequency']} MHz", "white")
                Log.print(f"PS / RT / PI : {pw['ps']} / {pw['rt']} / {pw['pi']}", "white")
                Log.print(f"Loop         : {'yes' if pw['loop'] else 'no'}", "white")
                Log.print(f"Backend      : {pw['current_backend']}", "white")

            if self.owner.broadcast_start_time:
                elapsed = int(time.time() - self.owner.broadcast_start_time)
                h, m, s = elapsed // 3600, (elapsed % 3600) // 60, elapsed % 60
                Log.print(f"Uptime       : {h:02d}:{m:02d}:{s:02d}", "white")
        else:
            Log.print("Idle", "orange")

        q = self.owner.queue
        if q.queue:
            state = "paused" if q.paused else "playing"
            Log.print(f"Queue        : {state} [{q.current_index + 1}/{len(q.queue)}]", "white")

        if Env.get("REMOTE_CMD_PORT"):
            Log.print(f"RC Port      : {Env.get('REMOTE_CMD_PORT')}", "white")
            Log.print(f"RC Clients   : {self.owner.rc_clients}", "white")
            Log.print(f"Passkey      : {'yes' if Env.get('PASSKEY') else 'no'}", "white")


def setup(reg: Any):
    reg.register(StatusOp)