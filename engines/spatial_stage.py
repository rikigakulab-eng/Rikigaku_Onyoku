from __future__ import annotations
import numpy as np
from .dsp_utils import OLAConvolver

class KU100SpatialStage:
    def __init__(self, npz_path: str, blocksize: int):
        d = np.load(npz_path)
        self.uvecs = d["unit_vecs"].astype(np.float64)
        self.irs = d["irs"].astype(np.float64)
        self.ola_l = OLAConvolver(self.irs.shape[1], 2, blocksize)
        self.ola_r = OLAConvolver(self.irs.shape[1], 2, blocksize)
        self.prev_ir = self.irs[0].copy()
        # 音楽・動画用の前方30度理想スピーカー定位（こもりゼロの自然な頭外定位）
        self.stage_ir_l = self._get_dir_ir(-0.5, 0.866, 0.0)
        self.stage_ir_r = self._get_dir_ir(0.5, 0.866, 0.0)

    def _get_dir_ir(self, vx: float, vy: float, vz: float) -> np.ndarray:
        u = np.array([vx, vy, vz]) / (np.sqrt(vx * vx + vy * vy + vz * vz) + 1e-12)
        dots = self.uvecs @ u
        idx = np.argpartition(dots, -4)[-4:]
        w = 1.0 / (np.maximum(1.0 - np.clip(dots[idx], -1.0, 1.0), 1e-8) ** 1.5)
        w /= np.sum(w)
        return np.tensordot(w, self.irs[idx], axes=(0, 0))

    def process_stage(self, stereo: np.ndarray, wet_mix: float = 0.28) -> np.ndarray:
        if wet_mix <= 1e-3:
            return stereo
        bin_l = self.ola_l.process(stereo[:, 0], self.stage_ir_l)
        bin_r = self.ola_r.process(stereo[:, 1], self.stage_ir_r)
        return stereo * (1.0 - wet_mix) + (bin_l + bin_r) * wet_mix

    def process_point(self, mono: np.ndarray, vx: float, vy: float, vz: float) -> np.ndarray:
        target_ir = self._get_dir_ir(vx, vy, vz)
        self.prev_ir = 0.72 * self.prev_ir + 0.28 * target_ir
        return self.ola_l.process(mono, self.prev_ir)
