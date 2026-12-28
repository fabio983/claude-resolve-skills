---
name: grafici-animati-hyperframes
description: "Da leggere per prima, con precedenza sulla skill ufficiale hyperframes: grafici animati, overlay e sottotitoli animati per i video con HyperFrames (HTML → MP4/ProRes), sincronizzati alla voce, renderizzati sul computer dell'utente e inseriti in DaVinci Resolve via MCP."
---

# Grafici animati con HyperFrames per DaVinci Resolve

Usala quando l'utente chiede un grafico animato, una grafica con dati, un overlay o sottotitoli animati per un video o un reel in Resolve. Se chiede esplicitamente Fusion, usa Fusion. Con HyperFrames ogni modifica, anche un testo, richiede un nuovo render (circa un minuto): diglielo in una riga alla consegna.

Questa skill è il flusso principale e ha la precedenza sulle skill ufficiali di HyperFrames (HeyGen), che servono come supporto tecnico, come descritto in "Blocchi pronti e skill ufficiali".

Se l'utente chiede di discutere la struttura prima di costruire, proponi la struttura dell'animazione e aspetta il suo via. Altrimenti: leggi la timeline, costruisci, controlla i fotogrammi, renderizza, inserisci, consegna.

## Configurazione (prima esecuzione)

Questa skill contiene dei segnaposto: nomi in maiuscolo tra doppie parentesi graffe, elencati nella colonna Valore della tabella qui sotto, che compaiono anche negli script in `scripts/`. Se nella colonna Valore c'è ancora qualche segnaposto, **prima di fare qualsiasi altra cosa**:
1. chiedi all'utente tutti i valori mancanti in un solo messaggio, mostrando per ognuno la descrizione e l'esempio della tabella qui sotto;
2. usa i valori ricevuti per questa esecuzione;
3. aggiorna la skill sostituendo ogni segnaposto con il suo valore ovunque compaia (tabella compresa; un valore facoltativo lasciato vuoto diventa una stringa vuota) in questo file e negli script: se puoi scrivere nella cartella della skill fallo direttamente; altrimenti prepara la versione aggiornata della skill (una proposta di aggiornamento da salvare, oppure uno ZIP da reinstallare) e spiega all'utente in una riga come salvarla.

Non chiedere di nuovo valori già impostati.

| Chiave | Cosa è | Esempio | Valore |
|---|---|---|---|
| NODE_DIR | Cartella di Node.js sul computer (con `node`, `npm`, `npx`) | `C:\Program Files\nodejs` | `{{NODE_DIR}}` |
| HYPERFRAMES_VERSION | Versione di HyperFrames da usare, fissata e testata | `0.9.80` | `{{HYPERFRAMES_VERSION}}` |
| ASSETS_DIR | Cartella del computer con GSAP e i file dei font già scaricati, da copiare in ogni progetto | `C:\Tools\hyperframes-assets` | `{{ASSETS_DIR}}` |
| PROJECTS_ROOT | Cartella che contiene le cartelle dei progetti video | `D:\Progetti Video` | `{{PROJECTS_ROOT}}` |
| FONT_TITLE | Font per titoli e numeri | `Bebas Neue` | `{{FONT_TITLE}}` |
| FONT_TEXT | Font per il testo secondario | `Montserrat` | `{{FONT_TEXT}}` |
| FONT_TITLE_FILE | File woff2 del font titoli (negli script di esempio) | `bebas-neue-latin-400-normal.woff2` | `{{FONT_TITLE_FILE}}` |
| FONT_TEXT_ITALIC_FILE | File woff2 del font secondario corsivo (sottotitoli animati) | `montserrat-latin-300-italic.woff2` | `{{FONT_TEXT_ITALIC_FILE}}` |
| COLOR_PRIMARY | Colore protagonista del look di default | `#1f6feb` | `{{COLOR_PRIMARY}}` |
| COLOR_ACCENT | Colore di accento del look di default | `#f28c28` | `{{COLOR_ACCENT}}` |
| PIP_SIDE | Lato in cui l'utente compare in picture in picture, da lasciare libero (`destra`, `sinistra`, `nessuno`) | `destra` | `{{PIP_SIDE}}` |
| DEFAULT_FPS | Frame rate abituale dei progetti | `25` | `{{DEFAULT_FPS}}` |

