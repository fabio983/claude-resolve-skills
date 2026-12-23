---
name: pacchetto-pubblicazione
description: "Chiusura di un progetto DaVinci Resolve: render finale con il preset dell'utente via MCP, trascrizione WhisperX dell'export, SRT corretto per YouTube, SRT tradotto in inglese, e in chat capitoli, 5 titoli, descrizione SEO con link e disclosure sponsor, tag. Specchio di primo-taglio-aroll."
---

# Pacchetto di pubblicazione

La skill chiude un progetto, così come `primo-taglio-aroll` lo apre.

Cosa consegna:
- l'export finale nella cartella di render del progetto;
- l'SRT corretto per YouTube accanto all'export;
- l'SRT in inglese, tradotto dall'italiano corretto (se la lingua del video è diversa, traduci dalla lingua del video; se l'utente non vuole la traduzione, salta il passo 5);
- la proposta di capitoli **in chat**, pronta da copiare (nessun file);
- **in chat**, pronti da copiare: 5 titoli, la descrizione (parte visibile per la SEO, link, disclosure sponsor) e i tag per YouTube Studio.

## Configurazione (prima esecuzione)

Questa skill contiene dei segnaposto: nomi in maiuscolo tra doppie parentesi graffe, elencati nella colonna Valore della tabella qui sotto. Se nella colonna Valore c'è ancora qualche segnaposto, **prima di fare qualsiasi altra cosa**:
1. chiedi all'utente tutti i valori mancanti in un solo messaggio, mostrando per ognuno la descrizione e l'esempio della tabella qui sotto;
2. usa i valori ricevuti per questa esecuzione;
3. aggiorna la skill sostituendo ogni segnaposto con il suo valore ovunque compaia (tabella compresa; un valore facoltativo lasciato vuoto diventa una stringa vuota) in questo file: se puoi scrivere nella cartella della skill fallo direttamente; altrimenti prepara la versione aggiornata della skill (una proposta di aggiornamento da salvare, oppure uno ZIP da reinstallare) e spiega all'utente in una riga come salvarla.

Non chiedere di nuovo valori già impostati.

| Chiave | Cosa è | Esempio | Valore |
|---|---|---|---|
| WHISPERX_BIN_DIR | Cartella che contiene gli eseguibili `whisperx` e `python` del venv | `C:\Tools\whisperx\.venv\Scripts` | `{{WHISPERX_BIN_DIR}}` |
| MODULES_DIR | Cartella del computer dove tenere i moduli Python delle skill | `C:\Tools\whisperx` | `{{MODULES_DIR}}` |
| LANGUAGE | Lingua del video (codice WhisperX) | `it` | `{{LANGUAGE}}` |
| COMPUTE_TYPE | `float16` con GPU NVIDIA, `int8` se WhisperX gira su CPU | `float16` | `{{COMPUTE_TYPE}}` |
| PROJECTS_ROOT | Cartella che contiene le cartelle dei progetti video, una per progetto Resolve | `D:\Progetti Video` | `{{PROJECTS_ROOT}}` |
| RENDER_PRESET | Nome del preset di render di Resolve per l'export finale | `YouTube Export` | `{{RENDER_PRESET}}` |
| RENDER_SUBFOLDER | Sottocartella del progetto in cui finisce l'export (vuoto se l'export va nella radice del progetto) | `Rendering` | `{{RENDER_SUBFOLDER}}` |
| SCRIPT_SOURCE | Dove tieni gli script dei video | `Notion`, `Google Docs`, `incollato in chat` | `{{SCRIPT_SOURCE}}` |
| TITLE_MAX_CHARS | Lunghezza massima dei titoli, per vederli interi nella home di YouTube | `65` | `{{TITLE_MAX_CHARS}}` |
| ADV_LINE_FULL | Prima riga della descrizione nei video sponsorizzati per intero (`BRAND` viene sostituito col nome dello sponsor) | `ADV BRAND` | `{{ADV_LINE_FULL}}` |
| ADV_LINE_MENTION | Prima riga della descrizione nei video con un segmento sponsorizzato: deve far capire che è sponsorizzata solo una parte | `ADV BRAND: questo video contiene un segmento sponsorizzato` | `{{ADV_LINE_MENTION}}` |
| SPONSOR_LINE_FULL | Riga di disclosure in fondo alla descrizione, video sponsorizzati per intero | `Video sponsorizzato da BRAND` | `{{SPONSOR_LINE_FULL}}` |
| SPONSOR_LINE_MENTION | Riga di disclosure in fondo alla descrizione, video con un segmento sponsorizzato | `Questo video contiene un segmento sponsorizzato da BRAND` | `{{SPONSOR_LINE_MENTION}}` |

