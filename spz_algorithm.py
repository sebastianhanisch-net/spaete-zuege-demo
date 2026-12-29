"""Suche mit und ohne Kürzung später Züge über den Rechenkern `schachkern` (Rust), dazu die Zugtabelle aus dem Protokoll."""

from __future__ import annotations

import schachkern

import spz_constants as C


def einstellung(kuerzen: bool, ab: int = C.AB_STANDARD, r: int = 0) -> str:
    """Einstellungswörter des Kerns. `ab`: Nummer des ersten Zugs, der gekürzt werden darf; `r`: feste Kürzung, 0 = Stufenregel."""
    if not kuerzen:
        return C.BASIS
    return f"{C.BASIS},{C.KUERZUNG},lmr_ab={ab - 1},lmr_r={r}"


def stand(stellung: str, zuege: tuple = ()) -> dict:
    d = schachkern.stand(C.STELLUNGEN[stellung][1], list(zuege))
    d["gespielt"] = list(zuege)
    return d


def suche(fen: str, modus: str, tiefe: int, knoten: int = 0, zuege: tuple = ()) -> dict:
    """`zuege`: seit `fen` gespielte Züge. Die Suche sieht damit, welche Stellungen schon da waren (Wiederholung zählt als Remis)."""
    return schachkern.suche(fen, modus, tiefe, knoten, list(zuege))


def tiefe_bei_knoten(fen: str, modus: str, knoten: int, zuege: tuple = ()) -> dict:
    """Schrittweises Vertiefen, bis `knoten` verbraucht sind: erreichte Tiefe (letzter abgeschlossener Durchgang), Zug, Wert und
    die erste Tiefe, bei der ein Matt gefunden wurde (sonst None)."""
    e = suche(fen, modus, 64, knoten, zuege)
    matt = next((v[0] for v in e["verlauf"] if v[2] >= 29000), None)
    return {"tiefe": e["tiefe"], "zug": e["zug"], "wert": e["wert"], "matt": matt}


def protokoll(fen: str, modus: str, tiefe: int, zuege: tuple = ()) -> dict:
    """Die erste Ebene (Züge in Prüfreihenfolge) des letzten Durchgangs."""
    return schachkern.protokoll(fen, modus, tiefe, 0, zuege=list(zuege))


def gibt_schach(fen: str, zug: str) -> bool:
    return schachkern.stand(fen, [zug])["schach"]


def warum(nr: int, ruhig: bool, grund: str, tiefe: int, ab: int, im_schach: bool, schach_zug: bool) -> str:
    """Die Regel des Rechenkerns, als Text: warum der Zug Nr. `nr` voll gerechnet oder gekürzt wird."""
    if nr == 1:
        return "erster Zug"
    if tiefe < 3:
        return "Tiefe unter 3"
    if nr < ab:
        return f"unter den ersten {ab - 1}"
    if not ruhig:
        return "Schlag, Umwandlung"
    if im_schach:
        return "im Schach"
    if schach_zug:
        return "gibt Schach"
    if grund == "killer":
        return "Killerzug"
    return "spät und still"


def erwartete_kuerzung(warum_text: str, nr: int, tiefe: int, r: int) -> int:
    """Um wie viele Halbzüge der Kern den Zug nach der Stufenregel (r = 0) oder fest (r > 0) kürzt; der Zug behält mindestens Tiefe 1."""
    if warum_text != "spät und still":
        return 0
    stufe = r if r else 1 + (nr > 8) + (tiefe >= 8 and nr > 16)
    return min(stufe, tiefe - 2)


def zugzeilen(fen: str, prot: dict, tiefe: int, ab: int) -> list[dict]:
    """Je erstem Zug: Nummer in der Prüfreihenfolge, gerechnete Tiefe nach dem Zug, volle Tiefe, Nachsuche, Grund, Knoten.
    `tiefe` ist die Tiefe des letzten Durchgangs; die volle Tiefe nach einem Zug ist eins weniger."""
    voll = tiefe - 1
    im_schach = schachkern.stand(fen)["schach"]
    zeilen = []
    for nr, z in enumerate(prot["zeilen"], start=1):
        versuche = z["versuche"]
        if not versuche:                      # Zug wurde nicht gerechnet (kommt an der Wurzel nicht vor)
            zeilen.append({"nr": nr, "zug": z["zug"], "erst": None, "voll": voll, "kuerzung": 0, "neu_voll": False, "neu_fenster": False,
                           "warum": "nicht gerechnet", "knoten": z["knoten"], "versuche": versuche})
            continue
        erst = versuche[0][0]
        zeilen.append({
            "nr": nr, "zug": z["zug"], "erst": erst, "voll": voll, "kuerzung": voll - erst,
            "neu_voll": voll > erst and len(versuche) > 1 and versuche[1][0] == voll,
            "neu_fenster": any(b - a > 1 for _, a, b, _ in versuche[1:]),
            "warum": warum(nr, z["ruhig"], z["grund"], tiefe, ab, im_schach, gibt_schach(fen, z["zug"])),
            "knoten": z["knoten"], "versuche": versuche,
        })
    return zeilen


def nachsuche_text(zeile: dict) -> str:
    if zeile["neu_voll"]:
        return "Tiefe + Fenster" if zeile["neu_fenster"] else "volle Tiefe"
    return "Fenster" if zeile["neu_fenster"] else "–"
