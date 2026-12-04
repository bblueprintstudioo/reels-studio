# Reels Studio (Mac)

1. Jednou: `bash setup.sh` (ffmpeg, Python prostředí, Playwright, kontrola příkazu `claude`).
2. Dvojklik na **Reels Studio.command** → otevře se http://localhost:4790.
3. Nahrajte video, napište zadání, klikněte **Vytvořit reelsko**. Claude (headless `claude -p`) udělá střih,
   titulky, zoomy a cover; výsledek je v sekci „Ke kontrole“. Připomínky napište do pole, vznikne další verze.

Zakázky jsou ve složce `jobs/`. Pravidla brandu: `CLAUDE.md`, postup: `PRODUCTION.md`, skripty: `pipeline/`.
