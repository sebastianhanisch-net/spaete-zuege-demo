"""Kennzahlen und Verdikte (reine Funktionen) sowie das Lesen der vorab gerechneten Messreihen."""

from __future__ import annotations

import json
import math
from pathlib import Path

from schach_wert import ist_matt, wert_text, zahl

MESSUNG = Path(__file__).resolve().parent / "messung"


def lade(name: str) -> list[dict]:
    return json.loads((MESSUNG / name).read_text(encoding="utf-8"))


def komma(x: float, stellen: int = 1) -> str:
    return f"{x:.{stellen}f}".replace(".", ",")


def anteil(teil: int, ganz: int) -> str:
    """"0,7 %" (Anteil mit einer Nachkommastelle)."""
    return f"{komma(100 * teil / ganz)} %" if ganz else "–"


# ---------- Verdikt zur Stellung ----------


def verdikt(zug_ohne: str, wert_ohne: int, zug_mit: str, wert_mit: int, knoten_ohne: int, knoten_mit: int, tiefe: int,
            schwelle: int = 50) -> tuple[str, str]:
    """(Art, Text) zur Kernfrage „Lohnt sich das Kürzen hier?“. `zug_ohne`/`zug_mit`: Schreibweise des besten Zugs; die Werte sind das,
    was die jeweilige Suche dafür erwartet; `knoten_*`: angesehene Stellungen bei derselben Tiefe."""
    matt_ohne = ist_matt(wert_ohne) and wert_ohne > 0
    matt_mit = ist_matt(wert_mit) and wert_mit > 0
    if matt_ohne and not matt_mit:
        return "warning", (f"Bei Tiefe {tiefe} sieht die Suche ohne Kürzung schon das Matt ({zug_ohne}), die mit Kürzung nicht: Sie spielt "
                           f"{zug_mit} ({wert_text(wert_mit)}). Weil sie späte stille Züge flacher rechnet, reicht diese Tiefe dafür noch nicht.")
    if zug_ohne != zug_mit and abs(wert_ohne - wert_mit) >= schwelle:
        return "warning", (f"Mit Kürzung wählt sie bei Tiefe {tiefe} einen anderen Zug: ohne Kürzung {zug_ohne} ({wert_text(wert_ohne)}), mit "
                           f"{zug_mit} ({wert_text(wert_mit)}). Den Zug der vollen Suche findet die kürzende bei dieser Tiefe nicht; welcher "
                           "wirklich besser ist, zeigt erst eine tiefere Suche.")
    if zug_ohne != zug_mit:
        return "info", (f"Beide Suchen wählen bei Tiefe {tiefe} verschiedene Züge ({zug_ohne} und {zug_mit}), bewerten sie aber ähnlich "
                        f"({wert_text(wert_ohne)} und {wert_text(wert_mit)}).")
    if knoten_mit < knoten_ohne:
        return "success", (f"Gleicher Zug ({zug_mit}) bei Tiefe {tiefe} mit {komma(knoten_ohne / knoten_mit)}-mal weniger Knoten: "
                           f"{zahl(knoten_mit)} statt {zahl(knoten_ohne)}.")
    return "info", (f"Gleicher Zug ({zug_mit}); hier spart die Kürzung bei Tiefe {tiefe} nichts ({zahl(knoten_mit)} statt {zahl(knoten_ohne)} "
                    "Knoten).")


def tiefe_eintrag(e: dict) -> str:
    """Zelle der Tabelle „Tiefe bei gleicher Knotenzahl“: erreichte Tiefe, oder ab welcher Tiefe ein Matt gefunden war."""
    return f"Matt ab Tiefe {e['matt']}" if e["matt"] else str(e["tiefe"])


# ---------- Messreihen ----------


def tiefe_zusammen(zeile: dict) -> dict:
    ohne, mit = zeile["ohne"], zeile["mit"]
    return {
        "knoten": zeile["knoten"], "stellungen": len(ohne),
        "ohne": sum(ohne) / len(ohne), "mit": sum(mit) / len(mit),
        "tiefer": sum(m > o for o, m in zip(ohne, mit)),
        "gleich": sum(m == o for o, m in zip(ohne, mit)),
        "flacher": sum(m < o for o, m in zip(ohne, mit)),
    }


def verdikt_tiefe(zeilen: list[dict]) -> tuple[str, str]:
    z = [tiefe_zusammen(x) for x in zeilen]
    teile = ", ".join(f"{komma(x['mit'] - x['ohne'], 2)} Halbzüge bei {zahl(x['knoten'])} Knoten" for x in z)
    return "success", (f"Mit Kürzung erreicht die Suche bei gleicher Knotenzahl im Mittel eine größere nominelle Tiefe (späte Züge bleiben "
                       f"flacher): um {teile} (je {z[0]['stellungen']} Stellungen, ein Zug je Stellung).")


