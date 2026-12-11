---
name: material-check
description: Bewertet ein Arbeitsblatt, eine Stationskarte oder ein anderes Unterrichtsmaterial (.tex oder .pdf) nach den 17 am Material prüfbaren Qualitätskriterien aus der Studie von Garay Abad und Hattie (2025), gewichtet nach der Wichtigkeit, die Lehrkräfte den Kriterien geben. Liefert Punktzahl je Faktor, Belege und die größten Verbesserungshebel, dazu Formprüfungen (schwarzweiß, keine Lösung auf dem Blatt, echte Umlaute, keine Emojis). Laden bei "Material bewerten", "AB bewerten", "wie gut ist das Blatt", "Material-Check", "Qualität prüfen", "Hattie-Kriterien", und nach dem Bau eines Arbeitsblatts als Gegenprobe. Nicht für Tests und Klassenarbeiten.
---

# Material-Check

Grundlage: Garay Abad, L. & Hattie, J. (2025). The evolving definition of quality: how teacher
experience and subject domain shape perceptions of instructional materials. Frontiers in
Education. doi:10.3389/feduc.2025.1671376. Befragt wurden 2.102 Lehrkräfte aus Deutschland,
Österreich und der Schweiz.

**Was die Punktzahl bedeutet:** Sie misst, wie gut ein Material erfüllt, was Lehrkräfte an
Material schätzen. Sie misst keine Lernwirkung. Die Gewichte sind Mittelwerte der Wichtigkeit
aus der Studie minus 3 (Skalenmitte). Das beim Bericht immer dazusagen.

## Ablauf

1. Skript ohne Urteil laufen lassen (`<skill>` ist der Ordner dieses Skills):
   ```bash
   python3 -I <skill>/scripts/bewerten.py "<datei.tex>"
   ```
   Es bewertet 10 Kriterien automatisch und listet die offenen. Bei einem PDF sucht es in
   `_Quellen/` eine TeX-Datei mit derselben vierstelligen Nummer und wertet sie aus.
2. Material selbst lesen (bei .tex die Quelle, bei Abbildungen das PDF ansehen).
3. Die offenen Kriterien nach der Rubrik unten bewerten. Automatische Werte nur dann
   überschreiben, wenn der Beleg sichtbar falsch ist. Das Urteil als JSON speichern:
   ```json
   {"anregend": {"wert": 2, "grund": "Fehlerjagd und Fußball-Kontext"},
    "kultur": {"wert": null, "grund": "bei reinem Rechenblatt nicht anwendbar"}}
   ```
4. Skript mit `--urteil <datei.json>` erneut laufen lassen. Für Weiterverarbeitung `--json`.
5. Berichten: Gesamtwert, die zwei Faktoren, die größten Hebel mit je einem konkreten
   Änderungsvorschlag für genau dieses Blatt. Verstöße bei den Formprüfungen zuerst.

## Werte

- `2` erfüllt, `1` teilweise, `0` fehlt
- `null` nicht anwendbar: fällt aus der Wertung, senkt die Punktzahl nicht

## Rubrik für die Urteilskriterien

| Kriterium | 2 | 1 | 0 |
|---|---|---|---|
| `lernziel` Klare Lernziele | Ziel steht ausdrücklich auf dem Blatt oder ist aus Titel und Aufgaben eindeutig ("Quadratische Gleichungen anwenden" + nur Anwendungsaufgaben) | Thema erkennbar, Ziel nicht | weder Thema noch Ziel klar |
| `anregend` Anregende Inhalte | mindestens zwei Aufgaben mit Anlass zum Nachdenken: Kontext, Rätsel, Fehler, Vermutung, offene Frage | eine solche Aufgabe | nur Päckchen |
| `gestaltung` Visuelle Gestaltung | Abbildung, Tabelle oder Skizze trägt die Aufgabe; Weißraum zum Rechnen; lesbar in Schwarzweiß | sauber gesetzt, aber reine Textwüste oder gedrängt | unübersichtlich, Elemente ohne Funktion |
| `lehrplan` Passung Lehrplan | Inhalt und Niveau passen zum Lehrplan der Klassenstufe | Inhalt passt, Niveau zu hoch oder zu niedrig | außerhalb des Lehrplans |
| `lernergebnis` Aufgaben zahlen aufs Ziel ein | jede Aufgabe übt erkennbar das Ziel | einzelne Aufgaben ohne Bezug | kein Zusammenhang |
| `beteiligung` Schüler werden aktiv | Schüler entscheiden, begründen, erklären, stellen selbst etwas her | nur Ausführen vorgegebener Verfahren | Lesen und Abschreiben |
| `kultur` Kulturelle Relevanz | Kontexte aus der Lebenswelt der Schüler, keine Klischees | neutrale Kontexte | Klischees oder fremde Lebenswelt; `null` bei reinem Kalkül |

## Automatische Kriterien (Skript)

| Kriterium | Woran das Skript es erkennt |
|---|---|
| Anpassbarkeit | bearbeitbare TeX-Quelle, mindestens 3 einzeln entnehmbare Aufgaben |
| Struktur | nummerierte Aufgaben, Aufgabentitel oder Abschnittsköpfe, mittlere Satzlänge bis 15 Wörter |
| Differenzierung | Niveau-Markierungen: Zusatz, Sternchen, Stufe, Experte, "für alle, die fertig sind" |
| Lernziel | nur wenn ausdrücklich genannt; sonst Urteil |
| Zeitersparnis | Lösung per QR oder Lösungsdatei mit derselben Nummer |
| Kooperation | Partner, Nachbar, Gruppe, Experten, vergleicht, tauscht |
| Lernbedürfnisse | Tipps, Hilfen, Hinweise, Infobox, Beispiel |
| Kritisches Denken | Anteil AFB III an den Operatoren, Fehleranalyse zählt als III; ab 20 % erfüllt |
| Rückmeldeformen | Selbstprüfung, Fehleranalyse, Selbsteinschätzung, Partnerkontrolle, Probe |
| Technik | QR, GeoGebra, Desmos, Video, Simulation, App |

Die Muster sind Indikatoren. Beim Lesen in Schritt 2 auf falsche Treffer achten und
korrigieren (zum Beispiel "Gruppe" als Wort in einer Sachaufgabe).

## Wofür es nicht taugt

Die Kriterien beschreiben Aufgabenmaterial. Hilfekarten, Formelzettel, Exit-Tickets,
Vorlagen und Laufzettel landen zwangsläufig bei 6 bis 30 Punkten. Bei solchen Dateien keine
Punktzahl berichten, nur die Formprüfungen.

## Nicht bewertet

Diese Studien-Items hängen an der Lehrkraft, nicht am Material: Passung zum eigenen
Unterrichtsstil, eigene Weiterbildung, aktuelle Forschung, besser als Verlagsmaterial,
verbessert meinen Unterricht.