## Percorsi e convenzioni

- Cartella progetto: `{{PROJECTS_ROOT}}\<nome progetto Resolve>`. Se non esiste, chiedi.
- Export: `<progetto>\{{RENDER_SUBFOLDER}}\<nome timeline>.mp4`. Controlla nelle impostazioni del preset se crea già da solo la sottocartella: in quel caso come TargetDir passa la radice del progetto.
- SRT: accanto all'export, `<nome timeline>.srt` e `<nome timeline>.en.srt`.
- File di lavoro: `<progetto>\WhisperX\` (JSON di WhisperX, `correzioni.json`, `whisperx.log`, sottocartella `raw\` con la trascrizione non ancora allineata). Niente file sparsi nella radice del progetto.
- Script: `pubblicazione.py` in `{{MODULES_DIR}}`, da lanciare con il Python del venv (`{{WHISPERX_BIN_DIR}}\python`). Quando lo lanci da `subprocess` usa `PYTHONIOENCODING=utf-8` e decodifica a mano stdout e stderr. Modalità:
  - `testo <json>`: segmenti `[mm:ss.s] testo` più la durata. È l'unica lettura completa da portare in contesto.
  - `parole <json> <da_sec> <a_sec>`: parole con i tempi (`parola@sec`) in un intervallo. Serve per costruire le correzioni.
  - `srt <json> <correzioni.json> <out.srt>`: SRT finale. Stampa il numero di sottotitoli, `non_trovate` e `max_line`.
- Non leggere mai in contesto il JSON completo con i tempi per parola: è molto più pesante della modalità `testo`.

**Controllo moduli.** Se in `{{MODULES_DIR}}` mancano `pubblicazione.py` o `wx_align.py` (o `wx_align.py` non ha `VERSION == "1.1"`), copiali da `scripts/` di questa skill con `run_script_unsafe` (compressi zlib+base64) e verificali con `compile()`.

## All'avvio

Chiedi in un solo messaggio, saltando quello che l'utente ha già detto:
1. lo script del video (fonte: `{{SCRIPT_SOURCE}}`);
2. indicazioni particolari per i capitoli (titoli, punti di inizio, sezione sponsor);
3. se va rifatto il render o si parte da un export esistente;
4. se il video è sponsorizzato: brand, se è sponsorizzato per intero o contiene un segmento, i link dello sponsor (con eventuali codici sconto) e se c'è un brief o richieste particolari dello sponsor per titolo, descrizione o tag;
5. i link dei prodotti e servizi citati nel video, se lo script rimanda alla descrizione.

Verifica con `run_script` progetto e timeline correnti e dichiara su quale timeline lavori.

## 1. Render

Con `run_script`:
- `project.LoadRenderPreset("{{RENDER_PRESET}}")`;
- `SetRenderSettings({"SelectAllFrames": True, "TargetDir": <cartella>, "CustomName": <nome timeline>})`;
- `AddRenderJob()` e poi `StartRendering([job_id], False)`.

Prima di lanciare, se esiste già un file con lo stesso nome, chiedi se sovrascriverlo.

Fai il polling con `GetRenderJobStatus` dentro chiamate da meno di 60 s. A fine render:
- verifica che il file esista;
- togli il job dalla coda con `DeleteRenderJob`, così non si accumulano job.

## 2. Trascrizione

`{{WHISPERX_BIN_DIR}}\python {{MODULES_DIR}}\wx_align.py run <export> <progetto>\WhisperX\<nome timeline>.json --model large-v3 --language {{LANGUAGE}} --compute_type {{COMPUTE_TYPE}} --batch_size 16`

`wx_align.py` lancia WhisperX senza allineamento, scrive cifre e simboli in lettere solo per l'allineamento ("455€" → "quattrocentocinquantacinque euro", per ora solo con l'italiano), estende la fine di ogni segmento fino al successivo (max 5 s) e poi riporta i tempi sui token originali in cifre. Il modello di allineamento conosce solo lettere: senza questo passaggio le parole vicine a prezzi e numeri escono schiacciate e i sottotitoli in anticipo. Il JSON in uscita ha lo stesso formato di quello di WhisperX, quindi `pubblicazione.py` lo legge senza modifiche. "455€" diventa due token, "455" e "euro" (utile per `no_break`, es. "30 euro").

Aggiungi:
- `--hotwords` con i nomi di prodotti e brand presi dallo script;
- `--initial_prompt` con una frase di contesto sul video.

Lancia in background con `Popen` dall'MCP di Resolve (su Windows `creationflags=0x8|0x200`), con ffmpeg e `{{WHISPERX_BIN_DIR}}` nel PATH del processo, `PYTHONIOENCODING=utf-8` e il log in `WhisperX\whisperx.log`. Il JSON finale viene scritto solo a fine allineamento: aspetta che il processo sia terminato e che nel log ci sia `ALIGN_DONE` con `"cifre_ripristinate": true`. Se è false (conteggio parole diverso, caso raro) i tempi sono giusti ma i numeri compaiono in lettere: correggili con le fix.

## 3. Correzioni

Leggi la trascrizione con `testo` e confrontala con lo script. Ordine di priorità:
1. **Errori di trascrizione evidenti**: nomi di brand e prodotti, maiuscole, parole doppie, frasi spezzate con la maiuscola nel mezzo.
2. **Contesto tecnico**: le unità e i termini corretti per l'argomento (es. potenza di un UPS in VA, non W). Usa il buon senso dell'esperto, non solo l'audio.
3. **Lo script** come riferimento quando l'audio è ambiguo o WhisperX ha perso delle parole. Ma a volte si improvvisa: dove il parlato si discosta dallo script in modo sensato, vale il parlato.

L'obiettivo è un testo grammaticalmente pulito e fedele al parlato, nettamente migliore dei sottotitoli automatici di YouTube. Non serve la perfezione parola per parola.

`correzioni.json` (in `WhisperX\`):
```json
{"fixes": [{"at": 146.89, "old": ["backup","UPS","Pro","da","900W"], "new": ["Back-UPS","Pro","da","900VA"]}],
 "keep_case": ["Proxmox","TrueNAS"],
 "no_break": ["Black Friday","10 gigabit","30 euro"]}
