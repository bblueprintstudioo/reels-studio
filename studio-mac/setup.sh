#!/bin/bash
# Instalace Reels Studia na Macu (jednou). Spuštění: bash setup.sh
set -e
cd "$(dirname "$0")"
if ! command -v brew >/dev/null; then echo "Chybí Homebrew: https://brew.sh"; exit 1; fi
brew list ffmpeg >/dev/null 2>&1 || brew install ffmpeg
command -v node >/dev/null || brew install node
command -v python3.12 >/dev/null || brew install python@3.12
[ -d .venv ] || python3.12 -m venv .venv
.venv/bin/pip install -q --upgrade pip
.venv/bin/pip install -q -r requirements.txt
npm install --silent
npx playwright install chromium
ffmpeg -hide_banner -filters 2>/dev/null | grep -q zscale && echo "ffmpeg: zscale OK" || echo "POZOR: ffmpeg nemá zscale (HDR převod)"
command -v claude >/dev/null && echo "claude: OK" || echo "POZOR: chybí příkaz claude (npm i -g @anthropic-ai/claude-code a jednou spustit 'claude' pro přihlášení)"
echo "Model pro titulky se stáhne při prvním reelsku (asi 3 GB)."
echo "Hotovo. Studio spustíte dvojklikem na 'Reels Studio.command'."
