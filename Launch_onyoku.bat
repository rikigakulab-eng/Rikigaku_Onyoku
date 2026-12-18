@echo off
cd /d "%~dp0"

:: 必要なライブラリ（numpy, scipy, sounddevice）が入っていなければ自動インストール
python -c "import numpy, scipy, sounddevice" 2>nul
if errorlevel 1 (
    echo 初回準備：必要な音声処理ライブラリをインストールしています...
    python -m pip install -r requirements.txt
)

:: 黒い画面（コマンドプロンプト）を出さずにUIを起動
start "" pythonw onyoku_ui.py