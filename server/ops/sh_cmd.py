import asyncio
import os
from typing         import Any

from shared.env     import Env
from shared.logger  import Log
from shared.ops     import CliOp


class ShellOp(CliOp):
    """
    The '<' command OP. Executes a shell command locally and streams
    stdout/stderr back to the console.
    """

    name = "<"
    syntax = "<command>"
    short_help = "Run a shell command on the main OS"
    long_help = """\
Run a shell <command> on the machine hosting the server and
print its output.
"""
    examples = [
        "< df -h"
    ]
    env_vars = {
        "CMD_INTERPRETER": ("", "The command interpreter to use to execute the given command")
    }

    async def handle(self, command: str = "", is_cmd: bool = False, cmd_parts: list[str] = []):
        if is_cmd:
            command = self.parse(cmd_parts)
            if not command:
                return

        env = os.environ.copy()
        shell = Env.get("CMD_INTERPRETER")
        if shell:
            command = f"{shell} \"{command}\""

        await self.run(command, env)

    async def run(self, command: str, env: dict[str, str]):
        try:
            process = await asyncio.create_subprocess_shell(
                command,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                env=env
            )

            try:
                async def read_stream(stream: Any, is_stderr: bool = False):
                    while True:
                        line = await stream.readline()
                        if not line:
                            break

                        if is_stderr:
                            Log.print(line.decode('utf-8'), style="red", end='')

                        else:
                            Log.print(line.decode('utf-8'), end='')

                await asyncio.wait_for(
                    asyncio.gather(
                        read_stream(process.stdout),
                        read_stream(process.stderr, is_stderr=True)
                    ),
                    timeout=30.0
                )

            except asyncio.TimeoutError:
                process.kill()
                await process.wait()
                Log.error("Command execution timeout")

        except Exception as e:
            Log.error(f"Error executing shell command: {e}")

    def parse(self, cmd_parts: list[str]) -> Any:
        if len(cmd_parts) < 1:
            Log.error("Usage: < <command>")
            return None

        return ' '.join(cmd_parts)

class PipeOp(CliOp):
    """
    The '|' command OP. Executes a shell command locally and dispatches
    each line of its output as a separate command.
    """
    
    name = "|"
    syntax = "<command>"
    short_help = "Run a shell command and pipe each output line as a BotWave command"
    long_help = """\
Run a shell <command> and dispatch each line of its output
as a separate BotWave command.
"""
    examples = [
        "| cat commands.txt"
    ]
    env_vars = {
        "CMD_INTERPRETER": ("", "The command interpreter to use to execute the given command")
    }

    async def handle(self, command: str = "", is_cmd: bool = False, cmd_parts: list[str] = []):
        if is_cmd:
            command = self.parse(cmd_parts)
            if not command:
                return

        env = os.environ.copy()
        shell = Env.get("CMD_INTERPRETER")
        if shell:
            command = f"{shell} \"{command}\""

        await self.run(command, env)

    async def run(self, command: str, env: dict[str, str]):
        try:
            process = await asyncio.create_subprocess_shell(
                command,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                env=env
            )

            tasks: list[Any] = []

            if process.stdout:
                async for line in process.stdout:
                    line = line.decode('utf-8').strip()
                    if line:
                        tasks.append(
                            asyncio.create_task(
                                self.owner.cmd_exec(line)
                            )
                        )

            # wait for the subprocess itself to finish too
            await process.wait()

            # wait for every scheduled command to actually complete before returning
            if tasks:
                await asyncio.gather(*tasks, return_exceptions=True)

        except Exception as e:
            Log.error(f"Error executing pipe command: {e}")

    def parse(self, cmd_parts: list[str]) -> Any:
        if len(cmd_parts) < 1:
            Log.error("Usage: | <command>")
            return None

        return ' '.join(cmd_parts)


def setup(reg: Any):
    reg.register(ShellOp)
    reg.register(PipeOp)