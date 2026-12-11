# material-check - Claude-Skill zur Bewertung von Arbeitsblättern

Ein Skill für [Claude Code](https://claude.com/claude-code) und die Claude-App. Er bewertet ein
Arbeitsblatt oder eine Stationskarte (`.tex` oder `.pdf`) nach den Qualitätskriterien aus einer
Befragung von 2.102 Lehrkräften und sagt, wo eine Überarbeitung am meisten bringt.

## Grundlage

Garay Abad, L. & Hattie, J. (2025). *The evolving definition of quality: how teacher experience
and subject domain shape perceptions of instructional materials.* Frontiers in Education.
[doi:10.3389/feduc.2025.1671376](https://doi.org/10.3389/feduc.2025.1671376) (Open Access)

Die Studie fragt Lehrkräfte aus Deutschland, Österreich und der Schweiz, was gutes
Unterrichtsmaterial ausmacht, und findet drei Faktoren. 17 der Items lassen sich am Material
selbst prüfen. Die übrigen hängen an der Lehrkraft (eigener Unterrichtsstil, eigene
Weiterbildung) und bleiben draußen.

**Wichtig:** Die Punktzahl misst, wie gut ein Blatt trifft, was Lehrkräfte an Material schätzen.
Sie misst keine Lernwirkung. Die Befragten waren Nutzer einer Materialplattform und haben sich
selbst gemeldet.

## So rechnet der Skill

- Jedes Kriterium bekommt 0 (fehlt), 1 (teilweise) oder 2 (erfüllt). `null` heißt nicht
  anwendbar und fällt aus der Wertung.
- **10 Kriterien prüft ein Python-Skript automatisch** im Quelltext: Differenzierung,
  Partnerarbeit, Hilfen, Selbstkontrolle, Anteil der Aufgaben im Anforderungsbereich III
  (Operatoren wie begründe, beurteile, Fehleranalyse), Gliederung und weitere.
- **7 Kriterien bewertet Claude** nach einer Rubrik in `SKILL.md`, zum Beispiel Gestaltung,
  Lernziel und anregende Inhalte.
- Gewicht = Mittelwert der Wichtigkeit in der Studie minus 3 (Skalenmitte). Anpassbarkeit
  (4,36) wiegt damit sechsmal so viel wie Technikeinsatz (3,23).
- Die **Hebel** am Ende sind die Kriterien mit dem größten Produkt aus Gewicht und fehlenden
  Punkten.
- Dazu kommen Formprüfungen, die nicht in die Punktzahl eingehen: keine Farben, keine Lösung
  auf dem Blatt, echte Umlaute, keine Emojis.

## Beispiel

```bash
python3 scripts/bewerten.py "beispiel/0101 AB Prozentrechnung anwenden.tex" --urteil beispiel/urteil.json
```

```
Gesamt: 85 / 100
  Merkmale guten Materials: 83 / 100
  Praktischer Nutzen: 90 / 100
...
Größte Hebel (Gewicht mal fehlende Punkte):
  Visuelle Gestaltung (1/2, Gewicht 1.15)
  Zeitersparnis (1/2, Gewicht 1.0)
  Zusammenarbeit der Schüler (1/2, Gewicht 0.78)
```

Ohne `--urteil` rechnet das Skript nur die automatischen Kriterien und markiert das Ergebnis
als vorläufig. Mit `--json` kommt alles maschinenlesbar.

## Installation

**Claude Code**

```bash
git clone https://github.com/johanneshohls/claude-skill-material-check.git ~/.claude/skills/material-check
```

Danach `claude` neu starten. Aufruf zum Beispiel mit "Bewerte dieses Arbeitsblatt".

**Claude-App / claude.ai**

Ordner als ZIP packen und unter Einstellungen als Skill hochladen.

## Voraussetzung

Python 3.9 oder neuer, keine Zusatzpakete. Für PDFs ohne TeX-Quelle `pdftotext` aus Poppler
(`brew install poppler` oder `apt install poppler-utils`).

## Grenzen

- Die automatischen Kriterien arbeiten mit Suchmustern für deutsche Arbeitsaufträge. Sie
  treffen nicht immer. Claude liest das Blatt deshalb selbst und korrigiert falsche Treffer.
- Hilfekarten, Formelzettel und Exit-Tickets sind kein Aufgabenmaterial und landen
  zwangsläufig weit unten.
- Bei PDFs ohne Quelle gehen Gliederung und QR-Codes verloren. TeX-Quellen liefern
  genauere Werte.

## Lizenz

MIT. Die englischen Item-Formulierungen im Skript sind kurze Zitate aus der oben genannten
Studie (CC BY).
