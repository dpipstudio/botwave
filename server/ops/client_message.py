from typing                     import Any
from websockets.asyncio.server  import ServerConnection

from shared.logger              import Log
from shared.ops                 import GeneralOp
from shared.protocol            import Commands, ParsedCommand


class ClientMsgOp(GeneralOp):
    """
    Handles every supported client message that
    wasn't dispatched by ProtoManager.dispatch()

    Currently supports Commands.OK, Commands.ERROR and Commands.END
    """    

    commands = {
        Commands.OK: "success",
        Commands.ERROR: "error",
        Commands.END: "end"
    }

    async def success(self, client_id: str, parsed: ParsedCommand, websocket: ServerConnection):
        """
        Commands.OK: shows a success message
        """

        msg = parsed['kwargs'].get('message', 'OK')
        Log.success(f"{self.owner.clients[client_id].get_display_name()}: {msg}")


    async def error(self, client_id: str, parsed: ParsedCommand, websocket: ServerConnection):
        """
        Commands.ERROR: shows an error message
        """

        msg = parsed['kwargs'].get('message', 'Error')
        Log.error(f"{self.owner.clients[client_id].get_display_name()}: {msg}")


    async def end(self, client_id: str, parsed: ParsedCommand, websocket: ServerConnection):
        """
        Commands.END: show a broadcast end message
        or error if 'message' is provided
        """

        kwargs = parsed['kwargs']

        filename = kwargs.get('filename', 'unknown')
        msg = kwargs.get('message')

        if msg:
            Log.error(f"{self.owner.clients[client_id].get_display_name()}: {msg}")

        else:
            Log.broadcast(f"{self.owner.clients[client_id].get_display_name()}: Finished broadcasting {filename}")

        self.owner.queue.on_broadcast_ended(client_id)
        return

def setup(reg: Any):
    reg.register(ClientMsgOp)