```
- `at`: inizio della prima parola, preso da `parole`, con tolleranza di 0,05 s. `old` deve coincidere esattamente con i token, punteggiatura compresa.
- La punteggiatura si corregge con le fix (es. `"descrizione","e"` → `"descrizione.","E"`).
- `keep_case`: nomi propri che non devono diventare minuscoli quando un segmento continua la frase precedente.
- `no_break`: espressioni da non separare su righe o sottotitoli diversi (prodotti, prezzi, quantità con l'unità di misura).

Lancia `srt` e verifica che `non_trovate` sia vuoto e che `max_line` sia al massimo 42. Lo script tiene al massimo 2 righe da 42 caratteri per sottotitolo e 7 s di durata, divide per frasi e poi in blocchi bilanciati preferendo le virgole.

## 4. Capitoli (in chat)

Proponi i capitoli in un blocco di codice pronto da copiare, sui cambi di argomento reali:
- il primo a `00:00`, almeno 3 capitoli, ognuno di almeno 10 s (requisiti di YouTube);
- timestamp: il secondo intero subito prima di 1 s dalla prima parola del capitolo, così il capitolo non taglia l'inizio della frase;
- la sezione sponsorizzata parte dalla frase che la introduce e nel titolo va `(sponsor)`;
- titoli brevi, nel tono dell'utente.

Applica le indicazioni date all'avvio.

## 5. Inglese

Subito dopo l'SRT italiano. Traduci l'SRT già corretto, sottotitolo per sottotitolo:
- stessi numeri e stessi tempi;
- inglese naturale e colloquiale, nomi di brand invariati;
- massimo 2 righe da 42 caratteri.

Metodo:
1. **Lettura compatta.** Leggi l'SRT con una riga per sottotitolo, `numero|riga1 / riga2`, senza i timecode.
2. **Traduzione e scrittura.** Scrivi le traduzioni come lista in uno script `run_script_unsafe`. Lo script rilegge numeri e tempi dall'SRT originale, verifica che il numero di sottotitoli coincida, impagina ogni testo con `split_lines` importato da `pubblicazione.py` e restituisce le righe oltre i 42 caratteri.
3. **Correzione.** Riformula solo i sottotitoli segnalati.

Dove l'ordine delle parole in inglese non segue quello originale, ridistribuisci le parole tra sottotitoli vicini, restando nei loro tempi. Nomi di siti locali invariati, orari nel formato inglese (11:59 PM).

Glossario dell'utente (termini già decisi, da aggiornare quando l'utente corregge una traduzione):
- (vuoto)

## 6. Titoli, descrizione e tag (in chat)

Base: lo script, se c'è; altrimenti la trascrizione corretta (modalità `testo`). Ognuno in un blocco di codice pronto da copiare.

**Titoli.** Proponi 5 titoli:
- segui le linee guida sui titoli dell'utente, se le ha date nel progetto o nella conversazione;
- al massimo circa {{TITLE_MAX_CHARS}} caratteri, così si leggono interi nella home. Si supera solo con un motivo valido, per esempio il nome del prodotto in coda dopo ` | `: la parte prima del simbolo deve stare comunque nel limite e reggersi da sola;
- angoli diversi tra loro (risultato concreto, problema e soluzione, un numero, curiosità), senza promettere quello che il video non mantiene;
- accanto a ogni titolo il numero di caratteri e mezza riga sul perché; indica quello che preferisci.

**Descrizione.** Nell'ordine:
1. se il video è sponsorizzato, la prima riga è l'indicazione ADV, prima di qualsiasi altro testo: `{{ADV_LINE_FULL}}` per un video sponsorizzato per intero, `{{ADV_LINE_MENTION}}` per un segmento. Subito sotto i link dello sponsor, con la call to action e gli eventuali codici del brief;
2. la parte visibile prima di "mostra altro": 2-3 righe nello stile del video e dell'utente, con la query principale nella prima frase, scritte per chi cerca il problema più che per chi conosce già il canale;
3. i link dei prodotti e servizi a cui lo script o il parlato rimandano in descrizione. Usa solo link che l'utente ti ha dato; dove manca scrivi `[link]`, non inventarlo;
4. in fondo, se il video è sponsorizzato, anche la riga di disclosure su una riga sua (la ripetizione con la prima riga è voluta), separata da eventuali disclaimer sui link affiliati: `{{SPONSOR_LINE_FULL}}` per un video sponsorizzato per intero, `{{SPONSOR_LINE_MENTION}}` per un segmento, con il nome del brand al posto di `BRAND`, qui e nella prima riga.

I capitoli restano nel loro blocco: l'utente li incolla dove preferisce.

Applica il brief e le richieste dello sponsor, se ci sono. Se il video è sponsorizzato e all'avvio non hai saputo nulla del brief, chiedilo prima di scrivere la descrizione.

**Tag.** 10-15 tag separati da virgole in una sola riga, sotto i 500 caratteri totali (limite di YouTube Studio): brand e modelli citati, la query principale e le sue varianti, l'argomento generale.

## Resoconto finale

Poche righe:
- i file creati;
- i capitoli;
- le correzioni dubbie con il timecode: dove hai scelto lo script o il contesto invece dell'audio, e dove l'audio resta ambiguo.
