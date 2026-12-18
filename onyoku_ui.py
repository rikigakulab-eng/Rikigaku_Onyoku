import os, tkinter as tk, webbrowser, ctypes
from tkinter import messagebox, ttk
import numpy as np, sounddevice as sd
from engines.live_core import LiveASMRProcessor, load_lens_profiles
from switcher.audio_switcher import AudioDeviceSwitcher

def find_wasapi(kw, is_in):
    w = next((i for i, a in enumerate(sd.query_hostapis()) if "WASAPI" in a["name"]), None)
    key = "max_input_channels" if is_in else "max_output_channels"
    for i, d in enumerate(sd.query_devices()):
        if w is not None and d["hostapi"] != w: continue
        if kw in d["name"].lower() and d[key] >= 1: return i, d
    return None, None

def get_default_wasapi(is_in):
    idx = sd.default.device[0 if is_in else 1]
    if idx is None or idx < 0: return None, None
    dev = sd.query_devices(idx)
    if "cable" in dev["name"].lower(): return None, None
    w = next((i for i, a in enumerate(sd.query_hostapis()) if "WASAPI" in a["name"]), None)
    key = "max_input_channels" if is_in else "max_output_channels"
    for i, d in enumerate(sd.query_devices()):
        if w is not None and d["hostapi"] != w: continue
        if d[key] >= 1 and (dev["name"].lower() in d["name"].lower() or d["name"].lower() in dev["name"].lower()):
            return i, d
    return idx, dev

def check_vbcable():
    _, ci = find_wasapi("cable input", False); _, co = find_wasapi("cable output", True)
    if not ci or not co:
        if messagebox.askyesno("VB-Cable 必須", "VB-Cableが見つかりません。ダウンロードページを開きますか？"):
            webbrowser.open("https://vb-audio.com")
        return False
    return True

