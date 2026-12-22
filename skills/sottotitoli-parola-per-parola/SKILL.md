---
name: sottotitoli-parola-per-parola
description: "Sottotitoli per reel e short in DaVinci Resolve a tempo con la voce (WhisperX, via MCP): frasi con parola corrente evidenziata in titoli Text+, oppure una parola alla volta; anche correzione di SRT esportati."
---

# Sottotitoli parola per parola per reel e short

L'utente monta reel e short in DaVinci Resolve. Il compito è avere in timeline sottotitoli senza errori di trascrizione e a tempo con la voce. Gli stili sono due:

- **Frasi con parola evidenziata** (predefinito): titoli Text+ di 1-2 righe su una traccia video. Le parole compaiono quando vengono dette; quella corrente è colorata e diventa bianca quando arriva la successiva. Il testo si corregge dall'Inspector della pagina Edit.
- **Parola per parola**: traccia sottotitoli con una parola per blocco. Solo se l'utente lo chiede ("una parola alla volta", "parola per parola", "SRT").

I modi di lavorare sono due:

- **Modalità automatica** (da preferire quando l'MCP di DaVinci Resolve è disponibile e l'utente dice qualcosa come "sottotitoli sulla timeline X"): trascrizione con WhisperX sul computer dell'utente, timing reale per parola, scrittura sulla timeline. Tutto via MCP. Vale per entrambi gli stili.
- **Modalità file**: l'utente allega uno o più .srt esportati da Resolve e tu restituisci gli .srt corretti, solo in stile parola per parola.

Non serve chiedere conferme: procedi e consegna. Se l'utente passa nel messaggio lo script del reel, usalo come riferimento per le correzioni.

## Configurazione (prima esecuzione)

Questa skill contiene dei segnaposto: nomi in maiuscolo tra doppie parentesi graffe, elencati nella colonna Valore della tabella qui sotto, che compaiono anche nei moduli `scripts/reel_subs.py` e `scripts/reel_titoli.py`. Se nella colonna Valore c'è ancora qualche segnaposto, **prima di fare qualsiasi altra cosa**:
1. chiedi all'utente tutti i valori mancanti in un solo messaggio, mostrando per ognuno la descrizione e l'esempio della tabella qui sotto;
2. usa i valori ricevuti per questa esecuzione;
3. aggiorna la skill sostituendo ogni segnaposto con il suo valore ovunque compaia (tabella compresa; un valore facoltativo lasciato vuoto diventa una stringa vuota) in questo file e nei moduli: se puoi scrivere nella cartella della skill fallo direttamente; altrimenti prepara la versione aggiornata della skill (una proposta di aggiornamento da salvare, oppure uno ZIP da reinstallare) e spiega all'utente in una riga come salvarla.

Non chiedere di nuovo valori già impostati.

| Chiave | Cosa è | Esempio | Valore |
|---|---|---|---|
| WHISPERX_BIN_DIR | Cartella che contiene l'eseguibile `whisperx` (nel venv) | `C:\Tools\whisperx\.venv\Scripts` | `{{WHISPERX_BIN_DIR}}` |
| MODULES_DIR | Cartella del computer dove tenere i moduli Python delle skill | `C:\Tools\whisperx` | `{{MODULES_DIR}}` |
| LANGUAGE | Lingua del parlato (codice WhisperX) | `it` | `{{LANGUAGE}}` |
| COMPUTE_TYPE | `float16` con GPU NVIDIA, `int8` se WhisperX gira su CPU | `float16` | `{{COMPUTE_TYPE}}` |
| AUDIO_RENDER_PRESET | Nome di un preset di render di Resolve che esporta solo l'audio (va creato una volta in Deliver) | `Audio Only` | `{{AUDIO_RENDER_PRESET}}` |
| VOICE_TRACK_KEYWORD | Parola contenuta nel nome delle tracce audio del parlato | `Voice` | `{{VOICE_TRACK_KEYWORD}}` |
| SUB_FONT | Font dei titoli, installato nel sistema | `Montserrat` | `{{SUB_FONT}}` |
| SUB_FONT_STYLE | Stile del font, scritto come in Resolve | `Bold` | `{{SUB_FONT_STYLE}}` |
| SUB_SIZE | Dimensione del Text+ (dipende dal font: controlla sul primo reel che 19-20 caratteri stiano in larghezza) | `0.15` | `{{SUB_SIZE}}` |
| SUB_Y | Altezza del bordo alto del testo: 0 = fondo del fotogramma, 1 = cima | `0.351` | `{{SUB_Y}}` |
| SUB_HIGHLIGHT_COLOR | Colore della parola corrente | `#FFC000` | `{{SUB_HIGHLIGHT_COLOR}}` |

