from __future__ import annotations
import os
import numpy as np
from .gear_profile import GearProfileFilter, load_lens_profiles
from .spatial_stage import KU100SpatialStage
from .asmr_fx import ASMRWhisperFX

class LiveASMRProcessor:
    def __init__(self, ir_dir: str, fs: int = 48000, blocksize: int = 2048, mode: str = "pure"):
        self.fs, self.bs, self.mode = int(fs), int(blocksize), str(mode)
        self.bone_gain = 0.85
        self.asmr_depth = 0.85
        self.stage_wet = 0.28
        self.master_gain = 1.0
        self.guard_status = "none"

        self.profiles, self.mic_keys, self.hp_keys = load_lens_profiles(ir_dir)
        self.mic_filter = GearProfileFilter(channels=2, blocksize=self.bs, fs=self.fs)
        self.hp_filter = GearProfileFilter(channels=2, blocksize=self.bs, fs=self.fs)
        self.ku100 = KU100SpatialStage(os.path.join(ir_dir, "ku100_full3d.npz"), self.bs)
        self.asmr_fx = ASMRWhisperFX(ir_dir, self.bs, self.fs)

    def set_mode(self, mode: str) -> None:
        self.mode = str(mode)

    def set_mic_profile(self, name: str, amount: float) -> None:
        self.mic_filter.update(self.profiles.get(name), amount)

    def set_hp_profile(self, name: str, amount: float) -> None:
        self.hp_filter.update(self.profiles.get(name), amount)

    def process(self, indata: np.ndarray) -> np.ndarray:
        out = indata[:, :2].astype(np.float64)
        out = self.mic_filter.process(out)

        if self.mode == "stage":
            out = self.ku100.process_stage(out, wet_mix=self.stage_wet)
        elif self.mode in ("asmr_3d", "mic"):
            wet = self.asmr_fx.process(out, self.ku100, self.bone_gain, preserve_stereo=False)
            d = float(np.clip(self.asmr_depth, 0.0, 1.5))
            if d <= 1.0:
                out = out * (1.0 - d) + wet * d
            else:
                out = wet * (1.0 + 0.25 * (d - 1.0))

        out = self.hp_filter.process(out)
        if abs(self.master_gain - 1.0) > 1e-4:
            out = out * self.master_gain

        if self.mode == "pure":
            return np.clip(out, -1.0, 1.0)
        return np.tanh(out * 0.85) / 0.85 * 0.94
