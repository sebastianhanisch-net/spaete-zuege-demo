"""Rechnet die Messreihen der Demo vorab und schreibt sie nach messung/.

    python tools/messen.py            # alles (die Partien dauern lange)
    python tools/messen.py schnell    # ohne Partien

Höchstens 4 Threads (THREADS).

1. tiefe.json: erreichte Tiefe bei fester Knotenzahl, ohne und mit Kürzung, an 200 Eröffnungsstellungen.
2. kosten.json: Knoten bis zu fester Tiefe über zwölf feste Stellungen, ohne und mit Kürzung, dazu wie oft gekürzt und nachgesucht wurde.
3. regeln.json: verschiedene Regeln (ab welchem Zug, um wie viel) bei Tiefe 5 an 200 Stellungen: Knoten, gleicher Zug, besser oder
   schlechter bewerteter Zug.
4. partien.json: Partien zwischen zwei Einstellungen bei fester Knotenzahl je Zug, 200 Eröffnungen mit getauschten Farben;
   gespeichert wird je Eröffnung das Ergebnis beider Partien in halben Punkten der ersten Einstellung.
"""

import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import schachkern  # noqa: E402

import spz_algorithm as A  # noqa: E402
import spz_constants as C  # noqa: E402

ERGEBNIS = ROOT / "messung"
THREADS = int(os.environ.get("SPZ_THREADS", "4"))


def zugfolgen() -> list[list[str]]:
    zeilen = (ERGEBNIS / "eroeffnungen_200.txt").read_text(encoding="utf-8").split("\n")
    return [z.split() for z in zeilen if z]


def stellungen() -> list[str]:
    """Die 200 Stellungen nach je sechs Eröffnungszügen."""
    return [schachkern.stand(C.START, z)["fen"] for z in zugfolgen()]


def _je(fens, funktion):
    with ThreadPoolExecutor(THREADS) as pool:
        return list(pool.map(funktion, fens))


# ---------- 1. Tiefe bei fester Knotenzahl ----------


def tiefen(fens: list[str], knoten: int) -> tuple[list[int], list[int]]:
    ohne = _je(fens, lambda f: A.tiefe_bei_knoten(f, A.einstellung(False), knoten)["tiefe"])
    mit = _je(fens, lambda f: A.tiefe_bei_knoten(f, A.einstellung(True), knoten)["tiefe"])
    return ohne, mit


def tiefe() -> list[dict]:
    fens = stellungen()
    out = []
    for knoten in C.BUDGETS:
        ohne, mit = tiefen(fens, knoten)
        out.append({"knoten": knoten, "ohne": ohne, "mit": mit})
        print("tiefe", knoten, sum(ohne) / len(ohne), sum(mit) / len(mit), flush=True)
    return out


# ---------- 2. Kosten bis zu fester Tiefe ----------