## Suddivisione in frasi (stile predefinito)

- Ogni titolo ha 1 o 2 righe, in genere da 2 a 6 parole e massimo 19-20 caratteri per riga.
- Vai a capo e cambia titolo dove cade una pausa naturale del discorso. Non lasciare a fine titolo un articolo, una preposizione o una congiunzione staccati dalla parola che segue.
- La punteggiatura finale chiude il titolo: la frase nuova parte da un titolo nuovo.
- Nomi composti, espressioni fisse e numeri con la loro unità stanno sulla stessa riga ("Claude Code", "da 1 a 5 stop").
- Un titolo non dura più di 5 secondi.
- L'evidenziazione segue ogni singola parola, articoli compresi.

## Regole di suddivisione parola per parola

- In generale una parola per sottotitolo.
- Articoli, preposizioni semplici e articolate (al, ai, alla, dal, dai, dei, degli, nel, sui, sugli...), clitici e ausiliari brevi stanno nello stesso blocco della parola successiva: "le applicazioni", "di Adobe", "si chiama", "vi mostra", "l'analisi", "è sempre", "ha permesso", "ai vostri", "degli otto".
- Le congiunzioni (e, o, ma, che, se) hanno sempre un blocco da sole.
- "uno" usato come numerale non si attacca alla parola dopo ("uno" | "o" | "più").
- Dopo una parola con punteggiatura finale (. , ? !) non si attacca niente. Dopo . ? ! la parola successiva ha la maiuscola.
- Restano insieme i nomi propri composti e le espressioni fisse: nomi di persone, di prodotti ("Claude Code"), "open source", "in tempo reale", "fuori scala", "AI slop" e simili.
- Mantieni la formattazione `<b>...</b>`.

Le regole sono pensate per l'italiano: per altre lingue adatta l'elenco `ATTACH` nel modulo.

## Correzioni di trascrizione

Il tema del reel lo dà l'utente nel messaggio oppure si capisce dal testo. Usalo per correggere i nomi sbagliati e, in modalità automatica, passalo a WhisperX come `hotwords` (nomi di prodotti, brand, persone, sigle del reel).

