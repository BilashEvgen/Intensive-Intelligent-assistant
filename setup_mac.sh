#!/bin/bash
# Одноразове налаштування голосового асистента на macOS.
set -e
cd "$(dirname "$0")"

if ! command -v brew >/dev/null 2>&1; then
  echo "Потрібен Homebrew: https://brew.sh"
  exit 1
fi

# PyAudio збирається з portaudio
brew list portaudio >/dev/null 2>&1 || brew install portaudio

python3 -m venv venv
source venv/bin/activate
pip install --upgrade pip

BREW_PREFIX="$(brew --prefix)"
export CFLAGS="-I${BREW_PREFIX}/include"
export LDFLAGS="-L${BREW_PREFIX}/lib"
pip install -r requirements.txt

python manage.py migrate
python manage.py load_defaults
echo
echo "Готово. Запуск: ./run_mac.sh"
