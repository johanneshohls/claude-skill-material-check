#!/usr/bin/env python3
"""Bewertet ein Arbeitsmaterial (.tex oder .pdf) nach den Kriterien aus
Garay Abad & Hattie (2025), "The evolving definition of quality",
Frontiers in Education, doi:10.3389/feduc.2025.1671376.

Ablauf:
  1. Automatische Indikatoren aus dem Text (deterministisch).
  2. Urteilskriterien kommen als JSON von Claude (--urteil), Rubrik in SKILL.md.
  3. Jedes Kriterium bekommt 0 (fehlt), 1 (teilweise) oder 2 (erfüllt)
     oder null (nicht anwendbar, fällt aus der Wertung).
  4. Gewicht = Mittelwert der Wichtigkeit in der Studie minus 3 (Skalenmitte).
     Das Gewicht misst also, wie stark Lehrkräfte ein Kriterium über "neutral"
     hinaus wichtig finden. Es misst keine Lernwirkung.

Aufruf:
  bewerten.py <datei.tex|datei.pdf> [--urteil urteil.json] [--json]
"""
import argparse
import json
import re
import subprocess
import sys
import unicodedata
from pathlib import Path

# Kriterium: (Name, Faktor, Mittelwert Studie, Item im Original, Art)
# Mittelwerte aus Tabelle 3 und 4 der Studie.
KRITERIEN = {
    "anpassbarkeit":      ("Anpassbar an Lerngruppe und Kontext", "praktisch", 4.36,
                           "High-quality materials ... easily adaptable to different learning contexts and student needs", "auto"),
    "struktur":           ("Klar gegliedert, sofort einsetzbar", "praktisch", 4.32,
                           "Effective materials ... clear organization and structure that facilitate immediate and easy use", "auto"),
    "anregend":           ("Anregende, interaktive Inhalte", "merkmale", 4.16,
                           "Stimulating and interactive content", "urteil"),
    "gestaltung":         ("Visuelle Gestaltung", "merkmale", 4.15,
                           "The visual design ... significant impact on student engagement", "urteil"),
    "differenzierung":    ("Differenzierung", "merkmale", 4.14,
                           "Differentiation options", "auto"),
    "lernziel":           ("Klare Lernziele", "merkmale", 4.13,
                           "Clear learning goals", "auto+urteil"),
    "zeitersparnis":      ("Zeitersparnis", "praktisch", 4.00,
                           "Time saving features", "auto"),
    "lehrplan":           ("Passung zum Rahmenplan", "merkmale", 3.87,
                           "Compliance with curriculum standards", "urteil"),
    "lernergebnis":       ("Aufgaben zahlen auf das Ziel ein", "merkmale", 3.85,
                           "High-quality materials ... explicitly connect content to learning outcomes", "urteil"),
    "kooperation":        ("Zusammenarbeit der Schüler", "merkmale", 3.78,
                           "Opportunity for students to collaborate", "auto"),
    "lernbeduerfnisse":   ("Hilfen für unterschiedliche Lernbedürfnisse", "praktisch", 3.78,
                           "Support for different learning needs", "auto"),
    "kritisches_denken":  ("Kritisches Denken und Problemlösen", "merkmale", 3.75,
                           "High-quality materials ... promote students' critical thinking and problem-solving skills", "auto"),
    "beteiligung":        ("Schüler werden aktiv", "praktisch", 3.66,
                           "Potential for student participation", "urteil"),
    "kultur":             ("Kulturelle Relevanz und Sensibilität", "merkmale", 3.48,
                           "Cultural relevance and sensitivity", "urteil"),
    "bewertungsvielfalt": ("Verschiedene Formen der Rückmeldung", "merkmale", 3.39,
                           "The most effective materials ... include a variety of quality assessment strategies", "auto"),
    "selbstkontrolle":    ("Integrierte Bewertungsinstrumente", "merkmale", 3.31,
                           "Integrated assessment tools", "auto"),
    "technik":            ("Einbindung von Technik", "merkmale", 3.23,
                           "Integration of technology", "auto"),
}
# Bewusst nicht aufgenommen, weil am Material allein nicht prüfbar:
# Match your teaching style, Potential for your own professional development,
# Inclusion of current research, higher quality than publishers,
# improve my ability to deliver effective lessons.

