from __future__ import annotations
import os
import numpy as np
from scipy.signal import butter, lfilter, lfilter_zi
from .dsp_utils import OLAConvolver, load_ir_wav
from .spatial_stage import KU100SpatialStage

class ASMRWhisperFX:
    """ASMR・囁き専用エンジン（クリア化済み：箱鳴り抑制・1600Hz頭影・声分離）"""
    def __init__(self, ir_dir: str, blocksize: int, fs: int = 48000):
        self.bs, self.fs = int(blocksize), int(fs)
        nyq = 0.5 * self.fs

        bl = load_ir_wav(os.path.join(ir_dir, "bone_left_zygoma.wav"), 8.5, fs)
        br = load_ir_wav(os.path.join(ir_dir, "bone_right_zygoma.wav"), 8.5, fs)
        bb = load_ir_wav(os.path.join(ir_dir, "bone_occipital.wav"), 8.5, fs)
        m_len = max(len(bl), len(br), len(bb))
        pad = lambda x: np.pad(x, ((0, m_len - len(x)), (0, 0)))
        self.bone_stack = np.hstack([pad(bl), pad(br), pad(bb)])
        self.bone_ola = OLAConvolver(m_len, 6, blocksize)

        oral_path = os.path.join(ir_dir, "oral_14_full.npz")
        self.has_oral = os.path.exists(oral_path)
        if self.has_oral:
            d = np.load(oral_path)
            self.names = [str(x) for x in d["names"]]
            irs_raw = d["irs"].astype(np.float64)
            t_ms = (np.arange(irs_raw.shape[1]) / float(fs)) * 1000.0
            self.oral_irs = irs_raw * np.exp(-t_ms / 11.0)[None, :]
            self.oral_ola = OLAConvolver(self.oral_irs.shape[1], 1, blocksize)
            self.prev_oral = self.oral_irs[0].copy()

        self.be, self.ae = butter(2, 1.6 / nyq, "lowpass")
        self.ze = lfilter_zi(self.be, self.ae) * 0.0
        self.bhi, self.ahi = butter(2, 180.0 / nyq, "highpass")
        self.zhl, self.zhr = lfilter_zi(self.bhi, self.ahi) * 0.0, lfilter_zi(self.bhi, self.ahi) * 0.0
        self.blo, self.alo = butter(2, 240.0 / nyq, "lowpass")
        self.zbl, self.zbr = lfilter_zi(self.blo, self.alo) * 0.0, lfilter_zi(self.blo, self.alo) * 0.0
        self.bshd, self.ashd = butter(2, 1600.0 / nyq, "lowpass")
        self.zshd_l, self.zshd_r = lfilter_zi(self.bshd, self.ashd) * 0.0, lfilter_zi(self.bshd, self.ashd) * 0.0
        self.ph_traj = 0.0

    def process(self, stereo: np.ndarray, ku100: KU100SpatialStage, bone_gain: float, preserve_stereo: bool) -> np.ndarray:
        mid = 0.5 * (stereo[:, 0] + stereo[:, 1])
        side = 0.5 * (stereo[:, 0] - stereo[:, 1])
        mask = np.clip(1.0 - (np.abs(side) / (np.abs(mid) + np.abs(side) + 1e-6)) * 1.35, 0.15, 1.0)
        vocal, bg = mid * mask, mid * (1.0 - mask)

        env, self.ze = lfilter(self.be, self.ae, np.abs(vocal), zi=self.ze)
        ne = np.clip(np.maximum(0.0, env - 0.008) * 6.5, 0.0, 1.0)
        spk = np.clip(ne * 2.8, 0.0, 1.0)

        oral_v = vocal
        if self.has_oral:
            target = self.oral_irs[0]
            self.prev_oral = 0.6 * self.prev_oral + 0.4 * target
            wet = self.oral_ola.process(vocal, self.prev_oral[:, None])[:, 0]
            oral_v = vocal * 0.88 + wet * 0.18

        phs = self.ph_traj + np.cumsum((2.0 * np.pi / 7.5 + 2.8 * ne) / self.fs)
        self.ph_traj = float(phs[-1] % (2.0 * np.pi))
        nx = np.tanh(2.0 * np.sin(phs)) if not preserve_stereo else np.clip(np.tanh(1.5 * np.sin(phs)) * 0.6, -1.0, 1.0)
        gap = 0.010 + 0.040 * (1.0 - spk)

        nx_last = float(nx[-1])
        gap_last = float(gap[-1])
        px_last = (0.075 + gap_last) * nx_last
        py_last = -(0.080 + gap_last) * float(np.sqrt(max(0.0, 1.0 - nx_last * nx_last)))

        air = ku100.process_point(oral_v, px_last, py_last, 0.0)
        al, self.zhl = lfilter(self.bhi, self.ahi, air[:, 0], zi=self.zhl)
        ar, self.zhr = lfilter(self.bhi, self.ahi, air[:, 1], zi=self.zhr)

        bc = self.bone_ola.process(vocal, self.bone_stack)
        wl, wr, wb = np.maximum(0.0, -nx)**1.3, np.maximum(0.0, nx)**1.3, (1.0 - np.abs(nx))**1.4
        bf = wl[:, None]*bc[:, 0:2] + wr[:, None]*bc[:, 2:4] + wb[:, None]*bc[:, 4:6]
        bl, self.zbl = lfilter(self.blo, self.alo, bf[:, 0], zi=self.zbl)
        br, self.zbr = lfilter(self.blo, self.alo, bf[:, 1], zi=self.zbr)

        gl, gr = np.clip(0.70 - 0.50 * nx, 0.15, 1.20), np.clip(0.70 + 0.50 * nx, 0.15, 1.20)
        inst_l, inst_r = bg * 0.65 + side * 1.10, bg * 0.65 - side * 1.10
        raw_l = (oral_v * 0.45 + al * 1.10) * gl + bl * 0.55 * bone_gain * gl + inst_l
        raw_r = (oral_v * 0.45 + ar * 1.10) * gr + br * 0.55 * bone_gain * gr + inst_r

        shd_l, self.zshd_l = lfilter(self.bshd, self.ashd, raw_l, zi=self.zshd_l)
        shd_r, self.zshd_r = lfilter(self.bshd, self.ashd, raw_r, zi=self.zshd_r)
        opp_l, opp_r = np.maximum(0.0, nx)**1.5, np.maximum(0.0, -nx)**1.5
        return np.column_stack([raw_l * (1.0 - 0.38 * opp_l) + shd_l * (0.38 * opp_l), raw_r * (1.0 - 0.38 * opp_r) + shd_r * (0.38 * opp_r)])
