"""Orakel: unabhängige Rechnungen gegen den Rechenkern.

1. Die Kürzungsregel, in Python neu geschrieben (Zugnummer, Schlagzug und Schach aus `schach_ref.py`), gegen die Tiefen im Protokoll.
2. Abgeschaltet: ohne das Wort und mit einer Grenze über jeder Zugzahl kommt dieselbe Knotenzahl heraus.
3. Erzwungene Matts: ein eigener Mattlöser in Python (kein Abschneiden außer dem Nötigen) bestätigt die Stellungen, in denen der Kern
   ohne Kürzung bei Tiefe 3 matt findet, mit Kürzung aber erst später.
"""

import pytest
import schachkern

import schach_ref as R
import spz_algorithm as A
import spz_constants as C

STELLEN = list(C.ZWOELF) + [C.STELLUNGEN[k][1] for k in ("matt", "doppel", "eroeffnung")]


def _merkmale_referenz(fen):
    """Je erlaubtem Zug (UCI): (still, gibt Schach) aus der Python-Referenz, dazu ob die Seite am Zug im Schach steht."""
    st = R.Stellung.aus_fen(fen)
    out = {}
    for zug, neu in R.legale(st):
        von, nach, umw, art = zug
        still = nach not in st.brett and art != "ep" and not umw
        out[R.uci(zug)] = (still, R.im_schach(neu))
    return out, R.im_schach(st)


def _regel(nr, still, im_schach, schach_zug, killer, tiefe, ab, r):
    """Die Regel des Rechenkerns, unabhängig geschrieben: um wie viele Halbzüge der Zug Nr. `nr` gekürzt wird."""
    if nr == 1 or tiefe < 3 or nr < ab or not still or im_schach or schach_zug or killer:
        return 0
    stufe = r if r else 1 + (1 if nr > 8 else 0) + (1 if tiefe >= 8 and nr > 16 else 0)
    return min(stufe, tiefe - 2)


def _protokoll_pruefen(fen, tiefe, ab, r):
    prot = A.protokoll(fen, A.einstellung(True, ab, r), tiefe)
    letzte = A.suche(fen, A.einstellung(True, ab, r), tiefe)["tiefe"]
    merkmale, im_schach = _merkmale_referenz(fen)
    zeilen = prot["zeilen"]
    assert sorted(z["zug"] for z in zeilen) == sorted(merkmale), fen          # genau die erlaubten Züge, jeder einmal
    abweichungen = []
    for nr, z in enumerate(zeilen, start=1):
        still, schach_zug = merkmale[z["zug"]]
        assert z["ruhig"] == still, (fen, z["zug"])
        erwartet = letzte - 1 - _regel(nr, still, im_schach, schach_zug, z["grund"] == "killer", letzte, ab, r)
        if z["versuche"][0][0] != erwartet:
            abweichungen.append((nr, z["zug"], z["versuche"][0][0], erwartet))
    assert not abweichungen, (fen, tiefe, ab, r, abweichungen)
    return zeilen


@pytest.mark.parametrize("fen", STELLEN)
def test_kuerzungsregel_stimmt_mit_dem_protokoll_bei_der_vorgabe(fen):
    for tiefe in (3, 4):
        _protokoll_pruefen(fen, tiefe, C.AB_STANDARD, 0)


@pytest.mark.parametrize("fen", STELLEN[:6])
@pytest.mark.parametrize("ab, r", [(2, 0), (9, 0), (4, 1), (4, 3), (2, 2)])
def test_kuerzungsregel_stimmt_auch_mit_anderen_reglern(fen, ab, r):
    _protokoll_pruefen(fen, 4, ab, r)


def test_kuerzungsregel_bei_tiefe_5_an_der_startstellung():
    zeilen = _protokoll_pruefen(C.START, 5, C.AB_STANDARD, 0)
    erste = [z["versuche"][0][0] for z in zeilen[:10]]
    assert erste == [4, 4, 4, 3, 3, 3, 3, 3, 2, 2]                              # die Liste aus README und App


@pytest.mark.parametrize("tiefe", [3, 4, 5])
def test_abgeschaltet_und_grenze_ueber_jeder_zugzahl_wirken_gleich(tiefe):
    """Ohne das Wort `lmr` und mit `lmr_ab=60` (mehr als die Stellungen Züge haben) wird nichts gekürzt: dieselbe Knotenzahl."""
    ohne_wort = C.BASIS
    weit = C.BASIS + ",lmr,lmr_ab=60"
    for fen in STELLEN:
        assert len(schachkern.legale_zuege(fen)) < 60
        a, b = schachkern.suche(fen, ohne_wort, tiefe), schachkern.suche(fen, weit, tiefe)
        assert (a["knoten"], a["zug"], a["wert"]) == (b["knoten"], b["zug"], b["wert"]), fen
        assert b["statistik"]["lmr_gekuerzt"] == 0
        assert A.einstellung(False) == ohne_wort


