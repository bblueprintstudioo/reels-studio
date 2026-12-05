#!/bin/bash
cd "$(dirname "$0")"
export PATH="/opt/homebrew/bin:/usr/local/bin:$HOME/.local/bin:$HOME/.npm-global/bin:/usr/sbin:/sbin:$PATH"

# Když už jedna instance Studia běží, ukončit ji (jinak by port 4790 byl obsazený)
lsof -ti tcp:4790 | xargs kill 2>/dev/null
sleep 0.5

# --- Samoaktualizace: stáhne nejnovější verzi Studia z GitHubu ---
# Aktualizuje jen soubory kódu. Zakázky (jobs/), .venv a node_modules zůstávají.
SRC="$HOME/.reel-studio-src"
if [ -d "$SRC/.git" ]; then
  echo "Hledám aktualizace Studia…"
  if git -C "$SRC" pull --ff-only --quiet 2>/dev/null; then
    while IFS= read -r f; do
      # Sám sebe nepřepisovat – jinak by macOS po každé aktualizaci znovu blokoval spuštění.
      [ "$f" = "Reels Studio.command" ] && continue
      mkdir -p "$(dirname "$f")"
      cp "$SRC/studio-mac/$f" "$f"
    done < <(git -C "$SRC/studio-mac" ls-files)
    echo "Studio je v nejnovější verzi."
  else
    echo "Aktualizaci se teď nepodařilo stáhnout (offline?) – spouštím stávající verzi."
  fi
fi
# --- konec samoaktualizace ---

(sleep 1.5; open http://localhost:4790) &
node server.js
