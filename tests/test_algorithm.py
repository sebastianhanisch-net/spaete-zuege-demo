"""Anbindung an den Rechenkern und die festen Stellungen."""

import pytest
import schachkern

import spz_algorithm as A
import spz_constants as C


@pytest.mark.parametrize("stellung", list(C.STELLUNGEN))
def test_jede_stellung_ist_spielbar_und_die_varianten_sind_erlaubt(stellung):
    assert A.stand(stellung)["ende"] is None
    for kuerzen in (False, True):
        zuege = ()
        for zug in A.suche(C.STELLUNGEN[stellung][1], A.einstellung(kuerzen), 3)["variante"]:
            assert zug in A.stand(stellung, zuege)["legal"]
            zuege += (zug,)


def test_einstellungswoerter():
    assert A.einstellung(False) == C.BASIS
    assert A.einstellung(True, 4, 0) == C.BASIS + ",lmr,lmr_ab=3,lmr_r=0"
    assert A.einstellung(True, 2, 3) == C.BASIS + ",lmr,lmr_ab=1,lmr_r=3"


def test_protokoll_passt_zur_suche():
    fen = C.STELLUNGEN["kiwipete"][1]
    modus = A.einstellung(True)
    p, e = A.protokoll(fen, modus, 4), A.suche(fen, modus, 4)
    assert (p["wert"], p["knoten"]) == (e["wert"], e["knoten"])
    reihen = A.zugzeilen(fen, p, e["tiefe"], C.AB_STANDARD)
    assert [z["nr"] for z in reihen] == list(range(1, len(reihen) + 1))
    assert reihen[0]["warum"] == "erster Zug" and reihen[0]["kuerzung"] == 0
    assert sum(z["kuerzung"] > 0 for z in reihen) > 0
    for z in reihen:
        erwartet = A.erwartete_kuerzung(z["warum"], z["nr"], e["tiefe"], 0)
        assert z["kuerzung"] == erwartet, (z["nr"], z["zug"], z["warum"])


def test_tiefe_bei_knoten_meldet_matt_und_erreichte_tiefe():
    fen = C.STELLUNGEN["matt"][1]
    ohne = A.tiefe_bei_knoten(fen, A.einstellung(False), 8000)
    mit = A.tiefe_bei_knoten(fen, A.einstellung(True), 8000)
    assert ohne["matt"] == 3 and mit["matt"] is None       # mit Kürzung reichen 8.000 Knoten nicht bis Tiefe 5
    assert A.tiefe_bei_knoten(fen, A.einstellung(True), 50000)["matt"] == 5
    ruhig = A.tiefe_bei_knoten(C.START, A.einstellung(True), 8000)
    assert ruhig["matt"] is None and ruhig["tiefe"] >= 4


def test_zwoelf_stellungen():
    assert len(set(C.ZWOELF)) == 12 and all(schachkern.stand(f)["ende"] is None for f in C.ZWOELF)