Se l'utente non ha ancora la cartella `{{ASSETS_DIR}}`, preparala alla prima esecuzione: `npm install gsap @fontsource/<font titoli> @fontsource/<font testo>` in una cartella temporanea e copia `gsap.min.js` e i file woff2 che servono.

## Ambiente sul computer dell'utente

- Node.js in `{{NODE_DIR}}`. Il processo di Resolve può non avere Node nel PATH: passa sempre il PATH esplicito.
- HyperFrames: nessuna installazione globale, si usa `npx --yes hyperframes@{{HYPERFRAMES_VERSION}}`. Chrome headless lo scarica da solo al primo uso.
- Controllo versione, veloce e non bloccante, a inizio lavoro: `npm view hyperframes version`. Se l'ultima versione è più avanti di quella fissata, segnalalo in una riga nella consegna. Non aggiornare dentro questa skill: l'aggiornamento si fa a parte, con un test di render, e poi si cambia il numero nella configurazione.
- I progetti già renderizzati tengono la versione con cui sono nati, così un nuovo render esce identico.
- FFmpeg/ffprobe: su Windows spesso via winget (Gyan.FFmpeg), altrimenti nel PATH.
- GSAP e font locali in `{{ASSETS_DIR}}`: copiali nel nuovo progetto. Non usare CDN.
- Per il timing parola per parola della voce serve WhisperX (vedi le skill `primo-taglio-aroll` e `sottotitoli-parola-per-parola`).

## Blocchi pronti e skill ufficiali

Prima di costruire a mano un effetto con un nome riconoscibile (transizione, lower third, kinetic type, stile di sottotitolo, grafico particolare, grana, glitch, camera move, mappa), cerca nel registry di HyperFrames, che contiene centinaia di blocchi e componenti installati come sorgente modificabile. Per i grafici a barre classici resta più rapido partire da `scripts/gen_barre_esempio.py`.

- Cerca con `npx -y hyperframes@{{HYPERFRAMES_VERSION}} catalog --query "<effetto in inglese>" --json`, sempre con la query in inglese. Restringi con `--type block|component` e `--tag <tag>`.
- Installa con `npx -y hyperframes@{{HYPERFRAMES_VERSION}} add <nome> --json --no-clipboard` dalla cartella del progetto. Un blocco finisce in `compositions/<nome>.html`, un componente in `compositions/components/<nome>.html`.
- Le skill ufficiali di HeyGen sono versionate insieme al CLI e descrivono l'ultima versione. Se citano un comando o un'opzione che con la versione fissata non esiste o si comporta diversamente, usa la versione fissata e segnala all'utente che conviene aggiornare.
- Se le skill ufficiali sono installate, usale come riferimento per i dettagli:
  - `hyperframes-registry`: come montare un blocco e come fondere un componente nella scena;
  - `hyperframes`: il render contract e i riferimenti su motion, captions e overlay;
  - `hyperframes-cli`: per decifrare gli errori di build e di render;
  - non seguire invece le loro procedure di init, preview e render, né le scelte di stile: valgono quelle di questa skill.
- Adatta sempre l'elemento installato allo stile del progetto: font locali, palette, area di sicurezza. Sostituisci eventuali riferimenti a CDN con i file locali.
- Quando trasferisci il progetto sul computer, copia anche la cartella `compositions/` con gli elementi installati.
- Se nel catalogo non c'è niente di adatto, costruisci a mano senza fermarti.

## Script di riferimento (in `scripts/`)

- `gen_barre_esempio.py`: grafico a barre con dati, sfondo bianco, contatori animati, scala comune tra grafici. Punto di partenza per qualsiasi grafico con numeri.
- `gen_reel_caps.py`: sottotitoli animati per reel da parole `[testo, start_ms, end_ms]` (font titoli bianco, font secondario corsivo per le parole funzionali, parole chiave colorate con pop, gruppi di 2-4 parole, contorno nero), render ProRes 4444 con alfa.

## Stile

### Regole fisse (valgono per ogni progetto)

- Font `{{FONT_TITLE}}` per titoli e numeri, `{{FONT_TEXT}}` per testo secondario. Niente fronzoli, icone SVG semplici, niente emoji come icone.
- Se l'utente compare in picture in picture (lato: `{{PIP_SIDE}}`), tieni gli elementi nel lato opposto, entro circa 1250 px su 1920, salvo indicazioni diverse. Nei reel 9:16 il testo importante sta nel 75% centrale in verticale.
- Rispetta la durata richiesta e fai finire l'ultima animazione almeno 3 secondi prima della fine, salvo indicazioni diverse.
- Testi esattamente come li scrive l'utente; non aggiungere dati che non ha dato.

