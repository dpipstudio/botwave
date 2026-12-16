import urllib.parse
from pathlib          import Path
from typing           import Any

from shared.logger    import Log
from shared.ops       import CliOp
from shared.protocol  import Commands
from shared.security  import URLValidator


class DownloadOp(CliOp):
    """
    The 'dl' command OP. Requires a target client and an url
    Destination is deducted from the url with urllib.parse if not provided

    This command does not wait for clients response since
    it would be significantly slower
    """

    name = "dl"
    syntax = "<targets> <url> [destination]"
    short_help = "Request client(s) to download a file from a URL"
    long_help = """\
Request the given <targets> to download a file from <url>.
The destination filename is deducted from the <url> if
[destination] is not provided.
"""
    examples = [
        "dl all https://example.com/audio.mp3",
        "dl pi1,pi2 https://example.com/file.wav myfile.wav"
    ]
    env_vars = {}

    async def handle(
        self,
        targets: list[str] = [],
        url: str = "",
        destination: str = "",
        is_cmd: bool = False,
        cmd_parts: list[str] = []
    ):
        if is_cmd:
            targets, url, destination = self.parse(cmd_parts)

            if not targets:
                return

            targets = self.owner.parse_targets(targets)

            if not targets:
                Log.warning("No client(s) found matching the query")
                return

        if not URLValidator.is_web_url(url):
            Log.error("Only http and https URLs are allowed")
            return

        if not destination:
            url_path = urllib.parse.urlparse(url).path
            destination = Path(url_path).name

        Log.info(f"Requesting download from {len(targets)} client(s)...")
        
        for client_id in targets:
            if client_id not in self.owner.clients:
                Log.error(f"  {client_id}: Client not found")
                continue
            
            client = self.owner.clients[client_id]
            
            await client.proto.fire(Commands.DOWNLOAD_URL, url=url, filename=destination)
            
            Log.success(f"  {client.get_display_name()}: Download request sent")

        Log.print("")
        Log.info(f"Download requests sent to {len(targets)} client(s)")


    def parse(self, cmd_parts: list[str]) -> tuple[Any, ...]:
        if len(cmd_parts) < 2:
            Log.error("Usage: dl <targets> <url> [destination]")
            return (None, None, None)

        targets = cmd_parts[0]
        url = cmd_parts[1]
        dest = cmd_parts[2] if len(cmd_parts) > 2 else None

        return (targets, url, dest)

def setup(reg: Any):
    reg.register(DownloadOp)