# AH Gesture Controller – Ausführliche Anleitung (Deutsch)

Steuert unter Debian 12 den Musiktitel über eine lokale Webcam: Eine linke
Pistolenhand nach rechts wechselt zum nächsten Titel, eine rechte Pistolenhand
nach links zum vorherigen. Das Metal-Horns-Zeichen (Zeigefinger und kleiner
Finger ausgestreckt) pausiert die Wiedergabe; dieselbe Geste setzt sie fort. Nach
jeder erfolgreichen Aktion erscheint eine GNOME-Desktop-Benachrichtigung.
Beide Daumen gleichzeitig nach oben schalten das Standardmikrofon und aktive
Aufnahme-Streams wie Discord stumm; die nächste gleiche Geste
aktiviert sie wieder. Die App unterstützt alle
MPRIS-fähigen Player, die von `playerctl` gesehen werden (unter anderem
Spotify, VLC und viele Browser).

## Installation

```bash
sudo apt update
sudo apt install python3-venv playerctl libnotify-bin xdotool

python3 -m venv .venv
. .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e .
gesture-controller --download-model
```

Unter Fish muss stattdessen das dafür erzeugte Fish-Skript geladen werden:

```fish
source .venv/bin/activate.fish
python -m pip install --upgrade pip
python -m pip install -e .
gesture-controller --download-model
```

Alternativ funktioniert die Installation unabhängig von der verwendeten Shell
auch ohne Aktivierung:

```bash
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install -e .
.venv/bin/gesture-controller --download-model
```

Der letzte Befehl lädt das offizielle MediaPipe-Hand-Landmarker-Modell nach
`models/hand_landmarker.task`.

## Lokaler Jarvis Voice-Agent

Der optionale Voice-Agent hört lokal auf das Wakeword Jarvis, transkribiert
anschließend einen deutschen Sprachbefehl und führt ihn aus. Die Erkennung
verlangt keinen festen Befehlssatz. Beispielsweise werden sowohl „mach lauter“
als auch „mach das Volumen höher“ verstanden.

Die Audio- und Sprachpakete werden in derselben virtuellen Umgebung
installiert:

```bash
sudo apt install libportaudio2
.venv/bin/python -m pip install -e '.[voice]'
.venv/bin/voice-agent --download-models
.venv/bin/voice-agent
```

Falls die Voice-Abhängigkeiten bereits mit NumPy 2 installiert wurden, muss
NumPy einmal auf die mit `tflite-runtime` kompatible 1.x-Version gesetzt werden:

```bash
.venv/bin/python -m pip install --upgrade 'numpy<2'
```

Unter Fish müssen die einfachen Anführungszeichen um `.[voice]` stehen bleiben,
damit die Shell die eckigen Klammern nicht als Wildcard interpretiert.
`--download-models` benötigt einmalig Internetzugriff. Danach laufen Wakeword,
Spracherkennung, Befehlszuordnung und Sprachausgabe lokal. Webfragen benötigen
weiterhin Internet: Jarvis ruft dafür Suchergebnisse ab, fasst die ersten
Treffer kurz zusammen und liest sie vor, ohne einen Browser-Tab zu öffnen.

Das mitgelieferte openWakeWord-Modell wurde für „Hey Jarvis“ trainiert. Ein
einzelnes „Jarvis“ kann ebenfalls anschlagen, **„Hey Jarvis“ ist aber deutlich
zuverlässiger**. Nach dem Signalton kann man zum Beispiel sagen:

- „Spiel das nächste Lied“ oder „Song weiter“
- „Geh einen Titel zurück“
- „Pausiere die Musik“ oder „Spiel die Musik weiter“
- „Mach lauter“, „Volumen höher“ oder „Musik leiser“
- „Suche nach Wetter morgen in Berlin“ oder „Google Linux PipeWire“
- „Wie ist das Wetter morgen?“ (öffnet automatisch die Google-Suche)

Nach jedem Befehl antwortet Jarvis lokal und auf Deutsch mit der
Piper-Stimme `de_DE-karlsson-low`. Sie spricht standardmäßig mit dem Faktor
1,18 etwas schneller. Mit `--tts-speed 1.0` gilt das Originaltempo, mit
`--tts-speed 1.3` spricht sie noch schneller. Mit `--no-tts` lässt sich die
Sprachausgabe abschalten. Ein eigenes Piper-Modell kann über
`--tts-model /pfad/stimme.onnx` verwendet werden.

Mikrofone und deren PortAudio-Indizes zeigt dieser Befehl:

```bash
.venv/bin/voice-agent --list-devices
.venv/bin/voice-agent --input-device 3
```

Standardmäßig wird das Whisper-Modell `small` auf der CPU verwendet. Für
schwächere Rechner startet `--whisper-model base` schneller und benötigt
weniger Speicher; `small` versteht deutsche Varianten meist besser. Mit
`Ctrl+C` wird der Voice-Agent beendet. Gesten- und Voice-Prozess können
parallel in zwei Terminals laufen.

Das Befehlsende wird nach 0,4 Sekunden Stille erkannt. Für noch schnellere
Reaktionen kann beispielsweise `--command-silence 0.3` verwendet werden; bei
natürlichen Sprechpausen ist der Standard stabiler.

## Start