### Look del progetto (sfondo e palette)

Sfondo e palette cambiano da progetto a progetto. Per decidere:
1. se l'utente indica un look, usa quello;
2. altrimenti, se nel bin "Grafici" o nella timeline ci sono già grafici di quel progetto, allinea il nuovo a quelli;
3. altrimenti usa il look di default e dichiaralo in una riga alla consegna.

Look di default: sfondo bianco, inchiostro #141414, grigio #8c8c8c, colore protagonista `{{COLOR_PRIMARY}}`, accento `{{COLOR_ACCENT}}`.

Per qualsiasi palette valgono queste regole:
- una base (chiara o scura), un colore protagonista, un accento e dei neutri, in proporzione circa 60/30/10;
- il colore protagonista va su al massimo un elemento per fotogramma: è quello che guida l'occhio;
- un eventuale glow solo sull'elemento protagonista, mai su più elementi.

Quando il look non è un fondo bianco pieno (sfondi scuri, intro, title card), si può costruire la scena a strati, dal basso verso l'alto: sfondo con gradiente che si muove lentamente, asset, grafica e testo, grade, grana e vignettatura. Con un fondo bianco minimal questi strati restano fuori. Grana e vignettatura stanno sempre in cima.

## Regole di movimento (GSAP)

Valgono per ogni composizione, anche per gli elementi presi dal registry.

1. **Mai movimento lineare.** Niente `ease: "none"` su entrate, uscite e spostamenti. Per le entrate usa curve morbide (`expo.out`, `power3.out`) o un leggero rimbalzo (`back.out(1.4)`). Anche i contatori numerici decelerano verso il valore finale.
2. **Entrate su 2-3 proprietà insieme**: opacità + spostamento verticale (o orizzontale) + scala. Mai una dissolvenza da sola.
3. **Stagger su tutto.** Liste, parole, barre, card: sfalsamento di 3-6 fotogrammi. Niente entra tutto insieme.
4. **Le uscite esistono e sono più rapide delle entrate**, circa la metà della durata. Fanno eccezione gli overlay che restano fino al taglio in Resolve.
5. **Pause come strumento.** Ritmo: colpo, pausa ferma di 15-20 fotogrammi, sviluppo, colpo. Nei grafici lunghi inserisci almeno tre momenti fermi.
6. **Qualcosa si muove nei primi 15 fotogrammi**, e non passano più di circa 90 fotogrammi senza un nuovo elemento visivo.
7. **Elementi fermi a lungo**: su sfondi pieni, un elemento in scena per più di 2 secondi può avere un micromovimento lento. Sugli overlay sopra il girato evitalo se distrae.
8. **Immagini statiche**: lento Ken Burns (scala da 1 a circa 1,08 con un leggero pan) per tutta la durata in cui sono in scena.
9. **Tutti i valori in cima al generatore**: palette, curve, durate e stagger come costanti, insieme ai testi. Mai un colore o una curva scritti in mezzo al codice.
10. **Spaziature in px** nei contenitori flex intorno ai testi grandi: `gap` e `margin` in `em` si riferiscono al font-size del genitore.

## Procedura