def test_mit_kuerzung_wird_wirklich_gekuerzt():
    a, b = A.suche(C.STELLUNGEN["kiwipete"][1], A.einstellung(False), 4), A.suche(C.STELLUNGEN["kiwipete"][1], A.einstellung(True), 4)
    assert b["statistik"]["lmr_gekuerzt"] > 0 and b["knoten"] < a["knoten"]


# ---------- Mattlöser ----------


def _folgen(st):
    """(Zug, Folgestellung) der erlaubten Züge, ohne sie für die spätere Prüfung doppelt zu erzeugen."""
    for zug in R.pseudo(st):
        neu = R.ziehe(st, zug)
        if not R.im_schach(neu, st.weiss):
            yield zug, neu


def _erzwingt(st, n):
    """`st`: die verteidigende Seite ist am Zug. Gibt es in höchstens `n` Zügen des Angreifers (den eben gemachten mitgezählt) matt?"""
    schach = R.im_schach(st)
    if n == 1:
        return schach and next(_folgen(st), None) is None
    antworten = list(_folgen(st))
    if not antworten:
        return schach
    return all(any(_erzwingt(neu2, n - 1) for _, neu2 in sorted(_folgen(neu), key=lambda p: not R.im_schach(p[1]))) for _, neu in antworten)


def mattzuege(fen, n):
    """Alle ersten Züge (UCI), die in höchstens `n` eigenen Zügen matt erzwingen."""
    return [R.uci(z) for z, neu in _folgen(R.Stellung.aus_fen(fen)) if _erzwingt(neu, n)]


# (Stellung, Mattzug, erste Tiefe, ab der die Suche mit Kürzung das Matt findet)
MATTS = [
    (C.STELLUNGEN["matt"][1], "h4h2", 5),
    ("8/5N2/3P1Q2/8/5N1R/4P3/k7/3K4 w - - 1 1", "f4d3", 5),
    ("8/2PN4/6Q1/4P3/2B3PP/5R2/8/k5K1 w - - 3 1", "f3b3", 5),
    ("8/3N4/6Q1/2P1P3/2B4P/k7/6P1/5RK1 w - - 1 1", "f1b1", 4),
    ("R7/3P4/8/4QN2/7P/2P2B2/5PP1/2k1K2R w K - 1 1", "e5e2", 5),
]


@pytest.mark.parametrize("fen, zug, ab_tiefe", MATTS)
def test_matt_in_zwei_durch_stillen_zug_erst_tiefer_gefunden(fen, zug, ab_tiefe):
    merkmale, _ = _merkmale_referenz(fen)
    assert merkmale[zug] == (True, False)                      # der Mattzug ist still und gibt kein Schach
    assert mattzuege(fen, 1) == []                             # es gibt kein Matt in einem Zug
    loesungen = mattzuege(fen, 2)
    assert zug in loesungen
    ohne = A.suche(fen, A.einstellung(False), 3)
    assert ohne["wert"] == R.MATT - 3 and ohne["zug"] in loesungen
    for t in range(3, ab_tiefe):
        assert A.suche(fen, A.einstellung(True), t)["wert"] < 29000, t
    mit = A.suche(fen, A.einstellung(True), ab_tiefe)
    assert mit["wert"] == R.MATT - 3 and mit["zug"] in loesungen


def test_der_mattzug_des_presets_ist_der_einzige():
    assert mattzuege(C.STELLUNGEN["matt"][1], 2) == ["h4h2"]


def test_doppelangriff_greift_dame_und_laeufer_an():
    """Der Zug d7–d5 im Preset greift zugleich die Dame auf f5 (Läufer c8 durch die geöffnete Diagonale) und den Läufer c4 an."""
    fen = C.STELLUNGEN["doppel"][1]
    zug, neu = next((z, n) for z, n in R.legale(R.Stellung.aus_fen(fen)) if R.uci(z) == "d7d5")
    assert neu.brett[R.feld_von("f5")] == "Q" and neu.brett[R.feld_von("c4")] == "B"
    assert R.angegriffen(neu.brett, R.feld_von("f5"), False) and R.angegriffen(neu.brett, R.feld_von("c4"), False)
    assert not R.angegriffen(R.Stellung.aus_fen(fen).brett, R.feld_von("f5"), False)
