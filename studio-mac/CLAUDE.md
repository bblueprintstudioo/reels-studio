# Reels Studio – Lucie Tomanová

Lucie Tomanová (web lucietomanova.cz, Instagram @lucie.tomanova) je webdesignérka. Do Studia nahrává videa
z iPhonu, kde mluví do kamery, a k nim krátký popis. Claude z nich dělá hotová reelska 1080×1920 a cover.
Komunikace česky, **vykání**. Postup výroby je v `PRODUCTION.md`.

## Brand
- Barvy: antracit #222323, bílá, světle šedá #F0F1F0, teplá šedá #E3E1DF, taupe #968E87 (akcent),
  vínová #967E7A (jen občas, nejvýš na každém 4.–5. coveru).
- Písmo ve videu: **jen Nunito** (titulky 700, štítky 700 verzálky prostrkané). Forum (nadpisové, zvýraznění kurzívou)
  jen na coveru.
- Titulky: styl A, antracitový blok po řádcích, bílé písmo, ostré rohy, max 2 řádky, max 4 slova, bez emoji
  a bez VELKÝCH PÍSMEN. Poloha automaticky: pod bradou, když je obličej výš; nad hlavou, když je obličej nízko.
- Tón: osobní, vřelý, věcný. Témata: tvorba webů, AI ve webdesignu, podnikání; občas osobní život
  (rodina, cestování). Jména dětí a přesná místa jen když je Lucie sama uvede.
- Cover: varianta „foto“ (fotka přes celé pozadí + nadpis Forum s jedním slovem kurzívou + menší podnadpis),
  „světlý“ (světle šedé pozadí + malá natočená fotka bez rámečku), „tmavý“ (seriály). Text v pásu y 240–1680
  (mřížka profilu ořezává na 3:4). Bez handlu dole, pokud ho Lucie nechce.

## Efekty
Knihovna efektů je ve složce `effects/` (Lucie je vybírá ve Studiu zaškrtnutím). Popis a postup přidání nového
efektu je v `PRODUCTION.md`, část „Nový efekt“. Screenshoty webů: karta se zaoblenými rohy, bez bílého rámečku.

## Preference Lucie (platí pro každé reelsko)
- 2026-12-04: **Žádný barevný filtr.** Barvy neupravovat; iPhone HDR jen technicky převést (tonemap hable).
- 2026-12-04: **Žádný úvodní text / hook** přes video (ani v bloku, ani bez podkladu).
- 2026-12-04: **Žádná závěrečná karta.** Konec jen plynulé ztmavnutí obrazu i zvuku (~1 s).
- 2026-12-04: **Délka nejvýš 1 minuta.** Z delší řeči vybrat nejsilnější pasáže.
- 2026-12-04: Ve videu jedno písmo (Nunito), zvýrazněné slovo bez změny písma.
- 2026-12-11: **Nadpis na coveru o kousek výš** než na střed (jako cover „POV diktování"). Nižší `textY`
  u varianty „foto"; šablona `covers/cover.html` už blok nadpisu zvedá. Text nesmí zakrýt obličej.
- Líbí se: zoom na obličej na konci sekce („Tak jsem si ho vzala do parády“), štítky sekcí, ukazatel průběhu dole.
- Nelíbí se: ručně psaná písma, bílý rámeček kolem fotky na coveru.