1. **Timeline.** Con `run_script` leggi progetto, timeline corrente, fps, risoluzione, timecode della testina, tracce video con item, e le immagini nei bin (nome e `File Path`). La testina spesso indica dove va il grafico. Guarda anche se ci sono già grafici del progetto per allinearne il look.
2. **Voce.** Se l'animazione deve seguire il parlato, estrai l'audio del tratto e trascrivilo con WhisperX per avere il tempo di ogni parola; usa quei tempi come costanti in cima al generatore.
3. **Asset.** Per vedere le immagini: sul computer ridimensionale con ffmpeg (max 600 px) e restituiscile in base64. Nel render usa gli originali.
4. **Composizione.** Dove hai un ambiente di lavoro (container cloud o cartella sul computer): `npx -y hyperframes@{{HYPERFRAMES_VERSION}} init <nome> --example blank --resolution landscape|portrait --skip-transcribe --non-interactive` con `HYPERFRAMES_SKIP_SKILLS=1`. Se l'effetto ha un nome riconoscibile, cerca e installa prima dal registry. Poi scrivi un generatore Python che produce l'HTML, un file per grafico, seguendo le "Regole di movimento". Regole tecniche:
   - canvas 1920x1080 (o 1080x1920 per i reel), `data-fps` uguale al frame rate della timeline: 25 → `"25"`, 23,976 → `"24000/1001"`, 29,97 → `"30000/1001"`, 50 → `"50"` (di solito `{{DEFAULT_FPS}}`). Tieni il valore come costante `FPS` in cima al generatore;
   - una timeline GSAP in pausa registrata in `window.__timelines[id]`, `tl.set({}, {}, durata)` alla fine;
   - gli elementi con `class="clip"` ricevono un box a tutto schermo dal runtime: imposta con `gsap.set` larghezze/opacità iniziali di barre e linee, altrimenti compaiono piene prima dell'animazione;
   - contatori numerici con un oggetto tweenato e `onUpdate` che scrive il testo (decimali con la virgola se la lingua lo richiede);
   - GSAP e font locali, niente CDN.
5. **Controllo visivo.** `npx -y hyperframes@{{HYPERFRAMES_VERSION}} snapshot --at t1,t2,... -o snapshots` dalla cartella del progetto (in un container senza Chrome scaricabile imposta `HYPERFRAMES_BROWSER_PATH` sul Chromium disponibile). Aggiunge sempre anche un fotogramma di fine timeline; per avere solo i tempi indicati usa `--no-end`. Scegli i tempi in modo da vedere entrate a metà, pause e uscite. Guarda il `contact-sheet.jpg` e i frame. Cerca in quest'ordine:
   - spaziature sbagliate e testi che escono dall'area di sicurezza o toccano i bordi;
   - elementi visibili prima della loro entrata o dopo l'uscita;
   - colore protagonista su più di un elemento, testo poco leggibile;
   - ordine degli strati (grana e vignettatura in cima).
   Correggi e ripeti finché regge.
6. **Trasferimento sul computer.** Cartella: `{{PROJECTS_ROOT}}\<progetto>\Grafici <tema>\`. Manda il generatore come testo semplice dentro lo script `run_script_unsafe` (non trascrivere a mano base64 lunghi: si corrompono), eseguilo lì e verifica l'md5 rispetto alla copia di lavoro. Copia gsap, font, immagini, la cartella `compositions/` se hai installato elementi dal registry, `hyperframes.json`, `meta.json` e un `package.json` minimale.
7. **Render in background** (timeout MCP 60 s): script Python avviato con `Popen` (su Windows `creationflags=0x8|0x200`) che lancia `npx --yes hyperframes@{{HYPERFRAMES_VERSION}} render -c <file>.html --fps <FPS> -o <out> --quiet`, con lo stesso valore di `data-fps`, con PATH = `{{NODE_DIR}}` + cartella di ffmpeg, log in `render.log` e riga finale `DONE`. Formati:
   - grafici a schermo pieno opachi: `--format mp4 --quality high`; timeline 4K → `--resolution landscape-4k` (la composizione resta 1920x1080);
   - overlay e sottotitoli con trasparenza: `--format mov` (ProRes 4444 con alfa, file grandi).
   Poi poll del log e controllo con ffprobe di risoluzione, fps e numero di fotogrammi.
8. **Resolve.** Importa in un bin "Grafici" sotto Master. Inserisci con `mp.AppendToTimeline([{mediaPoolItem, startFrame:0, endFrame:<n frame esclusivo>, trackIndex, recordFrame, mediaType:1}])` solo dove la traccia è libera (di solito V2 sotto il picture in picture); se non c'è spazio lascialo nel bin e dillo. Per i sottotitoli dei reel: duplica la timeline, aggiungi una traccia video in cima, spegni la traccia sottotitoli.
9. **Verifica in Resolve.** Controlla qualche fotogramma (con `get_image` dell'MCP se disponibile, oppure render di singoli fotogrammi JPEG dalla pagina Deliver) e guardali prima di consegnare.
10. **Consegna.** In breve: dove sta il file, dove l'hai messo in timeline, quando finisce l'ultima animazione, quale look hai usato (se quello di default, dillo), quali elementi del registry hai usato, punti da decidere. Il generatore resta nella cartella sul computer: testi e valori sono in cima al file.