Die Webcam muss unter `/dev/video0` verfügbar sein:

```bash
gesture-controller
```

Standardmäßig wird `/dev/video0` direkt über V4L2 mit einem kleinen Bildpuffer
und einer Selfie-ähnlich gespiegelten Vorschau verwendet. Ein anderes
Kameragerät, eine Netzwerkadresse sowie der Betrieb ohne Fenster sind möglich:

```bash
gesture-controller --stream-url /dev/video2
gesture-controller --stream-url http://<IP-des-Handys>:4747/video
gesture-controller --no-mirror
gesture-controller --headless
gesture-controller --player spotify
gesture-controller --preview-width 1600 --preview-height 900
```

Im Vorschaufenster beendet `Q` oder `Esc` die Anwendung. Im Headless-Modus
beendet `Ctrl+C` sie.

Die Titelgesten verwenden einen ausgestreckten Zeigefinger, abgespreizten
Daumen und drei eingeklappte Finger. **Linke Hand nach rechts** bedeutet
„nächster Titel“, **rechte Hand nach links** bedeutet „vorheriger Titel“. Die
Geste muss standardmäßig drei erkannte Frames lang stabil sein. Nach einer Aktion muss die Hand kurz
gelöst werden, damit nicht mehrfach weitergeschaltet wird.

Die Richtungsprüfung verwendet die körperliche Richtung der vor der Webcam
stehenden Person. Lokale `/dev/video*`-Kameras werden automatisch gespiegelt;
bei Video-URLs ist die Spiegelung standardmäßig aus. `--mirror` und
`--no-mirror` überschreiben diese Automatik. Die Beschriftung „links“ oder
„rechts“ bleibt dabei immer auf die körperliche Richtung bezogen und wird
nicht durch die Vorschau-Spiegelung vertauscht.

Für Pause/Wiedergabe können linke oder rechte Hand verwendet werden:
Zeigefinger und kleiner Finger sind ausgestreckt, Mittel- und Ringfinger sowie
der Daumen eingeklappt.

Für den Workspace-Wechsel die Handfläche ruhig halten: zunächst Zeige-, Mittel-,
Ring- und kleinen Finger gerade zeigen und diese dann ungefähr 90 Grad nach
innen beugen. Mit der rechten Hand geht es zum nächsten, mit der linken zum
vorherigen Workspace. Am ersten beziehungsweise letzten Workspace wird kein
weiterer Wechsel ausgeführt. Nach einem Wechsel gilt ein Cooldown von 0,9
Sekunden. Dafür wird `xdotool` verwendet.

Desktop-Benachrichtigungen werden mit normaler Priorität als sichtbares
GNOME-Banner gesendet und nach ungefähr 1,2 Sekunden aktiv geschlossen.

Wenn keine Hand sichtbar ist, sucht ein separater Detektor aktiv nach neu
erscheinenden Händen. Danach übernimmt automatisch der schnellere
Video-Tracker; bei einer sichtbaren Hand wird regelmäßig nach der zweiten
gesucht. Kurze Landmark-Aussetzer während der Fingerbewegung werden toleriert.

Weitere Einstellungen:

```text
--stability-frames N   Anzahl stabiler Frames (Standard: 5)
--cooldown SECONDS     Mindestabstand zwischen Aktionen (Standard: 1.5)
--preview-width N       Breite des Vorschaufensters (Standard: 1280)
--preview-height N      Höhe des Vorschaufensters (Standard: 720)
--inference-width N     MediaPipe-Analysebreite (Standard: 640)
--model PATH           Abweichender Pfad zum MediaPipe-Modell
--log-level LEVEL      DEBUG, INFO, WARNING oder ERROR
```

## Fehlerbehebung

- **Kamera nicht erreichbar:** Mit `ls -l /dev/video*` das Gerät prüfen und
  sicherstellen, dass der Benutzer Mitglied der Gruppe `video` ist. Die App
  versucht automatisch erneut, eine Verbindung aufzubauen.
- **No players found:** Einen MPRIS-fähigen Player starten und die Wiedergabe
  beginnen. Mit `playerctl -l` lassen sich erkannte Player anzeigen.
- **Mehrere Player:** Mit `--player NAME` gezielt einen Eintrag aus
  `playerctl -l` auswählen.
- **Keine GNOME-Benachrichtigung:** `libnotify-bin` installieren und prüfen,
  dass die App innerhalb der grafischen GNOME-Sitzung läuft.
- **Mikrofon reagiert nicht:** Die App verwendet bevorzugt `wpctl` und fällt
  auf `pactl` zurück. Zusätzlich werden aktive Aufnahme-Streams von
  Anwendungen wie Discord über PulseAudio/PipeWire stummgeschaltet. Unter
  Debian stellt `pipewire-bin` normalerweise `wpctl` bereit.
- **Workspace wechselt nicht:** `xdotool` installieren und sicherstellen, dass
  eine GNOME-X11-Sitzung läuft. Unter Wayland ist diese Methode nicht verfügbar.
- **Kein Vorschaufenster:** Prüfen, ob eine grafische Sitzung aktiv ist, oder
  `--headless` verwenden.

## Tests

Die Kernlogik benötigt für ihre Tests weder Kamera noch MediaPipe:

```bash
PYTHONPATH=src python -m unittest discover -v
```
