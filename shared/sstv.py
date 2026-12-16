from pathlib import Path
from typing import Optional

from shared.env            import Env
from shared.logger         import Log

try:
    from pysstv.color      import MODES as COLOR_MODES
    from pysstv.grayscale  import MODES as GRAYSCALE_MODES
    modes = list(COLOR_MODES) + list(GRAYSCALE_MODES)
    mode_map = {cls.__name__.lower(): cls for cls in modes}

except ImportError:
    mode_map = None
    modes = None


def get_best_sstv_mode(width: int, height: int):
    if mode_map is None or modes is None:
        Log.error("PySSTV not installed")
        return None
    
    best = None
    best_score = 999999999
    
    for cls in modes:
        try:
            dw = abs(cls.WIDTH - width)
            dh = abs(cls.HEIGHT - height)
        except:
            continue
        
        score = dw + dh
        if score < best_score:
            best_score = score
            best = cls
    
    return best

def make_sstv_wav(img_path: str, wav_path: str, mode_name: Optional[str] = None) -> bool:
    try:
        from PIL import Image
        import numpy as np
        import wave
    except ImportError:
        parent_parent = Path(__file__).parent.parent
        pip_path = parent_parent / "venv" / "bin" / "pip"
        Log.sstv("Please install required modules:")
        Log.sstv(f"{pip_path} install pysstv numpy pillow")
        return False
    
    if mode_map is None:
        parent_parent = Path(__file__).parent.parent
        pip_path = parent_parent / "venv" / "bin" / "pip"
        Log.sstv("Please install required modules:")
        Log.sstv(f"{pip_path} install pysstv")
        return False
    
    try:
        img = Image.open(img_path).convert("RGB")
    except Exception as e:
        Log.sstv(f"Cannot open image: {e}")
        return False
    
    # Select mode
    envmode = Env.get("SSTV_DEFAULT_MODE")

    if mode_name and mode_name.lower() in mode_map:
        cls = mode_map[mode_name.lower()]

    elif envmode and envmode.lower() in mode_map:
        cls = mode_map[envmode.lower()]

    else:
        if mode_name is not None: # guard against default (none)
            Log.warning(f"Unknown mode '{mode_name}', falling back to auto-detect")

        cls = get_best_sstv_mode(*img.size)
        if cls is None:
            return False
    
    # Resize image
    img = img.resize((cls.WIDTH, cls.HEIGHT))
    
    try:
        sstv = cls(img, Env.get_int("SSTV_SAMPLE_RATE", 48000), 16)
        samples = np.array(list(sstv.gen_samples())).astype(np.int16)
        
        with wave.open(wav_path, "wb") as f:
            f.setnchannels(1)
            f.setsampwidth(2)
            f.setframerate(Env.get_int("SSTV_SAMPLE_RATE", 48000))
            f.writeframes(samples.tobytes())
        
        Log.sstv(f"SSTV wav created {wav_path} (mode: {cls.__name__})")
        return True
    except Exception as e:
        Log.sstv(f"SSTV encode error: {e}")
        return False