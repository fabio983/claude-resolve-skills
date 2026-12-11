---
name: primo-taglio-aroll
description: "Primo taglio automatico del parlato a inizio progetto DaVinci Resolve: trascrizione WhisperX, confronto con lo script, take doppie con marker, gruppo colore, normalizzazione audio per YouTube."
---

# Primo taglio A-Roll

Prima passata automatica sul parlato registrato (per esempio con il teleprompter), eseguita interamente tramite l'MCP di DaVinci Resolve (`run_script_unsafe`). Replica la classica prima passata di montaggio: tiene una sola lettura continua, toglie i silenzi oltre mezzo secondo, le take interrotte o tagliate e le chiacchiere fuori script.

Risultato in Resolve:
- nuova timeline "Primo taglio A-Roll", con il preset Fairlight dell'utente se configurato;
- clip di parlato tagliate su V1 / A1;
- quando due take della stessa frase sono entrambe complete, restano entrambe con marker gialli "Take A #n" / "Take B #n" per la scelta manuale;
- marker rossi "Da rivedere" su pause di oltre 10 s a ridosso del materiale tenuto che contengono voce non trascritta (almeno 1,5 s), o su trascrizione illeggibile;
- per reel e short: timeline verticale (es. 1080x1920) con riempimento a taglio dei lati;
- tutte le clip di parlato nel color group configurato;
- audio delle clip normalizzato con il preset "YouTube" di Resolve (guadagno relativo unico).

## Configurazione (prima esecuzione)

Questa skill contiene dei segnaposto: nomi in maiuscolo tra doppie parentesi graffe, elencati nella colonna Valore della tabella qui sotto, che compaiono anche nel modulo `scripts/primo_taglio.py`. Se nella colonna Valore c'è ancora qualche segnaposto, **prima di fare qualsiasi altra cosa**:
1. chiedi all'utente tutti i valori mancanti in un solo messaggio, mostrando per ognuno la descrizione e l'esempio della tabella qui sotto (se non sa un valore, aiutalo a trovarlo: per esempio cercando sul suo computer dove è installato WhisperX);
2. usa i valori ricevuti per questa esecuzione;
3. aggiorna la skill sostituendo ogni segnaposto con il suo valore ovunque compaia (tabella compresa; un valore facoltativo lasciato vuoto diventa una stringa vuota) in questo file e nel modulo: se puoi scrivere nella cartella della skill fallo direttamente; altrimenti prepara la versione aggiornata della skill (una proposta di aggiornamento da salvare, oppure uno ZIP da reinstallare) e spiega all'utente in una riga come salvarla.

Non chiedere di nuovo valori già impostati.

| Chiave | Cosa è | Esempio | Valore |
|---|---|---|---|
| WHISPERX_BIN_DIR | Cartella che contiene l'eseguibile `whisperx` (nel venv) | `C:\Tools\whisperx\.venv\Scripts` oppure `/Users/nome/whisperx/.venv/bin` | `{{WHISPERX_BIN_DIR}}` |
| MODULES_DIR | Cartella del computer dove tenere i moduli Python delle skill | `C:\Tools\whisperx` | `{{MODULES_DIR}}` |
| LANGUAGE | Lingua del parlato (codice WhisperX) | `it` | `{{LANGUAGE}}` |
| COMPUTE_TYPE | `float16` con GPU NVIDIA, `int8` se WhisperX gira su CPU | `float16` | `{{COMPUTE_TYPE}}` |
| FAIRLIGHT_PRESET | Nome del preset Fairlight da applicare alla timeline; vuoto se non ne usi uno | `Studio 2026` | `{{FAIRLIGHT_PRESET}}` |
| COLOR_GROUP | Nome del color group in cui mettere le clip di parlato | `A-Roll` | `{{COLOR_GROUP}}` |
| PROJECTS_ROOT | Cartella che contiene le cartelle dei progetti video. I file di lavoro vanno in `<progetto>\_temp\Primo taglio`; vuoto = cartella Documenti | `D:\Progetti Video` | `{{PROJECTS_ROOT}}` |
| SCRIPT_SOURCE | Dove tieni gli script dei video | `Notion (calendario editoriale)`, `Google Docs`, `incollato in chat` | `{{SCRIPT_SOURCE}}` |

