import time
from pathlib           import Path
from piwave            import PiWave
from piwave.backends   import backend_classes
from typing            import Any

from shared.bw_custom  import BWCustom
from shared.env        import Env
from shared.logger     import Log
from shared.ops        import CliOp
from shared.utils      import parse_freq


class LiveOp(CliOp):
    """
    The 'live' command OP. Continuously records audio from the 'BotWave'
    ALSA card (unless configured otherwise) using the Alsa() shared module.
    
    Then spawns up a PiWave() instance, and starts a broadcast using the 
    alsa pcm generator.
    """

    name = "live"
    syntax = "[frequency] [ps] [rt] [pi]"
    short_help = "Start a live audio broadcast"
    long_help = f"""\
Starts a live audio broadcast on the given [frequency].
To send audio to it, make sure your output is set to the
ALSA loopback card "plughw:{Env.get('ALSA_CARD', 'BotWave')},0".

Other positional arguments:
[ps]: Program Service, max. 8 chars
[rt]: Radio Text, max 64 chars
[pi]: Program Identifier, 4 hex chars
"""
    examples = [
        "live",
        "live 96.9 'BotWave'"
    ]
    env_vars = {
        "ALSA_INTERFACE": ("hw", "The ALSA interface"), 
        "ALSA_CARD": ("BotWave", "The ALSA card name"), 
        "ALSA_DEVICE": ("1", "The ALSA device"), 
        "ALSA_RATE": ("48000", "The ALSA rate to expect"), 
        "ALSA_CHANNELS": ("2", "The ALSA channels to expect"), 
        "ALSA_PERIODSIZE": ("2", "The ALSA period size to expect"), 
        "BACKEND_PATH": ("bw_custom", "The path to the broadcast backend"),
        "BACKEND_BYPASS_CACHE": ("false", "If the backend manager should discard its cached backend path"),
        "SKIP_CHECKS": ("false", "If the backend manager should skip its own system requirements checks"),
        "DEFAULT_FREQ": ("90", "The default frequency to broadcast to"),
        "DEFAULT_PS": ("BotWave", "The default program service"),
        "DEFAULT_RT": ("Live", "The default radio text"),
        "DEFAULT_PI": ("FFFF", "The default program identifier")
    }

    async def handle(
        self,
        frequency: float = 90.0,
        ps: str = "BotWave",
        rt: str = "Broadcasting",
        pi: str = "FFFF",
        is_cmd: bool = False,
        cmd_parts: list[str] = []
    ):
        if is_cmd:
            frequency, ps, rt, pi = self.parse(cmd_parts)

            if not frequency:
                return

        if not self.owner.alsa.is_supported():
            Log.alsa("Live broadcast is not supported on this installation.")
            Log.alsa("Did you setup the ALSA loopback card correctly?")
            return

        if is_cmd:
            self.owner.queue.manual_pause()
        
        if self.owner.broadcasting:
            await self.registry.dispatch("stop")

        backend_name = Path(Env.get("BACKEND_PATH", "bw_custom")).name
        silent = not Env.get_bool("TALK")

        try:
            backend_classes[backend_name] = BWCustom # pyright: ignore

            self.owner.piwave = PiWave(
                frequency=frequency,
                ps=ps,
                rt=rt,
                pi=pi,
                backend=backend_name,
                debug=not silent,
                silent=silent,
                force_search=Env.get_bool("BACKEND_BYPASS_CACHE"),
                unsafe=Env.get_bool("SKIP_CHECKS")
            )

            self.owner.alsa.start()

            audio_queue = self.owner.alsa.subscribe()

            self.owner.current_file = "live_playback"
            self.owner.broadcasting = True
            self.owner.tips.is_broadcasting = True

            success = self.owner.piwave.play(
                self.owner.alsa.audio_generator(audio_queue),
                sample_rate=self.owner.alsa.rate,
                channels=self.owner.alsa.channels,
                chunk_size=self.owner.alsa.period_size
            )

            if success:
                Log.success(f"Live broadcast started on {frequency}MHz")
                self.owner.broadcast_start_time = time.time()

                async def finished():
                    Log.info("Playback finished, stopping broadcast...")
                    await self.registry.dispatch("stop", silent=True)
                    self.owner.queue.on_broadcast_ended()

                self.owner.piwave_monitor.start(self.owner.piwave, finished)

                await self.registry.dispatch("handlers_onstart", context={"BW_BROADCAST_FREQ": str(frequency)})

                card = Env.get("ALSA_CARD", 'BotWave')
                Log.alsa(f"To play live, please set your output sound card (ALSA) to '{card}'.")
                Log.alsa(f"We're expecting {self.owner.alsa.rate}kHz on {self.owner.alsa.channels} channels.")
                return

            else:
                Log.error("PiWave returned a non-true status, set talk to true to debug.")

            return
        
        except Exception as e:
            Log.error(f"Error starting broadcast: {e}")
            self.owner.alsa.stop()
            self.owner.broadcasting = False
            self.owner.tips.is_broadcasting = False
            self.owner.broadcast_start_time = None
            self.owner.current_file = None
            self.owner.piwave = None
            return

    def parse(self, cmd_parts: list[str]) -> tuple[Any, ...]:
        ps = cmd_parts[1] if len(cmd_parts) > 1 else Env.get("DEFAULT_PS", "BotWave")
        rt = cmd_parts[2] if len(cmd_parts) > 2 else Env.get("DEFAULT_RT", "Live")  # Fixed index and fallback
        pi = cmd_parts[3] if len(cmd_parts) > 3 else Env.get("DEFAULT_PI", "FFFF")  # Fixed index

        if len(cmd_parts) > 0:
            frequency = parse_freq(cmd_parts[0])

            if frequency is None:
                return (None, None, None, None)

        else:
            frequency = Env.get_float("DEFAULT_FREQ", 90)

        return (frequency, ps, rt, pi)

def setup(reg: Any):
    reg.register(LiveOp)