FAKTOREN = {"merkmale": "Merkmale guten Materials", "praktisch": "Praktischer Nutzen"}

# Operatoren nach Anforderungsbereich (AFB), angelehnt an die KMK-Operatorenlisten.
# Einzelne Verben sind kontextabhängig - die Zuordnung ist ein Indikator, kein Urteil.
AFB = {
    "I": ["nenne", "gib an", "zeichne", "skizziere", "miss", "lies ab", "kreuze an", "ordne",
          "vervollständige", "kennzeichne", "markiere", "ergänze", "definiere", "benenne",
          "übertrage", "notiere", "stelle dar", "trage ein", "fülle aus", "kreise ein",
          "teile ein", "setze ein"],
    "II": ["berechne", "bestimme", "ermittle", "löse", "erkläre", "erläutere", "vergleiche",
           "beschreibe", "konstruiere", "stelle auf", "untersuche", "prüfe", "zeige",
           "formuliere", "fasse zusammen", "klammere aus", "multipliziere aus", "forme um",
           "wandle um", "vereinfache", "rechne", "erstelle", "wähle", "schreibe", "drücke aus"],
    "III": ["begründe", "beurteile", "bewerte", "deute", "weise nach", "leite her",
            "diskutiere", "entwickle", "beweise", "interpretiere"],
}

TEX_UMLAUTE = {r'\"a': "ä", r'\"o': "ö", r'\"u': "ü", r'\"A': "Ä", r'\"O': "Ö", r'\"U': "Ü",
               r'\"{a}': "ä", r'\"{o}': "ö", r'\"{u}': "ü", r'\"{A}': "Ä", r'\"{O}': "Ö",
               r'\"{U}': "Ü", r"\ss{}": "ß", r"\ss ": "ß"}


def lesen(pfad: Path) -> tuple[str, str]:
    """Gibt (rohtext, lesetext) zurück. Bei TeX ist rohtext der Quelltext ab \\begin{document}."""
    if pfad.suffix.lower() == ".pdf":
        t = subprocess.run(["pdftotext", "-layout", str(pfad), "-"],
                           capture_output=True, text=True, check=True).stdout
        return t, t
    roh = pfad.read_text(encoding="utf-8", errors="replace")
    roh = re.sub(r"(?<!\\)%.*", "", roh)
    m = re.search(r"\\begin\{document\}", roh)
    koerper = roh[m.end():] if m else roh
    t = koerper
    for k, v in TEX_UMLAUTE.items():
        t = t.replace(k, v)
    t = re.sub(r"\$[^$]*\$", " FORMEL ", t)
    t = re.sub(r"\\\[.*?\\\]", " FORMEL ", t, flags=re.S)
    t = re.sub(r"\\(textbf|textit|emph|section\*?|subsection\*?)\{([^}]*)\}", r"\2", t)
    t = re.sub(r"\\[a-zA-Z]+\*?(\[[^\]]*\])?", " ", t)
    t = re.sub(r"[{}]", " ", t)
    return koerper, re.sub(r"[ \t]+", " ", t)


def treffer(muster: str, text: str) -> list[str]:
    return [m.group(0) for m in re.finditer(muster, text, flags=re.I)]