Errori tipici:
- nomi di prodotti e brand ("Backblades" → "Backblaze", "Cloud Code" → "Claude Code", "QnApp" → "QNAP", "in Design" → "InDesign", "islop" → "AI slop"), maiuscole dei brand ("docker" → "Docker");
- sigle tecniche in maiuscolo (SMART, NAS, URL); per gli URL scrivi "dominio.com" + "/percorso" invece di "slash";
- apostrofi mancanti ("un app" → "un'app") e refusi ortografici;
- parole spezzate in due ("auto" + "costruiti", "salva" + "vita"): uniscile con `wordmerge` e NON svuotando un blocco, altrimenti si perde il timing;
- parole unite per sbaglio ("fuoriscala" → "fuori scala");
- **WhisperX tende a "sistemare" la grammatica del parlato**: aggiunge o cambia piccole parole che non sono state dette (es. "come ho io" quando l'audio dice "come io"). Le espressioni colloquiali dette davvero restano come sono: togli la parola aggiunta (`drop`).

Se una differenza dipende solo da cosa si sente nell'audio (es. "ai vostri" o "i vostri") e non è un errore evidente, lascia la versione di WhisperX e segnalala. Se per correggere devi aggiungere una parola che forse nell'audio non c'è, segnalalo. Se non sei sicuro della grafia ufficiale di un nome, scrivi [NOTA: Verificare grafia X].

## Modalità automatica (MCP DaVinci Resolve + WhisperX)

Ogni chiamata `run_script_unsafe` è un interprete nuovo e ha un timeout di 60 s: inizia sempre con
```python
import os
exec(open(os.path.join(r"{{MODULES_DIR}}", "reel_subs.py"), encoding="utf-8").read(), globals())
```

0. **Controllo moduli.** Verifica che in `{{MODULES_DIR}}` ci siano `reel_subs.py` con `VERSION == "1.5"`, `wx_align.py` con `VERSION == "1.1"` e `reel_titoli.py` con `VERSION_TITOLI == "1.0"`. Se un modulo manca o la versione è diversa: leggi il file corrispondente in `scripts/` di questa skill, sostituisci i segnaposto con i valori della configurazione (`wx_align.py` non ne ha), scrivilo sul computer in UTF-8 con `run_script_unsafe` (compresso zlib+base64) e verificalo con `compile()`.
1. **Timeline giusta.** Con `run_script` controlla progetto e timeline corrente ed elenca le timeline. Lavora solo su quella indicata dall'utente (nelle funzioni del modulo si passa sempre il nome, che viene verificato).
2. **Audio della voce:** `start_render(project, TL)` disattiva temporaneamente tutte le tracce audio tranne quelle con `{{VOICE_TRACK_KEYWORD}}` nel nome (oppure `keep_tracks=[...]`), renderizza il WAV con il preset `{{AUDIO_RENDER_PRESET}}` e salva lo stato delle tracce. Poi `render_status(project, TL)` (una chiamata per `run_script_unsafe`: attende già fino a 50 s, non metterla in un ciclo o si supera il timeout; ripeti la chiamata finché `done`): torna alla pagina Edit, **ripristina le tracce e lo verifica**. Se `tracce_ripristinate` non è True, riattivale tu con `SetTrackEnable` dalla pagina Edit e controlla con `GetIsTrackEnabled` prima di proseguire. `GetIsTrackEnabled` è affidabile solo sulla timeline corrente: su un'altra timeline restituisce False anche se le tracce sono attive, quindi prima fai `SetCurrentTimeline`. Il WAV viene cercato anche nelle sottocartelle, perché Resolve può renderizzare in una sottocartella se le impostazioni dell'ultimo export la prevedono.
3. **Trascrizione:** `start_whisperx(project, TL, hotwords=[...nomi del tema...])`, poi `whisperx_status(project, TL, wait=55)` finché `done` (un reel di 60 s richiede pochi secondi con una GPU). Passa da `wx_align.py`: trascrizione senza allineamento, cifre e simboli scritti in lettere solo per l'allineamento ("455€" → "quattrocentocinquantacinque euro", solo per l'italiano), fine di ogni segmento estesa fino al successivo (max 5 s), poi i tempi tornano sui token originali in cifre. Senza questo passaggio le parole vicine a prezzi e numeri escono schiacciate e in anticipo. `whisperx_status` restituisce `cifre_ripristinate`: se è False (conteggio parole diverso, caso raro) i tempi sono giusti ma i numeri compaiono in lettere e vanno corretti con `fix`. "455€" diventa due parole, "455" e "euro"; "50%" e "360°" restano un token.
   **Riparazione (wx_align 1.1).** Con segmenti lunghi senza pause (per esempio un cambio di microfono tra presa diretta e voice over) l'allineamento può perdersi: una parola si allunga per secondi e le successive finiscono schiacciate, con score sotto 0,15. Dopo l'allineamento, i tratti con almeno 3 parole di fila sotto 0,3 (più la parola allungata oltre 1,2 s, fino a 3 parole prima o dopo) vengono riallineati su una finestra stretta; i nuovi tempi restano solo se lo score medio sale di almeno 0,1. `whisperx_status` restituisce `riparazioni`: per ognuna `da`, `a`, `finestra`, `score_prima`, `score_dopo`, `applicato`.
   **Seconda passata.** Se una riparazione ha `applicato` falso, rilancia `start_whisperx(..., chunk_size=15)` e usa quel risultato, segnalando il tratto all'utente. Non abbassare `chunk_size` di default: in un test su un reel di 80 s (147 blocchi confrontati con i tempi corretti a mano) chunk 30 + riparazione ha dato errore medio 0,6 frame, massimo 4,6 e testo perfetto; chunk 15 tempi simili ma un errore di trascrizione e maiuscole spurie; chunk 10 ha perso una parola; chunk 6 ha peggiorato anche i tempi (fino a 64 frame).
