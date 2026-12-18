import os
import subprocess
import sys

class AudioDeviceSwitcher:
    def __init__(self, svv_path="SoundVolumeView.exe", backup_file="audio_backup.spr"):
        base_dir = getattr(sys, '_MEIPASS', os.path.dirname(os.path.abspath(__file__)))
        self.svv_path = os.path.join(base_dir, svv_path)
        self.backup_file = os.path.join(os.path.dirname(os.path.abspath(sys.argv[0])), backup_file)

    def _run(self, args):
        startupinfo = subprocess.STARTUPINFO()
        startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        subprocess.run([self.svv_path] + args, startupinfo=startupinfo, check=False)

    def backup_and_switch(self, playback_name="CABLE Input", recording_name="CABLE Output"):
        if not os.path.exists(self.svv_path):
            print("SoundVolumeView.exe が見つかりません")
            return

        if not os.path.exists(self.backup_file):
            self._run(["/SaveProfile", self.backup_file])

        if playback_name:
            self._run(["/SetDefault", playback_name, "all"])
        if recording_name:
            self._run(["/SetDefault", recording_name, "all"])

    def restore(self):
        if os.path.exists(self.backup_file) and os.path.exists(self.svv_path):
            self._run(["/LoadProfile", self.backup_file])
            try:
                os.remove(self.backup_file)
            except OSError:
                pass
