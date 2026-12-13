<div align="center">

![CodeWhisper Banner](assets/banner.png)

# 🎙️ CodeWhisper

### Sprachgesteuerter Entwicklungs-Assistent

Du sprichst — die KI antwortet per Stimme, in Echtzeit, mit zwei Denkrollen und einem stillen Kritiker im Hintergrund.

[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=flat-square&logo=python&logoColor=white)](https://www.python.org/)
[![Gemini Live API](https://img.shields.io/badge/Gemini-Live%20API-8E75FF?style=flat-square&logo=googlegemini&logoColor=white)](https://ai.google.dev/gemini-api/docs/live)
[![Flet](https://img.shields.io/badge/UI-Flet-0175C2?style=flat-square)](https://flet.dev/)
[![Status](https://img.shields.io/badge/Status-4%2F4%20Phasen%20fertig-2EA44F?style=flat-square)](#der-plan-in-4-phasen)
[![Tests](https://img.shields.io/badge/Tests-75%20passing-2EA44F?style=flat-square)](#tests-ausführen)
[![Sprache](https://img.shields.io/badge/Sprache-Deutsch-black?style=flat-square)](#)

</div>

---

## ✨ Was es kann

| | |
|---|---|
| 🗣️ **Live-Sprachgespräch** | Reden statt tippen — Gemini Live API antwortet per Stimme, fast ohne Wartezeit |
| 🎭 **Duo-Mode** | Eine KI, zwei Denkrollen: **Visionär** (Chancen, groß denken) ↔ **Pragmatiker** (Realismus, Kosten, Risiken) |
| 🕵️ **Closed-Loop-Kritiker** | Läuft still im Hintergrund mit, prüft gegen echten Code und offene Punkte aus der letzten Sitzung, und flüstert Logikfehler/Widersprüche der KI unauffällig zu |
| 📋 **Code-Kontext-Grounding** | Ein Klick schickt den Inhalt der Zwischenablage unsichtbar mit — die KI redet über echten Code statt nur über deine Beschreibung davon |
| 🧵 **Cross-Session-Gedächtnis** | Beim Verbinden wird die letzte Sitzung automatisch zusammengefasst und unsichtbar eingespeist — jedes Gespräch startet nicht mehr bei Null |
| 🔧 **Function-Calling** | Die KI kann Tests laufen lassen und Git-Status/Diff/Log ansehen (feste Allowlist) statt nur darüber zu reden — "sind die Tests grün?" wird eine echte Antwort |
| 💾 **Sitzungen** | Gesprächsverlauf speichern & wieder öffnen, als JSON unter `sessions/` |
| 🎨 **Frei einstellbar** | ~30 Gemini-Stimmen zur Auswahl, alles per Zahnrad-Symbol im Fenster |

---

## 🚀 Schnellstart

**1. Voraussetzungen**

- **Python 3.10+** — Windows: [python.org](https://www.python.org/), beim Installer **„Add python.exe to PATH"** anhaken · Linux: `sudo apt install python3 python3-venv portaudio19-dev`
- **Gemini-API-Key** — kostenlos auf [Google AI Studio](https://aistudio.google.com/apikey)

**2. Einrichten**

```bash
# Windows
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt

# Linux
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Dann `config.example.json` kopieren → `config.json`, deinen `api_key` eintragen.

**3. Starten**

```bash
python main.py
```

Fenster geht auf → Punkt wird grün („Verbunden") → einfach reden.

---

## 🧠 Wie es unter der Haube läuft

```mermaid
flowchart LR
    Mic["🎙️ Mikrofon"] --> Q1["mic_to_gemini\n(Queue)"]
    Q1 --> Live[("Gemini Live API")]
    Live --> Q2["gemini_to_speaker\n(Queue)"]
    Q2 --> Speaker["🔊 Lautsprecher"]
    Live -. Transkript .-> UI["🪟 Flet-Fenster"]

    Log[("transcript_log")]
    UI -. schreibt .-> Log
    Critic["🕵️ background_critic.py"] -. liest .-> Log
    Critic -- "send_text()" --> Live

    Clip["📋 Zwischenablage"] --> Ctx["code_context.py"]
    Ctx -- "send_text()" --> Live

    Sessions[("sessions/*.json")] --> Mem["session_memory.py"]
    Mem -- "send_text() (einmalig)" --> Live

    Live -- "tool_call" --> Tools["dev_tools.py\n(Allowlist)"]
    Tools -- "send_tool_response()" --> Live

    style Live fill:#8E75FF,color:#fff
    style Critic fill:#2EA44F,color:#fff
    style Ctx fill:#0175C2,color:#fff
    style Mem fill:#D97706,color:#fff
    style Tools fill:#DC2626,color:#fff
```

Mic-Thread und Speaker-Thread laufen unabhängig vom Event-Loop (echte Audio-Threads, per `asyncio.Queue`/Lock angebunden). Der Hintergrund-Kritiker und das Code-Kontext-Grounding sind reine Seitenkanäle: Beide reden nur über `GeminiLiveSession.send_text()` unsichtbar in die laufende Sitzung hinein — sie fassen den Audio-Pfad nie direkt an.

---

## 📁 Die Dateien im Überblick

| Datei | Zweck |
|---|---|
| `main.py` | Startpunkt: Fenster (Flet) + verbindet alles |
| `audio_engine.py` | Mikro rein, Lautsprecher raus |
| `gemini_session.py` | Verbindung zur KI, sendet Hördaten, empfängt Antworten |
| `config.py` | Liest/schreibt `config.json` |
| `config.json` | Deine Einstellungen (API-Key, Stimme, Modell, Duo-Mode, Hintergrund-Prüfer) — **nicht** im Repo, siehe `config.example.json` |
| `sessions.py` | Gesprächsverlauf speichern/laden (Ordner `sessions/`) |
| `duo_mode.py` | Phase 3: Regeln für die zwei Denkrollen |
| `background_critic.py` | Phase 4: der stille Kritiker (Closed-Loop) |
| `code_context.py` | Code-Kontext-Grounding: Zwischenablage → unsichtbare Kontext-Nachricht |
| `session_memory.py` | Cross-Session-Gedächtnis: letzte Sitzung zusammenfassen → beim Connect einmalig einspeisen |
| `dev_tools.py` | Function-Calling: feste Kommando-Allowlist (`pytest`, `git status/diff/log`) ausführen |
| `reconnect.py` | Wiederverbindungs-Regeln: Backoff mit Jitter, welche Fehler sinnlos zu wiederholen sind |
| `discord_audio.py` | Discord-Bridge: Resampling 48k↔16k/24k, 20-ms-Ringpuffer, Sprecher-Gate, Barge-In (reine Logik) |
| `discord_bridge.py` | Discord-Bridge: Startpunkt (`python discord_bridge.py`), verdrahtet Discord mit `GeminiLiveSession` |
| `tests/` | 116 Pytest-Tests für die Logik-Module und den Verbindungs-Lebenszyklus (gegen einen gefälschten Live-Client) |

---

## ⚙️ Einstellungen in `config.json`

| Feld | Bedeutung |
|---|---|
| `api_key` | dein Gemini-Key (Pflicht) |
| `voice` | Stimme der KI (z. B. `Aoede`, `Charon`, `Kore`, `Puck`, `Fenrir`) — auch über das Zahnrad-Symbol änderbar |
| `model` | welches Gemini-Live-Modell (voreingestellt: `gemini-3.8-live`; `send_text()` und das asynchrone Function-Calling sind auf dessen Verhalten abgestimmt) |
| `system_instruction` | die „Persönlichkeit" der KI |
| `duo_mode` | `"off"` \| `"auto"` (Rollenwechsel nach jeder Antwort) \| `"manual"` (per Knopf im Fenster) |
| `critic_enabled` | `true`/`false` — schaltet den Hintergrund-Prüfer an/aus, auch über den Schalter im Zahnrad-Dialog |
| `critic_model` | welches (nicht-live) Gemini-Textmodell der Prüfer benutzt |
| `critic_check_every` | nach wie vielen eigenen Gesprächsbeiträgen der Prüfer nachschaut |
| `session_resumption` | `true`/`false` — Gesprächskontext über Verbindungsabbrüche retten (Session-Resumption + Kontext-Kompression); nur abschalten, falls ein Modell das nicht unterstützt |
| `discord_token` | nur für `discord_bridge.py`: Bot-Token (oder Umgebungsvariable `DISCORD_TOKEN`) |
| `discord_voice_channel_id` | nur für `discord_bridge.py`: ID des Sprachkanals, dem der Bot beitritt |

---

## 🛡️ Robustheit

- **Automatischer Neuaufbau:** Bricht die Live-Verbindung ab (Netzwerk, Server kündigt per GoAway das Ende an, Sitzungsdauer erreicht), verbindet sich `GeminiLiveSession` selbst neu — mit wachsender Wartezeit (1 s, 2 s, 4 s … max. 30 s, mit Zufallsanteil), bis zu 8 Fehlversuche in Folge. Eine Verbindung, die eine Minute gehalten hat, setzt den Zähler zurück.
- **Kontext bleibt erhalten:** Der Server schickt laufend einen Resumption-Handle; damit übernimmt die neue Verbindung das bisherige Gespräch. Ist der Handle abgelaufen, wird frisch (ohne Kontext) verbunden statt aufgegeben. GoAway wird nicht mitten in eine Antwort hinein umgesetzt, sondern sobald die KI fertig gesprochen hat (spätestens kurz vor Fristende).
- **Sofortige klare Fehler** statt Endlosschleife bei Dingen, die Wiederholen nicht repariert: ungültiger API-Key, unbekanntes Modell, kaputte Konfiguration.
- **Kein Absturz durch Nebenkanäle:** `send_text()` wirft nie (gibt `False` zurück), Tool-Aufrufe und deren Antworten sind einzeln abgesichert und können vom Server abgebrochen werden.
- **Discord:** Ein Wächter prüft alle 5 s, ob der Bot noch im Kanal ist, noch zuhört und noch abspielt, und repariert das Fehlende (Kick, Netzwerk-Abbruch, abgestürzter Empfangs-/Abspiel-Thread). Fehler im Audio-Pfad werden in den Discord-Threads abgefangen, statt sie zu beenden. Jede Minute eine Statistik-Zeile im Log („wie viele Frames kommen an?") — hilft z. B. bei Verschlüsselungs-Problemen.

---

## 🎧 Discord-Voice-Bridge (experimentell)

`python discord_bridge.py` lässt die KI einem Discord-Sprachkanal beitreten. Wiederverwendet `GeminiLiveSession` 1:1 — statt Mikro/Lautsprecher bekommt sie einen `DiscordAudioAdapter` mit derselben Schnittstelle.

```
Discord-Nutzer ─► voice_recv (Jitter-Puffer, Opus-Dekodierung) ─► Sprecher-Gate ─► 48k Stereo → 16k Mono ─► Gemini
Discord-Player ◄─ Ringpuffer (Discord zieht alle 20 ms 3840 Bytes) ◄─ 24k Mono → 48k Stereo ◄───────────────┘
```

- **Takt:** Kein eigener Timer — Discords Player-Thread *zieht* alle 20 ms genau einen Frame (960 Samples × 2 Kanäle × 2 Bytes = **3840 Bytes**). Leerer Puffer → Stille-Frame. Dadurch keine Takt-Drift.
- **Mehrere Sprecher:** Wer zuerst redet, behält das Wort, bis er 0,6 s still ist; andere werden solange verworfen. Bei einem Wechsel geht vorher `[Sprecherwechsel: Name]` per `send_realtime_input(text=…)` an Gemini — bewusst *nicht* `send_client_content`, das würde den laufenden Turn beenden.
- **Barge-In:** Gemini erkennt Unterbrechungen selbst (Server-VAD → `interrupted`). Zusätzlich leert die Bridge lokal sofort den Puffer, wenn jemand laut genug dazwischenredet, und verwirft bis zu 1 s lang weitere KI-Audio-Stücke (oder bis Gemini `interrupted` bestätigt).
- **Function-Calling ist hier aus** — sonst könnte jede Person im Kanal `pytest`/`git` auf deinem Rechner auslösen.
- **Verschlüsselung (DAVE):** Discord erzwingt seit März 2026 Ende-zu-Ende-Verschlüsselung in allen normalen Sprachkanälen (Stage-Kanäle ausgenommen). Das Original-Paket `discord-ext-voice-recv` kann empfangene Pakete dann nicht entschlüsseln — deshalb nutzt `requirements.txt` den Fork von zacker150, auf einen festen Commit gepinnt (bringt einen passenden discord.py-Fork und `davey` mit). Der DAVE-Status steht jede Minute in der Statistik-Zeile im Log.
- **Nicht gegen echtes Discord getestet.** Nur die Logik in `discord_audio.py` hat Tests; die Bridge importiert sauber gegen den Fork, mehr nicht.

---

## 🧪 Tests ausführen

```bash
pytest
```

Testet die Logik-Module (`config.py`, `sessions.py`, `duo_mode.py`, `background_critic.py`, `code_context.py`, `session_memory.py`, `dev_tools.py`, `discord_audio.py`) ohne echtes Mikro/Lautsprecher/API — Gemini-Aufrufe werden durch Fakes ersetzt, die Zwischenablage und Subprozess-Ausführung durch injizierbare Funktionen. `main.py` und `gemini_session.py` (Flet-Oberfläche + echte Audio-/Gemini-/Tool-Calling-Verdrahtung) haben keine automatisierten Tests — per Hand prüfen (`python main.py` starten und ausprobieren). **Function-Calling insbesondere ist noch nicht gegen eine echte Verbindung getestet** — die `tools=`/`FunctionResponse`-Formen wurden nur gegen das installierte SDK auf korrekte Konstruktion geprüft, nie ein echter Roundtrip.

---

## 🩹 Troubleshooting

| Symptom | Ursache |
|---|---|
| „Kein API-Key gefunden" | `config.json` fehlt oder Key nicht eingetragen |
| Fehler beim Start unter Linux wegen Audio | `sudo apt install portaudio19-dev` nachinstallieren |
| Kein Ton / kein Mikro | Standard-Audiogerät in Windows/Linux prüfen — das Programm nimmt jeweils das Standardgerät |
| Fenster bleibt leer / Fehler „403" | meist ungültiger oder abgelaufener API-Key |

---

## 🎯 Das Projekt in einem Satz

Eine App, mit der du per Sprache mit einer KI über deine Geschäftsideen oder deinen Code sprichst — sie antwortet sofort per Stimme, spielt dabei zwei Denkrollen, kennt bei Bedarf den echten Code aus deiner Zwischenablage, und meldet sich von selbst, wenn sie einen Fehler in deiner Logik findet.

---

## 🏛️ Die 4 Grundsatzentscheidungen

1. **Duo-Mode:** Eine KI, die beide Rollen selbst wechselt, statt zwei getrennter Persönlichkeiten hin- und herzuschalten. Grund: `system_instruction` legt die Persönlichkeit beim Verbindungsaufbau fest und lässt sich nicht live neu setzen — eine Instruktion zum Selbst-Wechsel bringt das gleiche Ergebnis ohne Pause/Reconnect.
2. **Stimmen:** Eine der ~30 fertigen Gemini-Stimmen statt einer maßgeschneiderten Stimme — Custom-Voice-Synthese würde spürbar Verzögerung ins Gespräch bringen.
3. **Closed-Loop (Hintergrund-Kritik):** Das stärkste Stück am Konzept, kommt aber erst in Phase 4, weil es auf allem anderen aufbaut.
4. **Audio zuerst:** Der schwierigste Teil beim Testen, kein Konzeptfehler — deshalb als Erstes gebaut, damit die meiste Zeit dafür bleibt.

---

## 🗺️ Der Plan in 4 Phasen

<details>
<summary><b>Phase 1 — Sprechen (das Fundament)</b> ✅ umgesetzt</summary>
<br>

- Du sprichst ins Mikrofon, die KI antwortet per Stimme, fast ohne Wartezeit.
- Ein einfaches Fenster mit einem einzigen Knopf: Stumm an/aus.
- **Fertig, wenn:** 10 Minuten am Stück sprechen, ohne dass Ton abbricht oder die App abstürzt.

</details>

<details>
<summary><b>Phase 2 — Komfort</b> ✅ umgesetzt</summary>
<br>

- Textfenster daneben: schriftlich mitlesen, was die KI sagt.
- Sitzungen speichern und wieder öffnen (Knöpfe unten im Fenster; Dateien liegen als JSON in `sessions/`).
- Einstellung für gewählte Stimme (Zahnrad-Symbol oben rechts; wirkt nach Neustart der App).
- **Sprechtempo entfällt:** Die Gemini-Live-API bietet keinen Parameter dafür (nur Stimmen-Auswahl + Sprache) — ein Nachbau per Audio-Resampling würde die Stimme verzerren (Pitch-Shift). Bewusst gestrichen statt notdürftig nachgebaut.

</details>

<details>
<summary><b>Phase 3 — Die zwei Denkrollen</b> ✅ umgesetzt</summary>
<br>

- Eine Anweisung an die KI (`duo_mode.py`): Sie antwortet abwechselnd als **Visionär** (denkt groß, sieht Chancen) und als **Pragmatiker** (prüft auf Realismus, Geld, Aufwand).
- Einstellbar, wie oft gewechselt wird — `"auto"` (nach jeder Antwort, selbstständig) oder `"manual"` (nur per „Rolle wechseln"-Knopf, über eine unsichtbare Textnachricht via `send_text()`).
- Kein Verbindungswechsel nötig (siehe Entscheidung 1) — beide Modi laufen über eine einzige, angereicherte `system_instruction`.

</details>

<details>
<summary><b>Phase 4 — Der stille Kritiker (Closed-Loop)</b> ✅ umgesetzt</summary>
<br>

- Ein zweiter, unsichtbarer Prozess (`background_critic.py`) liest in Abständen (`critic_check_every`) den Verlauf mit — über einen separaten, nicht-live Text-Aufruf, nicht über die Sprachverbindung.
- Prüft bei jedem Check zusätzlich die aktuelle Zwischenablage mit — erkennt so auch Widersprüche zwischen Gesagtem und echtem Code (z.B. "das ist jetzt gefixt", aber der Code zeigt weiter den Bug).
- Findet er einen Fehler oder Widerspruch, flüstert er der KI unauffällig etwas ins Ohr (`send_text()`) — sie bringt es natürlich ins Gespräch ein.
- Nutzer merkt nichts davon, außer dass die KI plötzlich klügere Einwände macht.
- Aus mit `critic_enabled: false` (Standard) — schaltbar in `config.json`.

</details>

<details>
<summary><b>Bonus — Code-Kontext-Grounding</b> ✅ umgesetzt</summary>
<br>

- Größter identifizierter Hebel für „mehr Wert": bis hierhin kannte die KI nur, was laut gesagt wurde — nie echten Code.
- Ein Knopf im Fenster („Code-Kontext senden") liest die Zwischenablage (`code_context.py`) und schickt sie als unsichtbare Kontext-Nachricht in die laufende Sitzung.
- Lange Ausschnitte werden gekürzt (`max_chars`, Standard 4000 Zeichen), leere/fehlerhafte Zwischenablage wird sauber abgefangen — bricht die Sprach-Sitzung nie.
- Git-Diff-Variante bewusst nicht gebaut: dieses Repo selbst hatte zum Zeitpunkt der Entscheidung kein `.git` — kein ungetesteter Pfad für einen Fall, der nicht vorlag.

</details>

<details>
<summary><b>Bonus — Cross-Session-Gedächtnis</b> ✅ umgesetzt</summary>
<br>

- Bis hierhin fing jedes Gespräch bei Null an — `load_session()` (Phase 2) war reine Anzeige, floss nie zurück in eine neue Live-Sitzung.
- Beim Verbinden (`main.py`, exakt einmal pro `session.run()`, per `resume_sent`-Flag) wird die zuletzt gespeicherte Sitzung geladen, über einen separaten Text-Aufruf (`session_memory.summarize_session()`, gleicher Aufbau wie der Hintergrund-Prüfer) in 1-2 Sätzen zusammengefasst und unsichtbar per `send_text()` eingespeist.
- Kostet einen zusätzlichen API-Call pro Verbindungsaufbau, nicht pro Gesprächsbeitrag — bewusst am günstigsten Punkt im Ablauf platziert.
- Kein `sessions/`-Ordner vorhanden oder leere Zusammenfassung → sauberer No-Op, bricht den Verbindungsaufbau nie.
- Ergänzt um **Auto-Save bei Disconnect**: Fenster schließen speichert die Sitzung jetzt automatisch (`shutdown()`), falls noch nicht manuell gespeichert — sonst hätte Cross-Session-Gedächtnis oft gar nichts zum Zusammenfassen.
- Ergänzt um **sichtbare Injektionen**: beide unsichtbaren `send_text()`-Aufrufe (Kritiker-Hinweis, Sitzungs-Zusammenfassung) hinterlassen jetzt eine kleine, graue Hinweiszeile im Transkript-Fenster — rein lokal, nicht Teil der KI-Konversation, aber sichtbarer Beweis, dass die Hintergrund-Features wirklich laufen.
- Ergänzt um **Kritiker-Gedächtnis über Sitzungen**: Kritiker-Hinweise landen jetzt mit `who: "Kritiker"` direkt im `transcript_log` und damit automatisch in der gespeicherten Sitzung. `background_critic.extract_last_hint()` findet beim nächsten Connect den letzten offenen Punkt, `send_resume_context()` reicht ihn als `prior_hint` an jeden weiteren Critic-Check dieser Sitzung weiter — der Kritiker prüft dann, ob das, was er letztes Mal bemängelt hat, inzwischen behoben wurde.

</details>

<details>
<summary><b>Bonus — Function-Calling (feste Kommando-Allowlist)</b> ✅ umgesetzt</summary>
<br>

- Bis hierhin konnte die KI über Code *reden* (Code-Kontext-Grounding, Kritiker) — aber nichts *tun*. Jetzt kann sie tatsächlich `pytest` laufen lassen oder `git status`/`git diff`/`git log` ansehen und die echte Ausgabe zurückbekommen.
- **Sicherheit durch Konstruktion**: Das Modell wählt nur einen Namen aus einer festen Liste (`dev_tools.ALLOWED`) über ein Enum in der Function-Declaration — es übergibt nie eigene Argumente oder freien Text. Der tatsächliche Befehl (`argv`) kommt ausschließlich aus dem Code, nie vom Modell. Keine Schreib- oder Löschoperationen in der Allowlist.
- Läuft über `asyncio.create_subprocess_exec` (nicht `subprocess.run`), damit ein hängender Prozess (z.B. ein Endlos-Test) die Sprach-Sitzung nicht blockiert — ein Timeout killt ihn stattdessen, statt ihn im Hintergrund weiterlaufen zu lassen.
- Ein Exit-Code ≠ 0 (fehlgeschlagene Tests) ist eine valide, sprechbare Antwort, kein stiller Fehler — anders als beim Kritiker/Code-Kontext wird hier NICHT `None` zurückgegeben.
- Sichtbar im Transkript: jeder ausgeführte Befehl hinterlässt eine `🔧`-Hinweiszeile mit Kommando + Ergebnis-Vorschau.
- ⚠️ **Ehrlicher Stand**: `dev_tools.py`s Logik ist per TDD getestet (11 Tests, Fake-Runner statt echter Subprozesse). Die Verdrahtung in `gemini_session.py` (`tools=`, `message.tool_call`, `send_tool_response()`) wurde gegen das installierte SDK auf korrekte Konstruktion geprüft, aber **noch nie gegen eine echte Live-Verbindung getestet** — vor Verlass darauf manuell mit `python main.py` verifizieren.

</details>

---

## 🙅 Was wir bewusst weglassen

- Eigene künstliche Stimmen (zu langsam)
- Wechsel zwischen zwei getrennten KI-Persönlichkeiten (technisch nicht sauber möglich)
- Alles, was nicht dem Kern dient: keine Anmeldung, keine Cloud, kein Design-Feinschliff


## Harness Bridge voice adapter (opt-in)

The local app can list approved projects, submit read-only OpenCode reviews and retrieve
their status. The Bridge owns the queue and persists task IDs. No apply/change tools
are exposed; Discord has no tools. The adapter requires a Bridge version supporting
both `request_id` and explicit `model` in its MCP schema, otherwise submission is refused.

Set `bridge_enabled: true`, `bridge_command` to an argument array containing the absolute
console Python path, the absolute path of the approved Bridge `scripts/bridge.py`, and
`mcp`, and `bridge_projects` to exact approved project names. These are local settings,
not model-controlled inputs. Defaults are disabled/empty. The adapter pins
`opencode/deepseek-v4.1-flash-free`; if unavailable it must not select a different model.
Gemini Live itself may incur charges under your existing account.

Each new review requires an explicit local confirmation dialog showing the exact
project, objective and new task ID. Repeated wording is not a retry key. Without
confirmation (including timeout, dismissal, or Discord), no job is submitted.

Before dispatch, an approved request receipt is saved in
`sessions/bridge-receipts/<task_id>.json` and the task ID is shown locally.
Use the task ID to retrieve status or request `bridge_retry_review`, which
requires confirmation and resends only the exact saved request with the same ID.
A cancelled Live tool call or lost connection is not a cancellation of an accepted
durable job: check its saved ID; use the Bridge control center to explicitly cancel
the job. No automatic replay. A queued status is not a completed review.

The MCP transport and SDK tool wiring have offline tests. A real spoken Gemini Live
roundtrip still requires explicit live acceptance.
