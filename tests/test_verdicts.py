"""Jeder Zweig der Verdikte mit Werten von Hand; die Elo-Rechnung an einfachen Fällen."""

import pytest

import spz_algorithm as A
import spz_evaluation as E


def test_matt_nur_ohne_kuerzung():
    art, text = E.verdikt("Th4–h2", 29997, "Dc8–h8", 2112, 1000, 300, 4)
    assert art == "warning" and "schon das Matt (Th4–h2)" in text and "Dc8–h8 (+21,1)" in text


def test_anderer_zug_mit_anderem_wert():
    art, text = E.verdikt("d7–d5", 183, "e7–e6", -82, 21375, 7445, 5)
    assert art == "warning" and "d7–d5 (+1,8)" in text and "e7–e6 (-0,8)" in text and "welcher wirklich besser ist" in text


def test_anderer_zug_mit_aehnlichem_wert():
    art, text = E.verdikt("a", 100, "b", 120, 500, 300, 4)
    assert art == "info" and "ähnlich" in text


def test_gleicher_zug_mit_weniger_knoten():
    art, text = E.verdikt("a", 0, "a", 0, 3000, 1000, 5)
    assert art == "success" and "3,0-mal weniger Knoten" in text and "1.000 statt 3.000" in text


def test_gleicher_zug_ohne_ersparnis():
    art, text = E.verdikt("a", 0, "a", 0, 1000, 1000, 3)
    assert art == "info" and "spart die Kürzung bei Tiefe 3 nichts" in text


def test_tiefe_eintrag_mit_und_ohne_matt():
    assert E.tiefe_eintrag({"tiefe": 6, "matt": None}) == "6"
    assert E.tiefe_eintrag({"tiefe": 5, "matt": 3}) == "Matt ab Tiefe 3"


def test_tiefe_zusammen():
    z = E.tiefe_zusammen({"knoten": 8, "ohne": [4, 5, 5], "mit": [6, 5, 4]})
    assert (z["stellungen"], z["tiefer"], z["gleich"], z["flacher"]) == (3, 1, 1, 1)
    assert z["ohne"] == pytest.approx(14 / 3) and z["mit"] == 5
    art, text = E.verdikt_tiefe([{"knoten": 8000, "ohne": [3, 3], "mit": [5, 4]}])
    assert art == "success" and "1,50 Halbzüge bei 8.000 Knoten" in text


def test_kosten_verdikt():
    zeilen = [{"tiefe": 3, "ohne": 300, "mit": 200, "gleich": 8, "stellungen": 12},
              {"tiefe": 4, "ohne": 900, "mit": 300, "gleich": 9, "stellungen": 12}]
    art, text = E.verdikt_kosten(zeilen)
    assert art == "info" and "1,50-mal" in text and "3,00-mal" in text and "17 von 24" in text


def test_regel_zusammen_zaehlt_gleich_schlechter_und_besser():
    ohne = {"name": "ohne", "ab": None, "r": None, "tiefe": 5, "knoten": [10, 10, 10], "zug": ["a", "b", "c"], "diff": [0, 0, 0],
            "gekuerzt": 0, "nach": 0}
    mit = {**ohne, "name": "mit", "ab": 4, "r": 0, "knoten": [5, 5, 5], "zug": ["a", "x", "y"], "diff": [0, 60, -55]}
    z = E.regel_zusammen([ohne, mit])
    assert (z[1]["gleich"], z[1]["schlechter"], z[1]["besser"], z[1]["knoten"], z[1]["stellungen"]) == (1, 1, 1, 15, 3)
    art, text = E.verdikt_regeln(z)
    assert art == "info" and "in 1 Stellungen denselben Zug" in text and "50,0 % der Knoten" in text


def test_anteil():
    assert E.anteil(7, 1000) == "0,7 %" and E.anteil(0, 0) == "–"


def test_bilanz_zaehlt_partien():
    b = E.bilanz(["22", "11", "00", "21"])
    assert (b["partien"], b["siege"], b["remis"], b["niederlagen"]) == (8, 3, 3, 2)
    assert b["von"] < b["elo"] < b["bis"]


def test_bilanz_ausgeglichen_ist_null():
    assert E.bilanz(["20", "02", "11"])["elo"] == pytest.approx(0)


def test_verdikt_partien_unterscheidet_die_faelle():
    gewinnt = {"name": "Volle Engine x", "knoten": 8000, "paare": ["21", "22", "12", "22"]}
    unklar = {"name": "Engine bis zum Null-Zug x", "knoten": 8000, "paare": ["20", "02", "11", "11"]}
    assert E.verdikt_partien([gewinnt])[0] == "success"
    art, text = E.verdikt_partien([gewinnt, unklar])
    assert art == "info" and "kein Vorsprung belegt" in text


@pytest.mark.parametrize("nr, ruhig, grund, tiefe, ab, schach, gibt, erwartet", [
    (1, True, "tabelle", 5, 4, False, False, "erster Zug"),
    (5, True, "erzeugung", 2, 4, False, False, "Tiefe unter 3"),
    (3, True, "erzeugung", 5, 4, False, False, "unter den ersten 3"),
    (4, False, "schlagzug", 5, 4, False, False, "Schlag, Umwandlung"),
    (4, True, "erzeugung", 5, 4, True, False, "im Schach"),
    (4, True, "erzeugung", 5, 4, False, True, "gibt Schach"),
    (4, True, "killer", 5, 4, False, False, "Killerzug"),
    (4, True, "history", 5, 4, False, False, "spät und still"),
])
def test_begruendung_je_zug(nr, ruhig, grund, tiefe, ab, schach, gibt, erwartet):
    assert A.warum(nr, ruhig, grund, tiefe, ab, schach, gibt) == erwartet


def test_erwartete_kuerzung_folgt_der_stufenregel():
    assert [A.erwartete_kuerzung("spät und still", nr, 5, 0) for nr in (4, 8, 9, 30)] == [1, 1, 2, 2]
    assert A.erwartete_kuerzung("spät und still", 20, 8, 0) == 3           # ab Tiefe 8 und Zug 17
    assert A.erwartete_kuerzung("spät und still", 20, 3, 3) == 1           # nie unter einen Halbzug nach dem Zug
    assert A.erwartete_kuerzung("erster Zug", 1, 5, 0) == 0


def test_nachsuche_text():
    assert A.nachsuche_text({"neu_voll": False, "neu_fenster": False}) == "–"
    assert A.nachsuche_text({"neu_voll": True, "neu_fenster": False}) == "volle Tiefe"
    assert A.nachsuche_text({"neu_voll": True, "neu_fenster": True}) == "Tiefe + Fenster"
    assert A.nachsuche_text({"neu_voll": False, "neu_fenster": True}) == "Fenster"
