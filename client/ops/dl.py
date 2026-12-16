import asyncio
import tempfile
import urllib.error
import urllib.request
from pathlib           import Path
from typing            import Any

from shared.converter  import Converter, SUPPORTED_EXTENSIONS
from shared.dirutils   import BW_TMP
from shared.env        import Env
from shared.logger     import Log
from shared.ops        import GeneralOp
from shared.protocol   import Commands, ParsedCommand, PROTOCOL_VERSION
from shared.security   import PathValidator, SecurityError, URLValidator


class DownloadOp(GeneralOp):
    """
    The Commands.DOWNLOAD_URL and Commands.DOWNLOAD_TOKEN OP.

    DOWNLOAD_URL is used to download a resource from a specific
    remote host, then convert the file if needed.

    DOWNLOAD_TOKEN downloads a file directly via the http server
    (https://FHOST:FPORT)
    """

    commands = {
        Commands.DOWNLOAD_URL: "download_url",
        Commands.DOWNLOAD_TOKEN: "download_token"
    }

    async def download_url(self, parsed: ParsedCommand):
        kwargs = parsed["kwargs"]

        url = kwargs.get('url')
        filename = kwargs.get('filename')

        if not url or not filename:
            await self.owner.proto.reply(
                parsed,
                Commands.ERROR,
                message="Missing URL or filename"
            )
            return

        try:
            filename = PathValidator.sanitize_filename(filename)
            filepath = PathValidator.safe_join(Env.get("UPLOAD_DIR"), str(Path(filename).with_suffix(".wav")))

        except SecurityError as e:
            Log.error(f"Invalid filename from server: {e}")
            
            await self.owner.proto.reply(
                parsed,
                Commands.ERROR,
                message="Provided filename raised a security violation"
            )
            return

        ext = Path(filename).suffix.lower().lstrip(".")
        converted = False

        try:
            Log.file(f"Downloading from URL: {url}")

            loop = asyncio.get_event_loop()

            if ext == "wav":
                await loop.run_in_executor(None, self.download, url, filepath)

            elif ext in SUPPORTED_EXTENSIONS:
                with tempfile.NamedTemporaryFile(delete=False, dir=BW_TMP, suffix="." + ext) as tmp:
                    tmp_path = tmp.name

                try:
                    await loop.run_in_executor(None, self.download, url, tmp_path)
                    Converter.convert_wav(tmp_path, filepath, Env.get_bool("TALK"))

                finally:
                    converted = True

                    if Path(tmp_path).is_file():
                        Path(tmp_path).unlink()

            else:
                raise ValueError(f"Unsupported file type from URL: .{ext}")

            final_path = Path(filepath)

            if final_path.is_file():
                file_size = final_path.stat().st_size
        
                Log.success(f"Downloaded: {final_path.name} ({file_size if file_size > 0 else '?'} bytes{', converted' if converted else ''})")

                await self.owner.proto.reply(
                    parsed,
                    Commands.OK,
                    message=f"Downloaded {final_path.name}{' (converted)' if converted else ''}"
                )

            else:
                Log.error("Download failed: file not created")

                await self.owner.proto.reply(
                    parsed,
                    Commands.ERROR,
                    message="File not created"
                )

        except urllib.error.URLError as e:
            Log.error(f"Network error: {e}")
            await self.owner.proto.reply(
                parsed,
                Commands.ERROR,
                message=f"Network error: {e}"
            )

        except Exception as e:
            Log.error(f"Download failed: {e}")
            await self.owner.proto.reply(
                parsed,
                Commands.ERROR,
                message=f"Error: {e}"
            )


    def download(self, url: str, dest_path: str):
        if not URLValidator.is_web_url(url):
            raise SecurityError("Only http and https URLs are allowed")

        headers = {
            "User-Agent": Env.get("DOWNLOAD_UA", f"BotWaveDownloads/{PROTOCOL_VERSION} (+https://github.com/dpipstudio/botwave/)")
        }

        request = urllib.request.Request(url, headers=headers)

        with urllib.request.urlopen(request) as response, open(dest_path, "wb") as out_file:
            out_file.write(response.read())

    async def download_token(self, parsed: ParsedCommand):
        kwargs = parsed["kwargs"]

        token = kwargs.get('token')
        filename = kwargs.get('filename')

        if not token or not filename:
            await self.owner.proto.reply(
                parsed,
                Commands.ERROR,
                message="Missing token or filename"
            )
            return

        Log.file(f"Received download token for: {filename}")

        try:
            filename = PathValidator.sanitize_filename(filename)
            save_path = PathValidator.safe_join(Env.get("UPLOAD_DIR"), filename)

        except SecurityError as e:
            Log.error(f"Invalid filename from server: {e}")

            await self.owner.proto.reply(
                parsed,
                Commands.ERROR,
                message="Provided filename raised a security violation"
            )
            return

        def progress(bytes_received: int, total: int):
            if total > 1024 * 1024:
                Log.progress_bar(bytes_received, total, prefix=f'Downloading {filename}:', suffix='Complete', style='yellow', icon='FILE', auto_clear=False)

            if bytes_received == total:
                Log.progress_bar(bytes_received, total, prefix=f'Downloaded {filename} !', suffix='Complete', style='yellow', icon='FILE', auto_clear=True)

        success = await self.owner.http_client.download_file(
            server_host=Env.get("FHOST"),
            server_port=Env.get_int("FPORT"),
            token=token,
            save_path=save_path,
            progress_callback=progress
        )

        if success:
            Log.success(f"Download completed: {filename}")
            await self.owner.proto.reply(
                parsed,
                Commands.OK,
                message=f"Downloaded {filename}"
            )

        else:
            Log.error(f"Download failed: {filename}")
            await self.owner.proto.reply(
                parsed,
                Commands.ERROR,
                message="Download failed"
            )

def setup(reg: Any):
    reg.register(DownloadOp)