4. **Revisione:** `words(project, TL)` restituisce le parole numerate "n:parola". Leggile con il tema (e l'eventuale script) in mente e prepara il config:
   - `fix`: {n: "testo corretto"}; un testo con uno spazio diventa due parole con timing diviso in proporzione
   - `drop`: [n] parole da togliere (es. parole aggiunte da WhisperX)
   - `wordmerge`: [[parola1, parola2, risultato]] per parole spezzate in due
   - `chunkmerge`: [[blocco1, blocco2]] per espressioni fisse e nomi composti, scritti esattamente come escono dalla suddivisione, punteggiatura compresa (es. ["open", "source,"], ["in tempo", "reale"])
5. **Frasi:** esegui `reel_titoli.py` subito dopo `reel_subs.py`, nello stesso script:
   ```python
   exec(open(os.path.join(r"{{MODULES_DIR}}", "reel_titoli.py"), encoding="utf-8").read(), globals())
   ```
   `W = parole_corrette(project, TL, cfg)` applica il config del passo 4 (`chunkmerge` qui non serve) e restituisce le parole con i tempi. Dividi il testo in frasi seguendo le regole di "Suddivisione in frasi" e chiama `prepara_frasi(project, TL, FRASI, W)`: una stringa per titolo, `|` per l'a capo, prefisso `"@0.585 "` per dare a quel titolo un'altezza diversa. Se una parola non combacia si ferma e dice quale. Se `righe_lunghe` o `piu_di_2_righe` non sono vuoti, dividi meglio e rilancia.
   Se in `W` una parola dura più di 1 s, WhisperX può aver saltato un inciso (è successo con "la versione precedente"): ritaglia quel tratto da `voce.wav` con ffmpeg, ritrascrivilo da solo con `wx_align.py` e sostituisci in `W` le parole di quel tratto, sommando ai tempi l'inizio del ritaglio.
6. **Titoli in timeline:** `inserisci_titoli(project, TL)`, da ripetere con `da=<prossimo>` finché `done` (circa 50 titoli stanno in una chiamata; passa `timeout=58`). Usa la traccia video "Sottotitoli"; se manca, la prima vuota sopra le altre o una nuova. Controlla che `titoli` coincida con `attesi` e che `fine_timeline_invariata` sia True. Se la traccia è già occupata si ferma senza toccare niente: i titoli presenti possono avere correzioni fatte a mano, quindi non cancellarli senza chiedere.
7. **Verifica.** Guarda la timeline con `get_thumbnails` (almeno una trentina di fotogrammi, più quelli con split screen, scritte o grafiche). Se un titolo copre una scritta o un elemento importante, spostalo in una zona libera con il prefisso `@altezza` e tienilo su una riga: l'altezza è il bordo alto del testo, 0 = fondo del fotogramma, 1 = cima, normale `{{SUB_Y}}`.
8. **Risposta.** In breve: traccia usata e numero di titoli, correzioni fatte, titoli spostati, punti da verificare ascoltando, eventuali [NOTA].

**Correzioni dopo.** L'utente corregge il testo da solo dalla pagina Edit: seleziona il titolo e cambia il campo Testo nell'Inspector, senza aprire Fusion. L'evidenziazione si ricalcola e i tempi restano; se cambia il numero di parole va aggiornato anche il campo "Tempi parole (frame)", che contiene un numero per parola: i frame dall'inizio del titolo. Se la correzione la chiede a te: `leggi_titoli(project, TL)` restituisce i titoli numerati con il testo attuale, `correggi_titoli(project, TL, {n: "nuovo testo"})` li cambia (`\n` per l'a capo). Rileggi sempre i titoli prima di modificarli, perché può averli già cambiati a mano.

**Perché i titoli.** Clip Fusion: per correggere una parola bisogna aprire Fusion. Effetto nativo Word Highlight sulla traccia sottotitoli: l'API non può applicarlo, divide la frase in parti uguali invece di seguire la voce e l'ombra non si regola. Non riproporli, a meno che non sia l'utente a chiederli.

### Stile parola per parola (solo se richiesto)

Fai i passi 1-4, poi:

5. **Blocchi e SRT:** `build_srt(project, TL, "<Tema>", cfg)` applica le regole di suddivisione sui timing reali di ogni parola (chiude i buchi sotto i 300 ms) e scrive `<Tema>_parola.srt` nella cartella del primo clip video della timeline. I file temporanei (WAV, trascrizione, backup dei sottotitoli) vanno nella sottocartella `_temp\<timeline>` della stessa cartella. Restituisce i blocchi separati da " | ": controllali e, se serve, correggi il config e rilancia.
6. **Sostituzione in timeline:** `replace_subtitles(project, TL, srt)` salva un backup dei sottotitoli presenti, importa l'SRT, toglie gli item della traccia sottotitoli 1 e accoda il nuovo clip. Verifica numero di item, primo attacco e fine timeline invariata (`ok`). Se `ok` è False, `restore_subtitles(project, TL)` rimette i sottotitoli di prima. Non creare tracce sottotitoli aggiuntive.
7. **Verifica.** Se `replace_subtitles` dà `ok` ma qualcosa nei primi/ultimi item non torna, ripristina subito con `restore_subtitles`.
8. **Risposta.** In breve: dove hai scritto l'SRT, correzioni fatte, punti da verificare ascoltando, eventuali [NOTA].

Lo stile della traccia sottotitoli (font, dimensione, posizione) non è accessibile dall'API di Resolve: la skill non lo imposta. Nello stile a frasi font, dimensione, altezza e colore si regolano invece dalla configurazione o dall'Inspector del singolo titolo.

**Fallback senza WhisperX** (se l'ambiente sul computer non è disponibile): `tl.CreateSubtitlesFromAudio(...)` con la lingua dell'utente e una riga corta, polling su `project.GetCreateSubtitlesFromAudioStatus()`, lettura degli item della traccia sottotitoli (`GetName()`, `GetStart()`, `GetEnd()`), conversione in SRT (ms = (frame - startFrame) * 1000 / fps) e poi la modalità file e i passi 6-8.

## Modalità file

1. Leggi ogni .srt allegato, scrivi un config JSON (`fix`: indice del cue originale 1-based → testo corretto; `wordmerge`; `chunkmerge` come sopra) ed esegui `scripts/srt_parola.py` con `python3 -I srt_parola.py input.srt output.srt config.json`. Stampa i blocchi separati da " | ": controllali e, se serve, aggiusta il config e rilancialo. In questa modalità il timing di ogni parola è stimato dividendo il cue in proporzione alla lunghezza delle parole.
2. Chiama i file in output `<Tema>_reel_parola_<nome originale>.srt` e consegnali all'utente.
3. Nella risposta elenca in breve le correzioni, divise per file se sono più di uno.

Se l'utente chiede come importarlo: File > Import > Subtitle carica l'SRT nel Media Pool. Da lì va trascinato in timeline a partire da inizio timeline (si crea da solo una traccia Subtitle).

Il modulo è stato scritto e provato su Windows; su macOS e Linux usa `whisperx` invece di `whisperx.exe` e cerca ffmpeg nel PATH. Se qualcosa non torna su un altro sistema, adatta il modulo e segnalalo.