def operatoren(text: str) -> dict:
    """Zählt Operatoren am Satzanfang (nach Punkt, Doppelpunkt, Zeilenanfang, a))."""
    zaehl = {"I": 0, "II": 0, "III": 0}
    gefunden = []
    for stufe, liste in AFB.items():
        for op in liste:
            teile = op.split()
            if len(teile) == 1:
                muster = rf"(?:^|[.:!?)]\s*|\n\s*|\bund\s+){teile[0]}\b"
            else:  # "Gib ... an", "Stelle ... auf": erstes Wort am Satzanfang, Partikel im Satz
                muster = rf"(?:^|[.:!?)]\s*|\n\s*|\bund\s+){teile[0]}\b[^.\n]{{0,80}}\b{teile[-1]}\b"
            n = len(re.findall(muster, text, flags=re.I | re.M))
            if n:
                zaehl[stufe] += n
                gefunden.append(f"{op} ({stufe}) x{n}")
    # Fehleranalyse ist reflektierend, auch ohne III-Verb.
    fehler = len(treffer(r"fehler(jagd|suche|analyse)|(steckt|enthält) einen? fehler|finde den fehler|beschreibe (seinen|ihren|den) fehler", text))
    if fehler:
        zaehl["III"] += fehler
        gefunden.append(f"Fehleranalyse (III) x{fehler}")
    return {"zaehl": zaehl, "gefunden": gefunden}


