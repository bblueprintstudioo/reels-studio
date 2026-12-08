# Postup výroby reelska (pro Clauda ve Studiu)

Pracuješ ve složce zakázky (aktuální adresář). Python je v `$REELS_PY`, aplikace v `$REELS_APP`.
Lucie čeká na výsledek ve Studiu, nic se jí neposílá jinudy. Nepiš jí otázky: rozhodni sám podle zadání,
brandu (CLAUDE.md) a jejích preferencí. Pochybnosti zapiš do `notes.md`.

## Nová zakázka

1. **Příprava** (přeskoč, pokud už existuje `base.mp4` a `audio16k.wav`):
   `"$REELS_PY" "$REELS_APP/pipeline/prep.py"`
2. **Přepis** (přeskoč, pokud existuje `transcript.json`):
   `"$REELS_PY" "$REELS_APP/pipeline/transcribe.py"`
3. **Přečti** `brief.json` (zadání, max. délka, text coveru) a `transcript.txt` (segmenty s čísly a časy).
4. **Napiš `edit.json`** (formát je popsaný v hlavičce `$REELS_APP/pipeline/plan.py` a `cover.py`):
   - `fix`: oprav chyby přepisu v celých segmentech (čeština, smysl věty, odborné výrazy: AI, web, win-win,
     user experience…). Neměň, co Lucie skutečně říká; hovorové tvary („vybraný fotky“) nech.
     Slovo, kterým si nejsi jistý, oprav podle smyslu a zapiš do notes.md.
   - `emph`: nejvýš jedno klíčové slovo v segmentu (ne v každém), přesně jak je napsané včetně interpunkce.
   - `select`: vyber segmenty tak, aby výsledek měl **nejvýš `maxSeconds` (výchozí 60 s)** a dával smysl jako
     příběh: háček na začátku, jádro, silná pointa na konci. Vynech opakování, odbočky, přeřeknutí.
     Délka ≈ součet délek vybraných segmentů minus pauzy; po `plan.py` ji ověř (vypíše „délka“).
   - `cutAfter`: pokud má video skončit uprostřed segmentu (silná věta), uveď slovo a případně `replace` s tečkou.
   - **Efekty**: použij jen ty, které jsou v `brief.effects` (Lucie je zaškrtává ve Studiu). Ke každému si přečti
     `$REELS_APP/effects/<id>.json`, pole `claude` říká, co zapsat do edit.json. Nevybraný efekt nepoužívej
     (např. bez „zoom“ žádné `zooms`, bez „labels“ žádné `labels`). Obrázky k efektům jsou v `src/effects/<id>/`
     očíslované v pořadí, v jakém je Lucie nahrála. Kde je v popisu řečeno, kdy a jak efekt použít, drž se toho.
   - `zooms` (efekt zoom): lehký zoom na obličej na konci každé sekce (pointa, silná věta) a tam, kde o to Lucie
     požádá. Zdrojové časy od začátku do konce věty, 1,5–4,5 s. Typicky 2–4 zoomy na minutu.
   - `labels` (efekt labels): krátký štítek (2–4 slova) na začátku nové sekce, 1–3 na video. U osobních reelsek žádné.
   - `labelTone`: "dark" (výchozí, světlá stěna) nebo "light" pro tmavé pozadí.
   - `screens` (efekty swipe, scroll): úsek musí ležet ve vybraných segmentech. Pohyby ruky najde
     `"$REELS_PY" "$REELS_APP/pipeline/gestures.py" [od do]` (zdrojové časy; zúži hledání na úsek, kde Lucie
     o webu mluví). Ze seznamu ber nejsilnější pohyby správným směrem; když žádný nesedí, dej přechody na konce vět.
     Zoom se během screenshotu nedělá.
   - `cover`: podle zadání. Bez zadání vymysli krátký nadpis (2 řádky, `|` zalomení, jedno slovo `*kurzívou*`).
     `variant` vždy přesně podle `brief.coverVariant` (Lucie ho zaškrtává ve Studiu: „foto“, „svetly“, „tmavy“);
     u „tmavy“ fotka není. `handle: false`, pokud Lucie neřekne jinak. Když je v src/ fotka, použij ji (`photo: true`);
     jinak `frameAt` = zdrojový čas snímku s výrazným výrazem obličeje. Text nesmí zakrýt obličej:
     obličej nahoře/uprostřed → `textY` 70–76; obličej dole → `textY` 26–32.
