from __future__ import annotations
import json, os
import numpy as np
from scipy.interpolate import PchipInterpolator
from .dsp_utils import OLAConvolver

FREQS_20 = np.array([
    20, 45, 80, 140, 250, 450, 800, 1250, 2000, 3000,
    4200, 5600, 7200, 9000, 11000, 13500, 16000, 19000, 22000, 26000
], dtype=np.float64)

def load_lens_profiles(search_dir: str) -> tuple[dict[str, list[float]], list[str], list[str]]:
    default_none = "None (素通しガラス)"
    profiles: dict[str, list[float]] = {default_none: [0.0] * 20}
    here = os.path.dirname(os.path.abspath(__file__))
    parent = os.path.dirname(here)
    for p in [os.path.join(here, "lens_profiles.json"), os.path.join(search_dir, "lens_profiles.json"), os.path.join(parent, "lens_profiles.json")]:
        if os.path.exists(p):
            with open(p, "r", encoding="utf-8-sig") as f:
                raw = json.load(f)
            for k, v in raw.items():
                if isinstance(v, dict) and "db" in v and len(v["db"]) == 20:
                    profiles[k] = [float(x) for x in v["db"]]
            break
    mic_keys = [k for k in profiles if k.startswith("None") or k.startswith("Mic:")]
    hp_keys = [k for k in profiles if k.startswith("None") or k.startswith("HP:")]
    return profiles, mic_keys, hp_keys

class GearProfileFilter:
    def __init__(self, channels: int, blocksize: int, fs: int = 48000, fir_len: int = 257):
        self.ch, self.bs, self.fs, self.fir_len = int(channels), int(blocksize), int(fs), int(fir_len)
        self.olas = [OLAConvolver(self.fir_len, 1, self.bs) for _ in range(self.ch)]
        self.ir = np.zeros((self.fir_len, 1), dtype=np.float64)
        self.ir[self.fir_len // 2, 0] = 1.0
        self.active = False
        self._n_fft = 1024
        freqs = np.fft.rfftfreq(self._n_fft, 1.0 / self.fs)
        self._erb_ctrl = 21.4 * np.log10(0.00437 * FREQS_20 + 1.0)
        self._erb_grid = 21.4 * np.log10(0.00437 * np.clip(freqs, 20.0, 26000.0) + 1.0)
        self._win = np.hanning(self.fir_len)

    def update(self, db_points: list[float] | None, amount: float) -> None:
        amt = float(amount)
        if db_points is None or abs(amt) < 1e-3 or all(abs(x) < 1e-6 for x in db_points):
            self.active = False
            return
        pchip = PchipInterpolator(self._erb_ctrl, np.array(db_points, dtype=np.float64) * amt)
        mag = 10.0 ** (np.clip(pchip(self._erb_grid), -18.0, 18.0) / 20.0)
        h = np.fft.irfft(mag, n=self._n_fft)
        half = self.fir_len // 2
        fir = np.concatenate([h[-half:], h[: half + 1]]) * self._win

        self.ir = fir[:, None]
        self.active = True

    def process(self, stereo: np.ndarray) -> np.ndarray:
        if not self.active:
            return stereo
        out_l = self.olas[0].process(stereo[:, 0], self.ir)[:, 0]
        out_r = self.olas[1].process(stereo[:, 1], self.ir)[:, 0]
        return np.column_stack([out_l, out_r])