def automatisch(pfad: Path, roh: str, text: str) -> dict:
    """Gibt je Kriterium {wert, beleg} zurück."""
    e = {}
    ist_tex = pfad.suffix.lower() == ".tex"
    aufgaben = len(re.findall(r"\\item\b", roh)) if ist_tex else len(treffer(r"^\s*(aufgabe\s+)?\d+[.)]\s", text))
    teilaufg = len(treffer(r"(?:^|\s)[a-h]\)\s", text))
    # Nur Prosa zählt: Formeln raus, Sätze müssen mit Satzzeichen enden.
    prosa = re.sub(r"FORMEL|\b[a-h]\)", " ", text)
    saetze = [x for x in re.findall(r"[^.!?\n]*[A-Za-zÄÖÜäöüß][^.!?]*[.!?]", prosa) if len(x.split()) >= 3]
    satzlaenge = sum(len(x.split()) for x in saetze) / max(len(saetze), 1)
    seiten = None
    if pfad.suffix.lower() == ".pdf":
        info = subprocess.run(["pdfinfo", str(pfad)], capture_output=True, text=True).stdout
        m = re.search(r"Pages:\s+(\d+)", info)
        seiten = int(m.group(1)) if m else None

    # struktur: nummerierte Aufgaben, Aufgabentitel, kurze Sätze, Hinweis oben
    titel = len(re.findall(r"\\item\s*(\\textit\{[^}]*\}\s*)?\\textbf\{", roh)) if ist_tex else 0
    abschnitte = len(re.findall(r"\\(bfseries|textbf\{\\large|section|versuch)\b[^\n]{0,40}(teil|aufgabe|versuch|station|auswert|\{)", roh, re.I)) if ist_tex else 0
    gegliedert = titel >= max(1, aufgaben // 2) or abschnitte >= 2 or not ist_tex
    punkte = sum([aufgaben >= 2, gegliedert, satzlaenge <= 15])
    e["struktur"] = {"wert": 2 if punkte == 3 else (1 if punkte == 2 else 0),
                     "beleg": f"{aufgaben} Aufgaben, {titel} mit fettem Titel, {abschnitte} Abschnittsköpfe, {teilaufg} Teilaufgaben, "
                              f"Satzlänge im Mittel {satzlaenge:.1f} Wörter"}

    # anpassbarkeit: bearbeitbare Quelle + Aufgaben einzeln entnehmbar
    quelle = ist_tex or pfad.with_suffix(".tex").exists() or any(
        (pfad.parent / "_Quellen").glob(pfad.stem + "*.tex")) if pfad.parent.exists() else ist_tex
    e["anpassbarkeit"] = {"wert": 2 if quelle and aufgaben >= 3 else (1 if quelle or aufgaben >= 3 else 0),
                          "beleg": f"bearbeitbare Quelle: {'ja' if quelle else 'nein'}, {aufgaben} einzeln entnehmbare Aufgaben"}

    # differenzierung: mindestens zwei erkennbare Niveaus
    diff = treffer(r"zusatz|sternchen|\\star|\(\*\)|niveau|basis|experte|profi|für alle, die fertig|"
                   r"wahlaufgabe|wähle (eine|zwei)|pflicht|kür|fordern|fördern|für alle, die (weiterkommen|schneller|mehr)|stufe \d|teil c", text)
    e["differenzierung"] = {"wert": 2 if len(set(d.lower() for d in diff)) >= 2 or len(diff) >= 3 else (1 if diff else 0),
                            "beleg": ", ".join(sorted(set(d.lower() for d in diff))) or "keine Niveau-Markierung"}

    # lernziel: ausdrücklich genannt?
    ziel = treffer(r"lernziel|ziel der stunde|am ende (kannst|weißt) du|du kannst danach|ich kann|"
                   r"heute lernst du|nach diesem blatt", text)
    e["lernziel"] = {"wert": 2 if ziel else None,
                     "beleg": ", ".join(set(ziel)) if ziel else "kein Ziel ausdrücklich genannt - Urteil nötig (Titel trägt Ziel?)"}

    # zeitersparnis: Lösung liegt vor, druckfertig
    loesung_qr = bool(treffer(r"loesungsqr|tutorqr|lösungen?\s*(per|über|als)?\s*qr|hilfe & lösung", roh + text))
    loesung_datei = False
    for ordner in [pfad.parent, pfad.parent.parent / "Lösungen" / "_Quellen", pfad.parent.parent.parent / "Lösungen" / "_Quellen"]:
        nr = re.match(r"\d{4}", pfad.stem)
        if nr and ordner.exists() and any(ordner.glob(f"{nr.group(0)}*Lösung*")):
            loesung_datei = True
    druck = ist_tex or pfad.suffix.lower() == ".pdf"
    e["zeitersparnis"] = {"wert": 2 if (loesung_qr or loesung_datei) and druck else (1 if druck else 0),
                          "beleg": f"Lösung per QR: {'ja' if loesung_qr else 'nein'}, Lösungsdatei: {'ja' if loesung_datei else 'nein'}"}

    # kooperation
    koop = treffer(r"partner|nachbar|gruppe|team|stammgruppe|expert|tauscht|vergleicht (eure|mit)|"
                   r"think[- ]pair|erklärt euch|besprecht|zu zweit|zu dritt", text)
    e["kooperation"] = {"wert": 2 if len(koop) >= 2 else (1 if koop else 0),
                        "beleg": ", ".join(sorted(set(k.lower() for k in koop))) or "nur Einzelarbeit erkennbar"}

    # lernbedürfnisse: Hilfen, Tipps, gestufte Hilfe
    hilfe = treffer(r"tipp|hilfe(karte)?|hinweis|nutze (die|den|das)|beispiel:|musterlösung|formelkasten|"
                    r"denke? (an|daran)|erinnerung|schritt \d|tutorqr|infobox|so nutzt du|nutze (den|das) kasten", roh + text)
    e["lernbeduerfnisse"] = {"wert": 2 if len(hilfe) >= 2 else (1 if hilfe else 0),
                             "beleg": ", ".join(sorted(set(h.lower() for h in hilfe))) or "keine Hilfen erkennbar"}

    # kritisches Denken: Anteil AFB III an allen Operatoren
    ops = operatoren(text)
    z = ops["zaehl"]
    gesamt = sum(z.values())
    anteil = z["III"] / gesamt if gesamt else 0
    e["kritisches_denken"] = {"wert": 2 if anteil >= 0.2 else (1 if z["III"] >= 1 else 0),
                              "beleg": f"AFB I/II/III = {z['I']}/{z['II']}/{z['III']} ({anteil:.0%} III); "
                                       + "; ".join(ops["gefunden"])}

    # Selbstkontrolle und Vielfalt der Rückmeldung
    formen = {
        "Lösung zum Selbstprüfen": r"loesungsqr|tutorqr|prüfe (nach|mit)|kontrolliere|selbstkontrolle|lösungen? (am|auf der) rückseite",
        "Fehleranalyse": r"fehler(jagd|suche|analyse)|(steckt|enthält) einen? fehler|finde den fehler|beschreibe (seinen|ihren|den) fehler",
        "Ich-kann-Liste / Selbsteinschätzung": r"ich kann|selbsteinschätzung|ampel|wie sicher|smiley|checkliste|wackelt|\\selbst\b|sitzt",
        "Partnerkontrolle": r"partner(kontrolle)?|tauscht|vergleicht (eure|mit)",
        "Probe": r"mach(e)? die probe|probe:|setze .{0,30} ein und prüfe",
    }
    da = [f for f, m in formen.items() if treffer(m, roh + text)]
    e["selbstkontrolle"] = {"wert": 2 if da else 0, "beleg": ", ".join(da) or "keine Selbstkontrolle"}
    e["bewertungsvielfalt"] = {"wert": 2 if len(da) >= 3 else (1 if len(da) == 2 else 0),
                               "beleg": f"{len(da)} Formen: " + (", ".join(da) or "-")}

    # Technik
    tech = treffer(r"qr|geogebra|desmos|\bapp\b|tablet|simulation|selbr|drillr|video|phet|\blink\b|online", roh + text)
    e["technik"] = {"wert": 2 if len(set(t.lower() for t in tech)) >= 2 else (1 if tech else 0),
                    "beleg": ", ".join(sorted(set(t.lower() for t in tech))) or "ohne Technik"}

    e["_meta"] = {"aufgaben": aufgaben, "teilaufgaben": teilaufg, "seiten": seiten,
                  "satzlaenge": round(satzlaenge, 1), "afb": z}
    return e


def formpruefungen(pfad: Path, roh: str, text: str) -> list[tuple[str, bool, str]]:
    """Formprüfungen. Gehen nicht in die Punktzahl ein."""
    r = []
    farbe = treffer(r"\\(textcolor|color|colorbox)\{(?!black|gray|grey|white)[a-z]+", roh)
    farbe += treffer(r"(fill|draw)=(?!black|gray|grey|white|none)(red|blue|green|orange|yellow|cyan|magenta|violet|purple)", roh)
    r.append(("Schwarzweiß", not farbe, ", ".join(set(farbe)) or "keine Farben"))
    loes = treffer(r"\\begin\{loesung\}|^\s*lösung(en)?:\s*$|\\ifloesung", roh)
    r.append(("Lösung nur per QR, nicht auf dem Blatt", not loes, ", ".join(loes) or "keine Lösung auf dem Blatt"))
    # Heuristik: ae/oe/ue nach Vokal oder q ist echt (Mauer, neue, Quelle), ebenso
    # Fremdwortmuster (aktuell, Frequenz, Koeffizient, Poesie, Michael, Aerosol).
    echt = re.compile(r"[aeiouyq](ae|oe|ue)|ue(ll|nt|nz)|koeff|poe[st]|^ae|ael\b|oe$|uet|zuer|statue", re.I)
    falsch = [w for w in treffer(r"\b\w*(ae|oe|ue)\w*\b", text)
              if not echt.search(w) and w.upper() != w]
    r.append(("Echte Umlaute", not falsch, ", ".join(sorted(set(falsch))[:8]) or "ok"))
    emoji = [c for c in text if unicodedata.category(c) == "So"]
    r.append(("Keine Emojis", not emoji, "".join(set(emoji)) or "ok"))
    return r


def gewicht(mittel: float) -> float:
    return round(max(mittel - 3.0, 0.1), 2)


def auswerten(auto: dict, urteil: dict) -> dict:
    zeilen = []
    for k, (name, faktor, m, item, art) in KRITERIEN.items():
        a = auto.get(k, {})
        u = urteil.get(k)
        if u is not None:
            wert, beleg, quelle = u.get("wert"), u.get("grund", ""), "Urteil"
            if a.get("beleg"):
                beleg = f"{beleg} [auto: {a['beleg']}]"
        elif k in auto and auto[k]["wert"] is not None:
            wert, beleg, quelle = auto[k]["wert"], auto[k]["beleg"], "auto"
        else:
            wert, beleg, quelle = "offen", a.get("beleg", "Urteil fehlt"), "offen"
        zeilen.append({"id": k, "name": name, "faktor": faktor, "mittel": m, "gewicht": gewicht(m),
                       "wert": wert, "quelle": quelle, "beleg": beleg})

    def summe(z):
        wert = [x for x in z if isinstance(x["wert"], int)]
        g = sum(x["gewicht"] for x in wert)
        return round(100 * sum(x["gewicht"] * x["wert"] / 2 for x in wert) / g) if g else None

    faktoren = {f: summe([z for z in zeilen if z["faktor"] == f]) for f in FAKTOREN}
    hebel = sorted([z for z in zeilen if isinstance(z["wert"], int) and z["wert"] < 2],
                   key=lambda z: -z["gewicht"] * (2 - z["wert"]))
    return {"zeilen": zeilen, "gesamt": summe(zeilen), "faktoren": faktoren,
            "offen": [z["id"] for z in zeilen if z["wert"] == "offen"], "hebel": hebel}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("datei", type=Path)
    ap.add_argument("--urteil", type=Path, help="JSON {kriterium: {wert: 0|1|2|null, grund: str}}")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()

    # Zu einem PDF die TeX-Quelle mit derselben Nummer nehmen, wenn es sie gibt:
    # Der Quelltext zeigt QR-Makros, Aufgabentitel und Struktur, das PDF nicht.
    if a.datei.suffix.lower() == ".pdf":
        nr = re.match(r"\d{4}", a.datei.stem)
        quellen = sorted((a.datei.parent / "_Quellen").glob(f"{nr.group(0)}*.tex")) if nr else []
        quellen = [q for q in quellen if "lösung" not in unicodedata.normalize("NFC", q.name).lower()]
        if len(quellen) == 1:
            print(f"(PDF: werte die Quelle {quellen[0].name} aus)", file=sys.stderr)
            a.datei = quellen[0]
    roh, text = lesen(a.datei)
    auto = automatisch(a.datei, roh, text)
    urteil = json.loads(a.urteil.read_text(encoding="utf-8")) if a.urteil else {}
    unbekannt = set(urteil) - set(KRITERIEN)
    if unbekannt:
        sys.exit(f"Unbekannte Kriterien im Urteil: {', '.join(sorted(unbekannt))}")
    erg = auswerten(auto, urteil)
    regeln = formpruefungen(a.datei, roh, text)

    if a.json:
        print(json.dumps({"datei": str(a.datei), "meta": auto["_meta"], **erg,
                          "formpruefungen": [{"regel": r, "ok": ok, "beleg": b} for r, ok, b in regeln]},
                         ensure_ascii=False, indent=2, default=str))
        return

    print(f"Material: {a.datei.name}")
    print(f"Gesamt: {erg['gesamt'] if erg['gesamt'] is not None else '-'} / 100"
          + (f"   (vorläufig, offen: {', '.join(erg['offen'])})" if erg["offen"] else ""))
    for f, n in FAKTOREN.items():
        print(f"  {n}: {erg['faktoren'][f] if erg['faktoren'][f] is not None else '-'} / 100")
    print()
    print(f"{'Kriterium':44} {'Gew.':>5} {'Wert':>5}  Quelle  Beleg")
    for z in sorted(erg["zeilen"], key=lambda z: -z["gewicht"]):
        w = "n/a" if z["wert"] is None else str(z["wert"])
        print(f"{z['name'][:44]:44} {z['gewicht']:>5.2f} {w:>5}  {z['quelle']:6}  {z['beleg'][:110]}")
    print()
    print("Formprüfungen:")
    for r, ok, b in regeln:
        print(f"  [{'ok' if ok else 'VERSTOSS'}] {r}: {b}")
    if erg["hebel"]:
        print()
        print("Größte Hebel (Gewicht mal fehlende Punkte):")
        for z in erg["hebel"][:4]:
            print(f"  {z['name']} ({z['wert']}/2, Gewicht {z['gewicht']})")


if __name__ == "__main__":
    main()
