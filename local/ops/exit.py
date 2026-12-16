from typing           import Any

from shared.logger    import Log
from shared.ops       import CliOp
from shared.registry  import UpperException


class ExitOp(CliOp):
    """
    The 'exit' command OP. Completely stops the local client by
    raising an UpperException that gets caught in main() after cleaning up
    """

    name = "exit"
    syntax = ""
    short_help = "Shutdown and exit the local client"
    long_help = """\
Cleanly shuts down and exits the local client.
"""
    examples = [
        "exit"
    ]
    env_vars = {}

    async def handle(self, is_cmd: bool = False, cmd_parts: list[str] = []):
        # dont stop the local client if the exit came from an handler; instead, stop the handler
        if self.owner.handlers_executor.stop_handler():
            return

        self.owner.running = False
        if self.owner.broadcasting:
            await self.registry.dispatch("stop")

        self.owner.tips.stop()

        await self.registry.dispatch("handlers_onexit")

        Log.client("Local client stopped")
        raise UpperException("exit")

def setup(reg: Any):
    reg.register(ExitOp)