class LiveApp:
    def __init__(self, r):
        self.r = r; r.title("力学音浴室 - Pure Virtual Gear"); r.configure(bg="#18181b")
        self.stream, self.proc, self.bypass = None, None, False
        self.mode = tk.StringVar(value="pure"); self.switcher = AudioDeviceSwitcher()
        r.protocol("WM_DELETE_WINDOW", self.on_close)

        st = ttk.Style()
        try:
            st.theme_use("clam")
            st.configure("Dark.TCombobox", fieldbackground="#27272a", background="#3f3f46", foreground="#f4f4f5", arrowcolor="#f4f4f5")
            st.map("Dark.TCombobox", fieldbackground=[("readonly", "#27272a")], foreground=[("readonly", "#f4f4f5")])
        except Exception: pass

        tk.Label(r, text="力学音浴室 (Pure Virtual Gear)", font=("Meiryo", 12, "bold"), fg="#f4f4f5", bg="#18181b").pack(pady=(12, 6))

        ir_dir = os.path.join(os.path.dirname(__file__), "ir_data")
        _, mic_keys, hp_keys = load_lens_profiles(ir_dir)
        gf = tk.LabelFrame(r, text=" ★ 仮想機材プロファイル (Mic / Headphone) ", fg="#38bdf8", bg="#18181b", font=("Meiryo", 9, "bold"))
        gf.pack(fill="x", padx=18, pady=6)

        self.var_mic, self.var_mic_a = tk.StringVar(value=mic_keys[0]), tk.DoubleVar(value=1.00)
        self.var_hp, self.var_hp_a = tk.StringVar(value=hp_keys[0]), tk.DoubleVar(value=1.00)

        for lbl, v_n, keys, v_a in [("Mic 特性", self.var_mic, mic_keys, self.var_mic_a), ("HP 特性", self.var_hp, hp_keys, self.var_hp_a)]:
            f1 = tk.Frame(gf, bg="#18181b"); f1.pack(fill="x", padx=8, pady=(6, 1))
            tk.Label(f1, text=lbl, fg="#e4e4e7", bg="#18181b", width=7, anchor="w", font=("Meiryo", 8, "bold")).pack(side="left")
            cb = ttk.Combobox(f1, textvariable=v_n, values=keys, state="readonly", style="Dark.TCombobox", font=("Meiryo", 8))
            cb.pack(side="left", fill="x", expand=True); cb.bind("<<ComboboxSelected>>", self.sync_gear)
            f2 = tk.Frame(gf, bg="#18181b"); f2.pack(fill="x", padx=8, pady=(0, 6))
            tk.Label(f2, text="適用度", fg="#71717a", bg="#18181b", width=7, anchor="w", font=("Meiryo", 8)).pack(side="left")
            tk.Scale(f2, from_=-1.5, to=1.5, resolution=0.05, orient="horizontal", variable=v_a, command=self.sync_gear, bg="#18181b", fg="#f4f4f5", highlightthickness=0, troughcolor="#27272a").pack(side="left", expand=True, fill="x")

        mf = tk.LabelFrame(r, text=" 動作モード ", fg="#a1a1aa", bg="#18181b", font=("Meiryo", 8, "bold"))
        mf.pack(fill="x", padx=18, pady=6)
        for t, v in [("ピュア", "pure"), ("前方ステージ", "stage"), ("ASMR立体", "asmr_3d")]:
            tk.Radiobutton(mf, text=t, variable=self.mode, value=v, command=self.on_mode, fg="#e4e4e7", bg="#18181b", selectcolor="#27272a", font=("Meiryo", 8, "bold")).pack(side="left", expand=True, pady=4)

        self.slider_box = tk.Frame(r, bg="#18181b")
        self.slider_box.pack(fill="x", padx=20, pady=2)

        self.vars, self.rows = {}, {}
        specs = [
            ("空間広がり", "stage_wet", 0.28, 0.8),
            ("立体深さ", "asmr_depth", 0.85, 1.5),
            ("骨伝導ボディ", "bone_gain", 0.85, 2.0),
            ("マスター音量", "master_gain", 1.0, 1.5),
        ]
        for l, k, d, m in specs:
            f = tk.Frame(self.slider_box, bg="#18181b")
            tk.Label(f, text=l, fg="#a1a1aa", bg="#18181b", width=12, anchor="w", font=("Meiryo", 8)).pack(side="left")
            v = tk.DoubleVar(value=d); self.vars[k] = v
            tk.Scale(f, from_=0.0, to=m, resolution=0.05, orient="horizontal", variable=v, command=self.sync, bg="#18181b", fg="#f4f4f5", highlightthickness=0, troughcolor="#27272a").pack(side="left", expand=True, fill="x")
            self.rows[k] = f

        self.ab_btn = tk.Button(r, text="👁 押している間だけ100%原音 (A/B比較)", font=("Meiryo", 9, "bold"), bg="#27272a", fg="#e4e4e7", activebackground="#3f3f46", relief="flat", height=1)
        self.ab_btn.pack(fill="x", padx=22, pady=(8, 2))
        self.ab_btn.bind("<ButtonPress-1>", lambda e: setattr(self, "bypass", True))
        self.ab_btn.bind("<ButtonRelease-1>", lambda e: setattr(self, "bypass", False))

        self.btn = tk.Button(r, text="▶ 稼働開始", font=("Meiryo", 11, "bold"), bg="#2563eb", fg="white", relief="flat", command=self.toggle, height=2)
        self.btn.pack(fill="x", padx=22, pady=(4, 4))
        self.st = tk.Label(r, text="待機中", fg="#71717a", bg="#18181b", font=("Meiryo", 8)); self.st.pack(pady=(0, 10))

        self.on_mode()
        r.after(200, check_vbcable)

    def on_mode(self):
        m = self.mode.get()
        if self.proc: self.proc.set_mode(m)
        for f in self.rows.values(): f.pack_forget()
        visible = {
            "pure": ["master_gain"],
            "stage": ["stage_wet", "master_gain"],
            "asmr_3d": ["asmr_depth", "bone_gain", "master_gain"],
        }.get(m, ["master_gain"])
        for k in visible: self.rows[k].pack(fill="x", pady=2)
        self.r.update_idletasks()
        self.r.geometry(f"440x{self.r.winfo_reqheight()}")

    def sync(self, _=None):
        if self.proc:
            for k, v in self.vars.items(): setattr(self.proc, k, v.get())

    def sync_gear(self, _=None):
        if self.proc:
            self.proc.set_mic_profile(self.var_mic.get(), self.var_mic_a.get())
            self.proc.set_hp_profile(self.var_hp.get(), self.var_hp_a.get())

    def toggle(self):
        if self.stream:
            self.bypass = not self.bypass
            self.btn.config(text="⏸ バイパス中 (クリックで再開)" if self.bypass else "■ 生音バイパスへ切替", bg="#52525b" if self.bypass else "#dc2626")
            return
        if not check_vbcable(): return
        ii, idv = find_wasapi("cable output", True)
        oi, odv = get_default_wasapi(False)
        if not odv: oi, odv = find_wasapi("realtek", False)
        if not odv: oi, odv = find_wasapi("ヘッドホン", False)
        if not odv: messagebox.showerror("エラー", "再生機器が見つかりません"); return
        self.switcher.backup_and_switch("CABLE Input", None)

        fs = int(odv["default_samplerate"]); ich = min(2, int(idv["max_input_channels"]))
        self.proc = LiveASMRProcessor(os.path.join(os.path.dirname(__file__), "ir_data"), fs, 2048, self.mode.get())
        self.sync(); self.sync_gear()
        def cb(i, o, f, t, s):
            st_in = i if i.shape[1] >= 2 else np.column_stack([i[:, 0], i[:, 0]])
            o[:] = st_in if self.bypass else self.proc.process(st_in)
        self.stream = sd.Stream(device=(ii, oi), samplerate=fs, blocksize=2048, channels=(ich, 2), callback=cb)
        self.stream.start()
        self.btn.config(text="■ 生音バイパスへ切替", bg="#dc2626")
        self.st.config(text=f"稼働中: {odv['name'][:28]}")

    def on_close(self):
        if self.stream:
            try: self.stream.stop(); self.stream.close()
            except Exception: pass
        self.switcher.restore(); self.r.destroy()

_href = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_uint)(lambda c: (app.switcher.restore(), False)[1] if "app" in globals() else False)
ctypes.windll.kernel32.SetConsoleCtrlHandler(_href, True)
r = tk.Tk(); app = LiveApp(r)
try: r.mainloop()
finally: app.switcher.restore()