5. **Ověř plán**: `"$REELS_PY" "$REELS_APP/pipeline/plan.py"` vypíše délku a titulky. Uprav edit.json, dokud
   délka a titulky nesedí (titulky nesmí mít divně utržená slova).
6. **Vyrob**: `"$REELS_PY" "$REELS_APP/pipeline/render.py"` (střih, obličej, titulky, složení, cover; na konci
   nastaví stav „ke kontrole“). Trvá několik minut.
7. **Zkontroluj** 4 snímky (a u efektů se screenshoty i snímek v průběhu efektu) z `out/vN.mp4` (`ffmpeg -ss T -i out/vN.mp4 -frames:v 1 /tmp/x.jpg` a prohlédni)
   a cover `out/cover-vN.png`: titulky nezakrývají ústa, cover text nezakrývá obličej, nic nepřetéká.
   Jen při vážné chybě oprav edit.json a spusť render.py znovu (vznikne další verze).
8. **Napiš `notes.md`** (česky, vykání, krátce, pro Lucii): co je ve videu (délka, co bylo vystřiženo,
   kde jsou zoomy a štítky, text coveru) a seznam slov v titulcích, která má zkontrolovat.

## Storíčka (brief.format = "story")

Když je `brief.format` "story", nejde o reelsko, ale o **storíčko**. Cíl: **ponechat původní video
a přidat jen titulky.** Žádný střih ani ořez obsahu, žádný cover, žádné efekty (zoom, štítky,
screenshoty) a žádná závěrečná karta ani ztmavení/fade – konec nech tak, jak je.

1. **Příprava a přepis** jako u reelska (`prep.py`, `transcribe.py`). Převod na 1080×1920 je v pořádku
   (video z iPhonu je svislé), jen se z obsahu nic nevystřihuje.
2. **`edit.json`**: `select` = všechny segmenty v původním pořadí (nic nevynechávej, délku neřeš).
   `fix` = oprav jen chyby přepisu (jako u reelska). `emph` nejvýš jedno slovo na segment, nebo vynech.
   Žádné `zooms`, `labels`, `screens` ani `cover`.
3. **Titulky** stejný styl jako u reelsek (CLAUDE.md, styl A).
4. **Vyrob** přes `render.py`, ale **bez coveru a bez závěrečného fade** – pokud to render.py dělá
   natvrdo, uprav spuštění nebo skript opatrně tak, aby se u storíčka cover negeneroval a konec
   nezatmíval; jinak nic neměň. Na konci nastav stav „ke kontrole".
5. **`notes.md`** (česky, vykání): krátce co je ve storíčku (délka = původní) a seznam slov v titulcích
   ke kontrole. Cover se u storíčka nedělá.

## Připomínky

Lucie napsala připomínky k poslední verzi (viz `feedback.json`, poslední položka).
1. Přečti `edit.json`, `notes.md` a připomínky. Proveď přesně to, co chce; nic jiného neměň.
2. Pokud připomínka mění styl natrvalo (např. „tohle tam nikdy nechci“), zapiš ji i do `$REELS_APP/CLAUDE.md`
   do části „Preference Lucie“ (krátce, s datem), aby platila pro další reelska.
3. Pokud jde o něco, co edit.json neumí (vzhled titulků, efekt), uprav skript v `$REELS_APP/pipeline/`
   opatrně a jen tak, aby to platilo obecně.
4. `"$REELS_PY" "$REELS_APP/pipeline/render.py"`, kontrola snímků jako výše.
5. Do `notes.md` připiš nahoru „Verze N: co se změnilo“.

## Nový efekt (když Lucie chce efekt, který Studio ještě neumí)

Efekty jsou v `$REELS_APP/effects/`, jeden soubor `<id>.json` na efekt:
`{"id", "order", "name", "desc" (pro Lucii, česky), "default" (zaškrtnutý předem), "input" (volitelně
{"kind": "images", "label"} = Studio nabídne nahrání obrázků do src/effects/<id>/), "claude" (co zapsat do edit.json)}`.
Vykreslení patří do `pipeline/compose.py` (efekty přes obraz) nebo `pipeline/screens.py` (screenshoty);
nová pole edit.json se časy převádí v `pipeline/plan.py`. Nový efekt se ve Studiu objeví sám po obnovení stránky.
Efekt přidávej jen na Luciino přání a nejdřív ho vyzkoušej na zakázce, které se týká.