def faktor(zeile: dict) -> float:
    return zeile["ohne"] / zeile["mit"]


def verdikt_kosten(zeilen: list[dict]) -> tuple[str, str]:
    klein, gross = zeilen[0], zeilen[-1]
    return "info", (f"In dieser Messung spart die Kürzung mit jeder Tiefe mehr: bei Tiefe {klein['tiefe']} braucht die volle Suche zusammen "
                    f"{komma(faktor(klein), 2)}-mal so viele Knoten, bei Tiefe {gross['tiefe']} {komma(faktor(gross), 2)}-mal. In "
                    f"{sum(z['gleich'] for z in zeilen)} von {sum(z['stellungen'] for z in zeilen)} Fällen (12 Stellungen, {len(zeilen)} Tiefen) "
                    "wählen beide denselben Zug.")


def regel_zusammen(zeilen: list[dict], schwelle: int = 50) -> list[dict]:
    """Aus den Werten je Stellung: Knoten zusammen, Stellungen mit gleichem Zug wie ohne Kürzung, mit schlechter und besser bewertetem Zug."""
    ohne = zeilen[0]
    return [{
        "name": z["name"], "ab": z["ab"], "r": z["r"], "tiefe": z["tiefe"], "stellungen": len(z["zug"]), "knoten": sum(z["knoten"]),
        "gleich": sum(a == b for a, b in zip(ohne["zug"], z["zug"])),
        "schlechter": sum(d >= schwelle for d in z["diff"]),
        "besser": sum(-d >= schwelle for d in z["diff"]),
        "gekuerzt": z["gekuerzt"], "nach": z["nach"],
    } for z in zeilen]


def verdikt_regeln(zeilen: list[dict]) -> tuple[str, str]:
    """`zeilen`: Ergebnis von `regel_zusammen`; die erste Zeile ist „ohne Kürzung“, die zweite die Vorgabe."""
    basis, vorgabe = zeilen[0], zeilen[1]
    return "info", (f"Bei Tiefe {basis['tiefe']} und {basis['stellungen']} Stellungen wählt die Vorgabe (Stufenregel ab Zug {vorgabe['ab']}) in "
                    f"{vorgabe['gleich']} Stellungen denselben Zug wie ohne Kürzung, in {vorgabe['schlechter']} einen um mindestens einen halben "
                    f"Bauern schlechter bewerteten und in {vorgabe['besser']} einen um so viel besser bewerteten. Sie braucht dafür "
                    f"{anteil(vorgabe['knoten'], basis['knoten'])} der Knoten.")


def bilanz(paare: list[str]) -> dict:
    """Siege, Remis, Niederlagen und Elo-Unterschied aus Sicht der ersten Einstellung. Jedes Paar sind zwei Partien derselben Eröffnung mit
    getauschten Farben, je in halben Punkten; der Fehlerbereich (95 %) rechnet mit dem Mittel je Paar."""
    ergebnisse = [(int(p[0]), int(p[1])) for p in paare]
    alle = [x for p in ergebnisse for x in p]
    mittel = [(a + b) / 4 for a, b in ergebnisse]
    n = len(mittel)
    m = sum(mittel) / n
    se = math.sqrt(sum((x - m) ** 2 for x in mittel) / (n - 1) / n)

    def elo(s: float) -> float:
        return -400 * math.log10(1 / min(0.999, max(0.001, s)) - 1)

    return {
        "partien": len(alle), "siege": alle.count(2), "remis": alle.count(1), "niederlagen": alle.count(0),
        "elo": elo(m), "von": elo(m - 1.96 * se), "bis": elo(m + 1.96 * se),
    }


def verdikt_partien(duelle: list[dict]) -> tuple[str, str]:
    teile = []
    for d in duelle:
        b = bilanz(d["paare"])
        name = "Volle Engine" if d["name"].startswith("Volle") else "Engine bis zum Null-Zug"
        teile.append((name, d["knoten"], b))
    text = "; ".join(f"{name} bei {zahl(k)} Knoten je Zug {b['elo']:+.0f} ({b['von']:+.0f} bis {b['bis']:+.0f})" for name, k, b in teile)
    if all(b["von"] > 0 for _, _, b in teile):
        wie_viele = "beiden" if len(teile) == 2 else f"allen {len(teile)}"
        return "success", f"Die Seite mit Kürzung schneidet in {wie_viele} Vergleichen besser ab (Elo, 95-%-Bereich): {text}."
    return "info", f"Elo-Unterschied der Seite mit Kürzung (95-%-Bereich): {text}. Wo der Bereich die Null enthält, ist kein Vorsprung belegt."
