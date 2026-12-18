from __future__ import annotations
import os
import numpy as np
from scipy.io import wavfile

class OLAConvolver:
    def __init__(self, ir_len: int, channels: int, blocksize: int):
        self.ir_len, self.ch, self.bs = int(ir_len), int(channels), int(blocksize)
        self.n_fft = 1 << int(np.ceil(np.log2(max(self.bs + self.ir_len - 1, 2))))
        self.tail = np.zeros((max(self.ir_len - 1, 1), self.ch), dtype=np.float64)

    def process(self, mono: np.ndarray, ir: np.ndarray) -> np.ndarray:
        S = np.fft.rfft(mono, n=self.n_fft)[:, None]
        H = np.fft.rfft(ir, n=self.n_fft, axis=0)
        conv = np.fft.irfft(S * H, n=self.n_fft, axis=0)[: self.bs + self.ir_len - 1]
        t_len = min(len(self.tail), len(conv))
        conv[:t_len] += self.tail[:t_len]
        self.tail[:t_len] = conv[self.bs : self.bs + t_len]
        return conv[: self.bs]

def load_ir_wav(path: str, decay_ms: float = 8.5, fs: int = 44100) -> np.ndarray:
    _, d = wavfile.read(path)
    ir = d.astype(np.float64) / 32768.0
    if ir.ndim == 1:
        ir = np.column_stack([ir, ir])
    pk = int(np.argmax(np.max(np.abs(ir), axis=1)))
    st = max(0, pk - 2)
    al = np.zeros_like(ir)
    al[: len(ir) - st] = ir[st:]
    al *= np.exp(-(np.arange(len(al)) / float(fs)) * 1000.0 / decay_ms)[:, None]
    nz = np.where(np.max(np.abs(al), axis=1) > 1e-4)[0]
    return al[: min(int(nz[-1]) + 1, len(al))] if len(nz) > 0 else al[:512]
