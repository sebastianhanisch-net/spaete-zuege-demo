# Späte Züge: kürzer rechnen, tiefer kommen – Streamlit-Demo

**[→ Demo live ausprobieren](https://sebastianhanisch-spaete-zuege-demo.streamlit.app/)**

Achtes Stück der Reihe **Schachengine** („Konzepte“) für die Website „Sebastian Hanisch – Operations Research und Machine Learning“. Die Reihe baut eine
kleine Engine Stück für Stück auf. Hier kommt die **Kürzung später Züge** hinzu (Fachwort: *Late Move Reductions*).

## Warum dieses Problem

Eine Suche mit fester Tiefe rechnet jeden Zug gleich tief, auch wenn nach dem Sortieren die aussichtsreichen Züge vorne stehen. Die Idee: Die hinteren
**stillen Züge** (die nichts schlagen) erst flach prüfen und die volle Tiefe nur nachholen, wenn einer dabei überrascht.
**Kernfrage:** Wie viel tiefer kommt man damit, und was geht verloren?

## Modell

Je Stellung werden die Züge sortiert. Der erste Zug und die nächsten (Vorgabe: Züge 1 bis 3) werden voll gerechnet. Ab Zug 4 wird ein stiller Zug, der nicht umwandelt,
kein Schach gibt, nicht aus dem Schach herausführt und kein „Killerzug“ ist, bei mindestens 3 Halbzügen Resttiefe **um einen Halbzug** flacher gerechnet,
ab Zug 9 um zwei, sofern mindestens 4 Halbzüge Resttiefe bleiben (ab 8 Halbzügen Resttiefe ab Zug 17 um drei). Ein Halbzug ist ein Zug einer Seite. Findet die flache Rechnung den Zug besser als das Beste bisher, wird er mit voller Tiefe noch
einmal gerechnet. Einzelheiten im Expander „📐 Mathematische Formulierung“.

## Methodik

- **Rechenkern** `schachkern` 0.3.0 in Rust, derselbe wie in den anderen Stücken. Verglichen wird dieselbe Engine (Ruhesuche, Zugsortierung,
  Transpositionstabelle, Nullfenster, Aspirationsfenster, Null-Zug, volle Bewertung) mit und ohne Kürzung.
- **Regler:** Stellung, Suchtiefe (3 bis 6 Halbzüge), „Kürzen ab Zug Nr.“, „Um wie viel“.
- **Zweiter Rechenweg** in Python: die Kürzungsregel ist in `tests/test_oracle_spaete_zuege.py` neu geschrieben (das Killer-Merkmal kommt dabei aus dem
  Protokoll des Kerns), die übrigen Zugmerkmale und ein Mattlöser stammen aus eigenem Code (`tests/schach_ref.py`), nur für die Tests.

## Befunde (gemessen, keine Behauptungen)

**Von Hand** (Startstellung, Tiefe 5, Vorgabe): Die ersten zehn Züge in der Reihenfolge der Sortierung und die Halbzüge, mit denen die Stellung danach
gerechnet wird (voll wären 4):

| Nr. | Halbzüge | Warum |
|---|---|---|
| 1 | 4 | erster Zug |
| 2 | 4 | unter den ersten 3 |
| 3 | 4 | unter den ersten 3 |
| 4 | 3 | ab Zug 4 um einen |
| 5 | 3 | ab Zug 4 um einen |
| 6 | 3 | ab Zug 4 um einen |
| 7 | 3 | ab Zug 4 um einen |
| 8 | 3 | ab Zug 4 um einen |
| 9 | 2 | ab Zug 9 um zwei |
| 10 | 2 | ab Zug 9 um zwei |

Von den 20 ersten Zügen werden 17 flach gerechnet, 3 davon ein zweites Mal mit voller Tiefe.

**Wie viel tiefer bei gleicher Knotenzahl?** 200 Stellungen nach je sechs zufälligen, ungefähr ausgeglichenen Eröffnungszügen, ein Zug je Stellung; erreichte
(abgeschlossene, nominelle: späte Züge bleiben flacher) Tiefe im Mittel, ohne und mit Kürzung, dazu in wie vielen Stellungen die kürzende Suche tiefer, gleich tief oder flacher kommt:

| Knoten je Zug | Tiefe ohne | Tiefe mit | tiefer | gleich | flacher |
|---|---|---|---|---|---|
| 8.000 | 3,81 | 4,86 | 176 | 24 | 0 |
| 50.000 | 5,25 | 7,00 | 199 | 1 | 0 |
| 200.000 | 6,51 | 8,74 | 200 | 0 | 0 |

**Umgekehrt: Knoten bis zu fester Tiefe**, zusammengezählt über zwölf feste Stellungen (mit allen flacheren Tiefen davor). „Faktor“ ist ohne geteilt durch mit,
„Median“ der Median der zwölf Faktoren, „Nachsuche“ der Anteil der flach gerechneten Züge in der ganzen Suche, die noch einmal mit voller Tiefe gerechnet werden:

| Tiefe | ohne Kürzung | mit Kürzung | Faktor | Median | gleicher Zug | Nachsuche |
|---|---|---|---|---|---|---|
| 3 | 37.717 | 25.405 | 1,48 | 1,76 | 8 von 12 | 1,0 % |
| 4 | 124.833 | 58.047 | 2,15 | 2,59 | 9 von 12 | 0,8 % |
| 5 | 476.991 | 192.381 | 2,48 | 3,07 | 8 von 12 | 0,7 % |
| 6 | 1.369.421 | 367.077 | 3,73 | 3,64 | 11 von 12 | 0,8 % |
| 7 | 4.140.112 | 721.697 | 5,74 | 5,76 | 10 von 12 | 0,6 % |

Zusammen wählen beide in 46 von 60 Fällen denselben Zug.

**Ab welchem Zug und um wie viel?** 200 Eröffnungsstellungen, Tiefe 5. „Knoten“ ist der Anteil an den Knoten ohne Kürzung, „gleich“ die Zahl der Stellungen mit
demselben Zug wie ohne Kürzung, „schlechter“ und „besser“ die Zahl der Stellungen, in denen der andere Zug um mindestens einen halben Bauern schlechter oder
besser bewertet ist. Zur Bewertung wird die Stellung nach dem Zug ohne Kürzung mit einem Halbzug weniger ausgerechnet; das ist selbst nur eine Näherung.

| Regel | Knoten | gleich | schlechter | besser |
|---|---|---|---|---|
| ohne Kürzung | 100,0 % | 200 | 0 | 0 |
| Stufenregel ab Zug 4 (Vorgabe) | 27,8 % | 135 | 2 | 0 |
| Stufenregel ab Zug 2 | 26,1 % | 131 | 2 | 0 |
| Stufenregel ab Zug 9 | 36,6 % | 153 | 1 | 0 |
| ab Zug 4, immer 1 Halbzug | 37,0 % | 152 | 1 | 0 |
| ab Zug 4, immer 2 Halbzüge | 24,0 % | 132 | 2 | 0 |
| ab Zug 4, immer 3 Halbzüge | 18,3 % | 124 | 1 | 0 |

In der Vorgabe wird in diesen Stellungen 1,3 % der flach gerechneten Züge noch einmal mit voller Tiefe gerechnet. Gemessen sind nur Eröffnungsstellungen;
über taktische Stellungen sagt diese Tabelle wenig (siehe unten).

**Was bringt sie im Spiel?** Je 200 Eröffnungen mit getauschten Farben (400 Partien), feste Knotenzahl je Zug für beide Seiten. Elo-Unterschied aus Sicht der
Seite mit Kürzung, mit 95-%-Bereich:

| Engine | Knoten je Zug | Siege / Remis / Niederlagen | Elo |
|---|---|---|---|
| volle Engine | 8.000 | 228 / 82 / 90 | +125 (+94 bis +158) |
| bis Null-Zug | 8.000 | 182 / 85 / 133 | +43 (+13 bis +74) |

„Volle Engine“ heißt: mit allen Suchtechniken der Reihe (auch Beschneiden und Abtauschwert) und der Bewertung von Hand (ohne gelernte Gewichte und Netz). „Bis Null-Zug“ ist die Engine dieser Demo. Die
Elo-Zahlen vergleichen zwei Einstellungen derselben Engine bei diesen Knotenzahlen; über die Spielstärke gegen Menschen oder andere Programme sagen sie nichts.

Die Messreihen erzeugt `python tools/messen.py`; `tests/test_claims.py` prüft die Zahlen (teure Reihen an einem Teil, der neu gerechnet wird).

## Ehrliche Grenzen

- **Ein Matt durch einen stillen Zug** kann später gefunden werden. Preset „Matt, das spät gefunden wird“: ohne Kürzung Matt in 2 ab Tiefe 3, mit Kürzung ab Tiefe 5.
  Bei 8.000 Knoten je Zug findet die Suche ohne Kürzung das Matt, die kürzende kommt bis Tiefe 4 und findet es nicht; bei 50.000 findet auch sie es.
  In `tests/test_oracle_spaete_zuege.py` stehen fünf solche Stellungen (Matt in 2, Mattzug still und ohne Schach), die ein eigener Mattlöser bestätigt: ohne
  Kürzung findet der Kern das Matt bei Tiefe 3, mit Kürzung erst bei Tiefe 4 oder 5.
- **Der beste Zug geht bei gleicher Tiefe verloren.** Preset „Der beste Zug geht verloren“: d7–d5 greift zugleich die Dame (durch den geöffneten Läufer) und den
  Läufer an. Bei Tiefe 4 und 5 spielt die kürzende Engine stattdessen e7–e6; bei Tiefe 5 rechnet sie dafür mit −0,8, während die Suche ohne Kürzung mit d7–d5 auf +1,8 kommt. Bei Tiefe 6 findet auch die kürzende Engine d7–d5.
- Die Zahlen gelten für diese Engine, die genannten Knotenzahlen, Tiefen und Stellungen.
- Stockfish rechnet die Kürzung aus Tiefe und Zugnummer mit vielen Korrekturen; hier gilt die einfache Stufenregel.

## Verifikation

- **Orakel:** Die Kürzungsregel ist in Python neu geschrieben und stimmt in den geprüften Stellungen Zug für Zug mit den Tiefen im Protokoll des Kerns
  überein; abgeschaltet (ohne das Wort) und mit einer Grenze über jeder Zugzahl kommt dieselbe Knotenzahl heraus; Mattlöser für die Mattstellungen.
- **Partien:** Die Elo-Werte werden aus den gespeicherten Ergebnissen je Eröffnung neu berechnet; ein Teil der Partien wird im Test neu gespielt.
- **Oberfläche:** AppTest für jede Stellung, jedes Preset, jeden Knopf, Spielen bis zum Matt und den Permalink.

## Quellen

- [Stockfish, search.cpp, `reduction`](https://github.com/official-stockfish/Stockfish/blob/bdd7e18ed883af61cb429931b0ee4e4a908ec05c/src/search.cpp):
  Kürzung aus Tiefe und Zugnummer mit vielen Korrekturen, Nachsuche, wenn die flache Suche besser ausfällt.
- Schachfiguren: Satz „cburnett“ von Colin M.L. Burnett, der Standard auf Lichess, genutzt unter BSD-Lizenz
  ([figuren/LICENSE.txt](figuren/LICENSE.txt)).

## Dateistruktur

| Datei | Zweck |
|---|---|
| `app.py` | Streamlit-App |
| `spz_algorithm.py` | Anbindung an den Rechenkern, Zugtabelle aus dem Protokoll |
| `spz_constants.py` | Stellungen, Regler, Presets, Partie-Einstellungen |
| `spz_evaluation.py` | Verdikte, Elo-Rechnung, Messreihen lesen |
| `spz_presets.py`, `spz_layout.py`, `spz_visualization.py` | Permalink und Presets, fester Kopf, Diagramm |
| `schach_brett.py`, `schach_pdf.py`, `schach_wert.py` | Brett, Zugschreibweise, PDF, Werte als Text |
| `tools/messen.py`, `messung/` | Messreihen und ihre Ergebnisse |
| `figuren/` | die zwölf Figuren als SVG, mit Lizenz |
| `modul_frisch.py` | lädt geänderte Hilfsmodule in der Cloud neu |
| `tests/` | Tests, darin `schach_ref.py` als zweiter Rechenweg |

## Bewusst nicht umgesetzt

Die Kürzungsformel von Stockfish mit Logarithmus und Korrekturen, das Weglassen später Züge (eigenes Stück „Beschneiden“) und eigene Stellungen als FEN.

## Lokal ausführen

Der Rechenkern kommt unter Linux als fertiges Wheel aus `requirements.txt`. Unter Windows und macOS vorher aus den Quellen des Kerns bauen
(Rust und maturin nötig).

```bash
pip install -r requirements.txt
streamlit run app.py
```

## Tests ausführen

```bash
pip install -r requirements-dev.txt
pytest tests/ -v
```

Gebaut mit Streamlit, Plotly und Rust.

---

Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html).