def kosten_zeile(t: int) -> dict:
    ohne = _je(C.ZWOELF, lambda f: A.suche(f, A.einstellung(False), t))
    mit = _je(C.ZWOELF, lambda f: A.suche(f, A.einstellung(True), t))
    faktoren = sorted(o["knoten"] / m["knoten"] for o, m in zip(ohne, mit))
    n = len(faktoren)
    return {
        "tiefe": t,
        "ohne": sum(o["knoten"] for o in ohne),
        "mit": sum(m["knoten"] for m in mit),
        "faktor_median": round((faktoren[(n - 1) // 2] + faktoren[n // 2]) / 2, 4),
        "gleich": sum(o["zug"] == m["zug"] for o, m in zip(ohne, mit)),
        "stellungen": n,
        "gekuerzt": sum(m["statistik"]["lmr_gekuerzt"] for m in mit),
        "nach": sum(m["statistik"]["lmr_nach"] for m in mit),
    }


KOSTEN_TIEFEN = (3, 4, 5, 6, 7)


def kosten(tiefen_liste=KOSTEN_TIEFEN) -> list[dict]:
    out = []
    for t in tiefen_liste:
        out.append(kosten_zeile(t))
        print("kosten", t, out[-1], flush=True)
    return out


# ---------- 3. Regeln im Vergleich ----------


def wert_nach(fen: str, zug: str, tiefe_: int) -> int:
    """Wert des Zugs aus Sicht des Ziehenden: die Folgestellung ohne Kürzung mit einer Tiefe weniger gesucht, Vorzeichen gedreht."""
    d = schachkern.stand(fen, [zug])
    if d["ende"]:
        return 30000 if d["ende"] == "matt" else 0
    return -A.suche(d["fen"], A.einstellung(False), tiefe_ - 1)["wert"]


def regel_daten(fens: list[str], varianten=C.REGEL_VARIANTEN, tiefe_: int = C.REGEL_TIEFE) -> list[dict]:
    """Je Variante und Stellung: angesehene Knoten, gewählter Zug, gekürzte und nachgesuchte Züge und `diff`: wie viel schlechter der
    Zug bewertet ist als der Zug ohne Kürzung (beide mit `wert_nach` ohne Kürzung bewertet, 0 bei gleichem Zug, negativ: besser)."""
    ohne = _je(fens, lambda f: A.suche(f, A.einstellung(False), tiefe_))

    @lru_cache(maxsize=None)
    def wert(fen, zug):
        return wert_nach(fen, zug, tiefe_)

    def diff(x):
        fen, a, b = x
        return 0 if a == b else wert(fen, a) - wert(fen, b)

    def eintrag(name, ab, r, ergebnisse):
        return {
            "name": name, "ab": ab, "r": r, "tiefe": tiefe_, "knoten": [e["knoten"] for e in ergebnisse],
            "zug": [e["zug"] for e in ergebnisse],
            "gekuerzt": sum(e["statistik"]["lmr_gekuerzt"] for e in ergebnisse),
            "nach": sum(e["statistik"]["lmr_nach"] for e in ergebnisse),
            "diff": _je([(f, o["zug"], e["zug"]) for f, o, e in zip(fens, ohne, ergebnisse)], diff),
        }

    out = [eintrag("ohne Kürzung", None, None, ohne)]
    for name, ab, r in varianten:
        modus = A.einstellung(True, ab, r)
        out.append(eintrag(name, ab, r, _je(fens, lambda f: A.suche(f, modus, tiefe_))))
        print("regeln", name, sum(out[-1]["knoten"]), sum(d != 0 for d in out[-1]["diff"]), flush=True)
    return out


def regeln() -> list[dict]:
    return regel_daten(stellungen())


# ---------- 4. Partien ----------


def partien(duell: dict, eroeffnungen: list[list[str]], threads: int = THREADS) -> list[str]:
    paare = schachkern.duell(duell["a"], duell["b"], eroeffnungen, duell["knoten"], threads)
    return [f"{x}{y}" for x, y in paare]


def schreibe(name: str, daten) -> None:
    (ERGEBNIS / name).write_text(json.dumps(daten, ensure_ascii=False, separators=(",", ":")).replace("},{", "},\n{") + "\n",
                                 encoding="utf-8", newline="\n")
    print(name, "geschrieben", flush=True)


if __name__ == "__main__":
    nur = [a for a in sys.argv[1:] if a != "schnell"]
    if not nur or "kosten" in nur:
        schreibe("kosten.json", kosten())
    if not nur or "tiefe" in nur:
        schreibe("tiefe.json", tiefe())
    if not nur or "regeln" in nur:
        schreibe("regeln.json", regeln())
    if "schnell" not in sys.argv and (not nur or "partien" in nur):
        datei = ERGEBNIS / "partien.json"       # fertige Vergleiche bleiben, der Lauf ist fortsetzbar (Datei löschen: alles neu)
        ergebnisse = json.loads(datei.read_text(encoding="utf-8")) if datei.exists() else []
        fertig = [{k: d[k] for k in ("name", "a", "b", "knoten")} for d in ergebnisse]
        for duell in C.DUELLE:
            if duell in fertig:
                continue
            ergebnisse.append({**duell, "paare": partien(duell, zugfolgen())})
            schreibe("partien.json", ergebnisse)
            print(duell["name"], duell["knoten"], flush=True)