## Prerequisiti
- DaVinci Resolve Studio 21.1 o successivo aperto con il progetto, con l'MCP di Resolve collegato al chatbot.
- WhisperX installato, con il modello `large-v3` e il modello di allineamento della lingua scelta.
- ffmpeg installato e raggiungibile (su Windows anche via winget, pacchetto Gyan.FFmpeg).

## Input
1. **Script del video** (fonte: `{{SCRIPT_SOURCE}}`). Se l'utente non lo dà, chiedilo; se la fonte è un'app collegata (per esempio Notion), cercalo lì partendo dal nome del progetto Resolve e, se non è univoco, chiedi il link. Serve il testo integrale in testo semplice: togli tag HTML e link markdown (tieni solo il testo). Nessun riassunto.
2. **Clip di parlato**: individuala con `candidates(project)` (clip Video+Audio ordinate per durata). Se la più lunga è chiaramente il parlato usala; se ce n'è più di una plausibile, chiedi quale.
3. **Registrazione spezzata** (la camera è stata fermata e fatta ripartire): se l'utente indica già più clip, usa quelle nell'ordine dato. Altrimenti chiama sempre `continuation(project, "<clip scelta>")`: ricostruisce la sequenza cercando clip nella stessa cartella, con stesso formato e codec, timecode che riparte entro 30 minuti o numerazione file consecutiva. Se `ordine` contiene più clip, fai una sola domanda di conferma con l'elenco e la pausa tra le clip (es. "Il parlato è C0012 + C0013, ripartito dopo 2 min: confermi?"), perché anche un b-roll girato subito dopo può risultare in sequenza.

## Procedura
Ogni chiamata `run_script_unsafe` è un interprete nuovo: inizia sempre con
```python
import os
exec(open(os.path.join(r"{{MODULES_DIR}}", "primo_taglio.py"), encoding="utf-8").read(), globals())
```
Le chiamate hanno un timeout massimo di 60 s: per questo WhisperX gira in background e si interroga con `whisperx_status`.

**0. Controllo modulo.** Verifica che `primo_taglio.py` esista in `{{MODULES_DIR}}` e che `VERSION == "1.4"`, e che esista l'eseguibile di WhisperX in `{{WHISPERX_BIN_DIR}}`. Se il modulo manca o la versione è diversa: leggi `scripts/primo_taglio.py` di questa skill, sostituisci i segnaposto con i valori della configurazione, scrivilo sul computer in UTF-8 con una `run_script_unsafe` (passalo compresso zlib+base64 per evitare problemi di escape) e verificalo con `compile()`.

**1. Candidati e preparazione** (una chiamata):
```python
cand = candidates(project)
seq = continuation(project, cand[0]["name"])      # o la clip indicata dall'utente
# dopo aver confermato la sequenza:
SCRIPT = r"""<testo integrale dello script>"""
prep = prepare(project, seq["ordine"], SCRIPT)    # lista ordinata, anche di una sola clip
wx = start_whisperx(project)
result = {"candidates": cand[:5], "prepare": prep, "whisperx": wx}
```
Se devi chiedere quale clip usare o confermare una sequenza di più clip, fai prima solo `candidates` e `continuation`, poi il resto. Nel testo dello script sostituisci eventuali `"""` e non lasciare un backslash finale. `prepare` estrae l'audio con ffmpeg (più clip vengono unite in un unico audio continuo) e calcola le soglie voce/silenzio relative al livello del parlato.

**2. Attesa WhisperX.** Ripeti finché `done` è vero (con una GPU recente, 30 minuti di parlato richiedono circa 1-2 minuti):
```python
s = whisperx_status(project, wait=55)
if s.get("done"):
    s["transcription"] = apply_transcription(project)
result = s
```
Se torna `error`, riporta il traceback all'utente e fermati. `apply_transcription` scrive la trascrizione WhisperX su ciascuna clip con `SetTranscription` (backup delle precedenti in `transcription_backup_<n>.json`).

