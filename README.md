# Claude + DaVinci Resolve: le mie 4 skill

Queste sono le quattro skill che uso ogni giorno con Claude e DaVinci Resolve, raccontate nel video [DaVinci Resolve + Claude: le 4 skill che uso ogni giorno (e ve le regalo!)](https://youtu.be/F31zxoJ_aik).

Nessuna di queste skill monta un video al posto vostro. Si occupano delle parti meccaniche del lavoro, prima e dopo il montaggio vero e proprio, e mi aiutano a spiegare meglio alcuni concetti con delle grafiche animate.

| Skill | Cosa fa |
|---|---|
| [`primo-taglio-aroll`](skills/primo-taglio-aroll) | A inizio progetto trascrive il parlato con WhisperX, lo confronta con lo script e crea in Resolve una timeline con il primo taglio: silenzi tolti, take incomplete scartate, take doppie segnate con marker, clip nel gruppo colore e audio normalizzato per YouTube. |
| [`sottotitoli-parola-per-parola`](skills/sottotitoli-parola-per-parola) | Per reel e short: trascrive solo la traccia della voce, corregge gli errori di trascrizione e mette in timeline i sottotitoli a tempo con il parlato. Due stili: frasi di 1-2 righe con la parola corrente evidenziata (titoli Text+ che si correggono dalla pagina Edit, è lo stile predefinito) oppure una parola alla volta. |
| [`pacchetto-pubblicazione`](skills/pacchetto-pubblicazione) | A fine progetto lancia l'export, trascrive il video finito e prepara due file di sottotitoli corretti, in italiano e in inglese. In chat propone capitoli, 5 titoli, la descrizione (con link e disclosure per i video sponsorizzati) e i tag da incollare in YouTube Studio. |
| [`grafici-animati-hyperframes`](skills/grafici-animati-hyperframes) | Crea grafiche animate con HyperFrames nel vostro stile (font, colori, spazio per il picture in picture), le sincronizza con la voce, le renderizza e le inserisce in timeline. |

## Prima di iniziare: leggete qui

- **Sono tarate sul mio flusso di lavoro.** Funzionano, ma vanno adattate al vostro: nomi dei preset, cartelle, lingua, stile. Alla prima esecuzione è Claude stesso a chiedervi i vostri valori (vedi [Il primo avvio](#il-primo-avvio)).
- **Le ho scritte e provate solo con Claude**, su Windows con una GPU NVIDIA. Le skill sono uno standard aperto e in teoria si possono usare anche con altri assistenti, ma io non uso altri chatbot e quindi non posso dirvi come installarle o farle funzionare su ChatGPT o simili.
- **Su macOS e Linux** i moduli Python dovrebbero funzionare con piccoli adattamenti, ma non li ho provati. Se qualcosa non va, chiedete a Claude di adattarli alla vostra macchina.
- **Numeri e prezzi nel parlato.** Il modello che dà a WhisperX il tempo di ogni parola conosce solo le lettere: una cifra come "455€" non ha un tempo suo e schiaccia le parole vicine. Le skill la scrivono in lettere ("quattrocentocinquantacinque euro") solo per calcolare i tempi, poi nei sottotitoli rimettono le cifre. Questa conversione per ora c'è solo per l'italiano: con altre lingue chiedete a Claude di aggiungerla nei moduli.
- **Serve DaVinci Resolve Studio**, la versione a pagamento: il server MCP che permette a Claude di controllare Resolve non è disponibile nella versione gratuita.

## Cosa vi serve

| Cosa | Per quali skill | Note |
|---|---|---|
| DaVinci Resolve Studio 21.1 o successivo | tutte | con l'assistente AI collegato a Claude (in Resolve: menu File > Imposta assistente AI) |
| App Claude per desktop | tutte | con l'esecuzione del codice e la creazione di file attive |
| [WhisperX](https://github.com/m-bain/whisperX) | tutte | trascrizione in locale con il tempo di ogni parola; meglio con una GPU NVIDIA |
| ffmpeg | tutte | estrazione dell'audio e controllo dei file |
| Node.js + [HyperFrames](https://github.com/heygen-com/hyperframes) | `grafici-animati-hyperframes` | HyperFrames si usa con `npx`, senza installazione globale |
| Skill ufficiali di HyperFrames (HeyGen) | `grafici-animati-hyperframes` | consigliate: insegnano a Claude a usare HyperFrames e danno accesso alla libreria di blocchi pronti |
| Un'app collegata per gli script (es. Notion) | `primo-taglio-aroll`, `pacchetto-pubblicazione` | facoltativa: in alternativa potete incollare lo script in chat |

### Come installare WhisperX, HyperFrames e le skill di HeyGen

Non vi do istruzioni passo passo, ed è una scelta precisa: l'installazione dipende dal vostro sistema operativo, dalla scheda video, dalle versioni di Python e di CUDA e da tanti altri dettagli. Una guida scritta qui oggi rischierebbe di essere sbagliata per la vostra macchina, o superata tra un mese.

Il mio consiglio è lo stesso che vi do nel video: **chiedete a Claude di farlo per voi**. È esattamente come ho installato io WhisperX. Qualche esempio di richiesta da cui partire:

> Voglio installare WhisperX sul mio computer per trascrivere i miei video in italiano, con il modello large-v3 e il modello di allineamento per l'italiano. Ho [Windows 11 / macOS / Linux] e una scheda video [modello]. Guidami passo passo, verifica che usi la GPU e alla fine dimmi il percorso della cartella che contiene l'eseguibile whisperx.

> Installa ffmpeg sul mio computer e verifica che funzioni da terminale.

> Voglio usare HyperFrames per creare grafiche animate per i miei video. Controlla se ho Node.js installato, aiutami a installarlo se manca, e installa anche le skill ufficiali di HyperFrames di HeyGen per Claude.

Se Claude non può eseguire comandi sul vostro computer, vi darà le istruzioni da seguire a mano, una alla volta.

## Installare le skill su Claude

### Nell'app Claude (web e desktop)

1. Scaricate gli ZIP delle skill dalla cartella [`dist`](dist) di questo repository (uno ZIP per skill). Se preferite crearli voi: comprimete la cartella della skill così com'è, per esempio `skills/primo-taglio-aroll` → `primo-taglio-aroll.zip`, con la cartella dentro lo ZIP. Il nome della cartella deve restare uguale al nome della skill.
2. Controllate che nelle impostazioni, alla voce Funzionalità (Capabilities), sia attiva la creazione e modifica di file con l'esecuzione del codice: le skill ne hanno bisogno.
3. Andate in **Personalizza > Skill** (Customize > Skills), cliccate **+**, poi **Crea skill** (Create skill) e infine **Carica una skill** (Upload a skill).
4. Caricate lo ZIP. Ripetete per ogni skill che volete usare.

Le skill che caricate restano private sul vostro account. Se le voci dei menu non corrispondono, fate riferimento alla [guida ufficiale di Claude sulle skill](https://support.claude.com/en/articles/12512180-using-skills-in-claude): l'interfaccia cambia spesso.

### In Claude Code

Le skill caricate sul vostro account Claude vengono sincronizzate anche in Claude Code, se accedete con lo stesso account. In alternativa potete copiare le cartelle delle skill in `~/.claude/skills/`.

## Il primo avvio

Dentro le skill ho tolto tutti i miei riferimenti personali (cartelle, nomi dei preset, font, colori) e li ho sostituiti con dei segnaposto come `{{WHISPERX_BIN_DIR}}` o `{{RENDER_PRESET}}`.

La prima volta che usate una skill, Claude trova i segnaposto ancora vuoti e vi chiede i vostri valori, tutti in un solo messaggio e con un esempio per ognuno. Poi aggiorna la skill con i vostri dati, così dalla volta successiva non ve li chiede più:
- in Claude Code e dove Claude può scrivere nella cartella della skill, li sostituisce direttamente;
- nell'app Claude, dove le skill caricate non si possono modificare al volo, vi propone la versione aggiornata da salvare, oppure vi prepara lo ZIP aggiornato da ricaricare.

Alcuni valori che vi verranno chiesti:

| Segnaposto | Esempio |
|---|---|
| Cartella con l'eseguibile di WhisperX | `C:\Tools\whisperx\.venv\Scripts` |
| Cartella dove tenere i moduli Python delle skill | `C:\Tools\whisperx` |
| Lingua del parlato | `it` |
| Cartella che contiene i progetti video | `D:\Progetti Video` |
| Nome del preset di export finale | `YouTube Export` |
| Nome del preset di render solo audio | `Audio Only` |
| Nome del preset Fairlight (facoltativo) | `Studio 2026` |
| Nome del gruppo colore per il parlato | `A-Roll` |
| Font, dimensione, altezza e colore evidenziato dei sottotitoli | `Montserrat`, `Bold`, `0.15`, `0.351`, `#FFC000` |
| Font e colori delle grafiche | `Bebas Neue`, `Montserrat`, `#1f6feb` |
| Indicazione in cima alla descrizione dei video sponsorizzati | `ADV BRAND` |
| Dicitura esplicita subito sotto, nei video sponsorizzati per intero | `Video sponsorizzato da BRAND` |

L'elenco completo, con la spiegazione di ogni valore, è nella sezione "Configurazione" di ogni `SKILL.md`.

I moduli Python (nelle cartelle `scripts/`) vengono copiati da Claude sul vostro computer la prima volta che servono, già con i vostri valori.

## Cosa preparare in Resolve

Alcune cose le dovete creare una volta voi in Resolve, perché le skill le richiamano per nome:
- **un preset di render per l'export finale** (pagina Deliver), per `pacchetto-pubblicazione`;
- **un preset di render solo audio** (per esempio WAV 48 kHz, solo audio), per `sottotitoli-parola-per-parola`;
- **un nome riconoscibile per le tracce audio del parlato**, per esempio "Voice", sempre per i sottotitoli;
- facoltativi: **un preset Fairlight** per la timeline e **un gruppo colore** con il vostro grade già pronto sul post clip, per `primo-taglio-aroll`. L'API di Resolve oggi non permette di applicare un powergrade a un gruppo, quindi il grade va preparato a mano una volta, per esempio nel template di progetto.

## Come le uso

Qualche esempio delle richieste che faccio io:

- **Primo taglio:** "Lancia il primo taglio sul progetto aperto in Resolve. Lo script è questo: [link o testo]."
- **Sottotitoli:** "Metti i sottotitoli sulla timeline Reel verticale. Il reel parla di [tema]; ecco lo script: [testo]." Per lo stile a una parola alla volta: "Sottotitoli parola per parola sulla timeline Reel verticale."
- **Pacchetto di pubblicazione:** "Chiudi il progetto: export, sottotitoli, capitoli, titoli, descrizione e tag. Lo script è questo: [link]."
- **Grafiche animate:** "Nella timeline aperta, da 6:44:09 a 6:54:16, vorrei un'animazione per illustrare questa frase: [testo]. Il contesto è [contesto]. Io sono in picture in picture in basso a destra. Prima di iniziare, se hai bisogno di qualcosa chiedi, e se hai una proposta diversa dalla mia dimmelo."

Per le grafiche animate più siete precisi, migliore è il risultato: descrivete gli elementi, come si devono muovere, i testi e lo stile. L'ultima frase dell'esempio è importante: senza, Claude parte dritto con le sue assunzioni invece di confrontarsi con voi.

## Struttura del repository

```
skills/
  primo-taglio-aroll/            SKILL.md + scripts/primo_taglio.py
  sottotitoli-parola-per-parola/ SKILL.md + scripts/reel_subs.py, scripts/reel_titoli.py, scripts/srt_parola.py, scripts/wx_align.py
  pacchetto-pubblicazione/       SKILL.md + scripts/pubblicazione.py, scripts/wx_align.py
  grafici-animati-hyperframes/   SKILL.md + scripts/gen_barre_esempio.py, scripts/gen_reel_caps.py
dist/                            uno ZIP per skill, pronto da caricare su Claude
```

## Licenza

[MIT](LICENSE): potete usarle, modificarle e condividerle liberamente, anche per lavoro.