**3. Taglio e timeline:**
```python
result = build_cut(project, traccia=False, res=None)   # nome predefinito "Primo taglio A-Roll", poi v2, v3...
```
Parametri:
- `traccia=True` quando l'utente dice di aver usato lo script solo come traccia, senza leggerlo parola per parola: le soglie di completezza si abbassano e le letture improvvisate complete restano come take alternative invece di essere scartate.
- `res=(1080, 1920)` per reel e short verticali (o qualsiasi risoluzione richiesta): la timeline viene creata con impostazioni personalizzate e riempimento a taglio. Senza `res` usa le impostazioni di progetto.
Se `CreateEmptyTimeline` fallisce, Resolve è occupato in un'altra analisi (es. trascrizione interna): aspetta e riprova.

**4. Color group e audio:**
```python
result = finish(project, "<nome timeline restituito da build_cut>")
```

**Color group e powergrade.** `finish` riusa il color group se esiste già nel progetto (con l'eventuale grade già sul post clip), altrimenti lo crea vuoto. L'API di Resolve non applica powergrade ai graph di gruppo (`ApplyGradeFromDRX` restituisce False), quindi su un gruppo nuovo il grade va applicato a mano, oppure il gruppo va preparato nel template di progetto.

## Report finale
Breve: nome timeline, durata, numero clip (e da quante clip sorgente), copertura dello script, numero di coppie di take doppie (marker gialli) e di marker rossi, esito del color group e della normalizzazione con il loudness integrato della clip campione prima/dopo. Ricorda in una riga che la normalizzazione è limitata dal true peak (guadagno unico relativo, niente compressione).

## Come decide (per spiegare i risultati)
- WhisperX gira in due fasi: trascrizione senza allineamento, poi (con l'italiano) cifre e simboli scritti in lettere ("455€" → "quattrocentocinquantacinque euro", "%" → "per cento", "°" → "gradi"), poi allineamento. Il modello di allineamento conosce solo lettere: senza conversione le parole dopo un numero vengono schiacciate e le frasi con prezzi e cifre tagliate a metà. La stessa conversione si applica allo script. Effetto collaterale: nella trascrizione scritta sulle clip i numeri compaiono in lettere. Per altre lingue la conversione non c'è: va aggiunta nel modulo (`_num_it`).
- Allinea ogni parola WhisperX allo script; le take sono separate da pause di almeno 10 frame o da una parola interrotta ("...").
- Quando il parlato riparte da un punto già letto, la lettura precedente viene tolta se è incompleta (non arriva a fine frase dello script, finisce con "...", è poco fluida). Se è completa resta come alternativa; con tre letture complete della stessa frase restano solo le ultime due.
- Le parole non riconosciute in coda a una frase della stessa take (improvvisazioni come "brevissimo sul canale") restano attaccate a quella frase. Le letture interrotte con "..." vengono tolte se la stessa parte di script viene riletta più avanti.
- La take B di una coppia è la prima lettura tenuta successiva che riparte dallo stesso punto dello script.
- I frammenti brevi senza corrispondenza vengono recuperati solo se riempiono il buco di script tra la parola tenuta prima e quella dopo.
- I tagli si posano sull'audio reale: pause interne tenute fino a 13 frame, 1 frame di testa e 2 di coda. La coda della clip prosegue anche oltre le pause brevi (fino a 13 frame) finché c'è voce. Sono valori di partenza in `CFG` del modulo: si possono adattare al proprio stile di montaggio. Soglie: voce = p75 del livello clip −13,2 dB, silenzio = p75 −15,2 dB.
- Registrazioni spezzate: le clip vengono trattate come un unico parlato continuo.
- Limiti: timecode non drop-frame; tutte le clip con lo stesso frame rate. Le scelte editoriali della seconda passata restano all'utente.
- Il modulo è stato scritto e provato su Windows; su macOS e Linux usa `whisperx` invece di `whisperx.exe` e cerca ffmpeg nel PATH. Se qualcosa non torna su un altro sistema, adatta il modulo e segnalalo.
