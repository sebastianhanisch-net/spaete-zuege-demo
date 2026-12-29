"""Jede Zahl aus README, App und Preset-Hilfen wird hier geprüft.

Schnelle Teile werden neu gerechnet (Knoten bis Tiefe 6, ein Teil der Stellungen der Tiefen- und Regelreihen, ein Teil der Partien); die
teuren Reihen stehen als Dateien in messung/ und werden gegen die README gehalten."""

from pathlib import Path

import pytest
import schachkern

import spz_algorithm as A
import spz_constants as C
import spz_evaluation as E
from tools import messen

README = (Path(__file__).resolve().parent.parent / "README.md").read_text(encoding="utf-8")


def _punkte(n):
    return f"{n:,}".replace(",", ".")


# ---------- Knoten bis zu fester Tiefe ----------


def test_kosten_bis_tiefe_6_werden_neu_gerechnet():
    gespeichert = E.lade("kosten.json")
    assert [z["tiefe"] for z in gespeichert] == list(messen.KOSTEN_TIEFEN)
    for zeile in gespeichert:
        if zeile["tiefe"] <= 6:                                   # Tiefe 7 dauert zu lange für jeden Testlauf
            assert messen.kosten_zeile(zeile["tiefe"]) == zeile


def test_kosten_stehen_in_der_readme():
    zeilen = E.lade("kosten.json")
    for z in zeilen:
        zeile = (f"| {z['tiefe']} | {_punkte(z['ohne'])} | {_punkte(z['mit'])} | {E.komma(E.faktor(z), 2)} | {E.komma(z['faktor_median'], 2)} | "
                 f"{z['gleich']} von 12 | {E.anteil(z['nach'], z['gekuerzt'])} |")
        assert zeile in README, zeile
    assert [z["gleich"] for z in zeilen] == [8, 9, 8, 11, 10]
    assert sum(z["gleich"] for z in zeilen) == 46 and "46 von 60" in README
    faktoren = [E.faktor(z) for z in zeilen]
    assert faktoren == sorted(faktoren)                       # „mit jeder Tiefe mehr“


# ---------- Tiefe bei gleicher Knotenzahl ----------


def test_tiefen_stehen_in_der_readme_und_passen_zur_datei():
    zeilen = E.lade("tiefe.json")
    assert [z["knoten"] for z in zeilen] == list(C.BUDGETS)
    for z in (E.tiefe_zusammen(x) for x in zeilen):
        assert z["stellungen"] == 200
        zeile = (f"| {_punkte(z['knoten'])} | {E.komma(z['ohne'], 2)} | {E.komma(z['mit'], 2)} | {z['tiefer']} | {z['gleich']} | {z['flacher']} |")
        assert zeile in README, zeile


@pytest.mark.parametrize("nummer", range(3))
def test_ein_teil_der_tiefen_wird_neu_gerechnet(nummer):
    zeile = E.lade("tiefe.json")[nummer]
    anzahl = 20 if zeile["knoten"] <= 50000 else 6
    ohne, mit = messen.tiefen(messen.stellungen()[:anzahl], zeile["knoten"])
    assert (ohne, mit) == (zeile["ohne"][:anzahl], zeile["mit"][:anzahl])


# ---------- Regeln ----------


def test_regeln_stehen_in_der_readme():
    gespeichert = E.lade("regeln.json")
    assert [z["name"] for z in gespeichert] == ["ohne Kürzung", *[n for n, _, _ in C.REGEL_VARIANTEN]]
    zeilen = E.regel_zusammen(gespeichert, C.SCHWELLE)
    ohne = zeilen[0]["knoten"]
    for z in zeilen:
        assert z["stellungen"] == 200
        zeile = f"| {z['name']} | {E.anteil(z['knoten'], ohne)} | {z['gleich']} | {z['schlechter']} | {z['besser']} |"
        assert zeile in README, zeile
    vorgabe = zeilen[1]
    assert (vorgabe["gleich"], vorgabe["schlechter"], vorgabe["besser"]) == (135, 2, 0)
    assert E.anteil(vorgabe["knoten"], ohne) == "27,8 %"
    assert E.anteil(vorgabe["nach"], vorgabe["gekuerzt"]) == "1,3 %" and "1,3 %" in README


def test_ein_teil_der_regeln_wird_neu_gerechnet():
    gespeichert = E.lade("regeln.json")
    neu = messen.regel_daten(messen.stellungen()[:12], C.REGEL_VARIANTEN[:2])
    for i, zeile in enumerate(neu):
        for feld in ("knoten", "zug", "diff"):
            assert zeile[feld] == gespeichert[i][feld][:12], (zeile["name"], feld)


# ---------- Partien ----------


def test_partien_passen_zu_den_einstellungen_und_zur_readme():
    duelle = E.lade("partien.json")
    assert [{k: d[k] for k in ("name", "a", "b", "knoten")} for d in duelle] == list(C.DUELLE)
    for d in duelle:
        assert len(d["paare"]) == 200
        b = E.bilanz(d["paare"])
        name = "volle Engine" if d["name"].startswith("Volle") else "bis Null-Zug"
        zeile = (f"| {name} | {_punkte(d['knoten'])} | {b['siege']} / {b['remis']} / {b['niederlagen']} | {b['elo']:+.0f} "
                 f"({b['von']:+.0f} bis {b['bis']:+.0f}) |")
        assert zeile in README, zeile


@pytest.mark.parametrize("nummer", range(len(C.DUELLE)))
def test_ein_teil_der_partien_liefert_beim_neuen_spielen_dasselbe(nummer):
    d = E.lade("partien.json")[nummer]
    anzahl = 2 if d["knoten"] > 10000 else 6
    assert messen.partien(d, messen.zugfolgen()[:anzahl], 4) == d["paare"][:anzahl]


# ---------- Stellungen, Presets, Aussagen ----------


def test_die_liste_von_hand_in_der_readme():
    fen = C.START
    p = A.protokoll(fen, A.einstellung(True), 5)
    reihen = A.zugzeilen(fen, p, 5, C.AB_STANDARD)
    assert [z["erst"] for z in reihen[:10]] == [4, 4, 4, 3, 3, 3, 3, 3, 2, 2]
    assert not any(z["neu_voll"] for z in reihen[:3])
    for z in reihen[:10]:
        assert f"| {z['nr']} | {z['erst']} |" in README
    assert sum(z["kuerzung"] > 0 for z in reihen) == 17 and len(reihen) == 20
    assert sum(z["neu_voll"] for z in reihen) == 3


def _zug(preset):
    p = C.PRESETS[preset]
    fen = C.STELLUNGEN[p["stellung"]][1]
    return (A.suche(fen, A.einstellung(False), p["tiefe"]), A.suche(fen, A.einstellung(True, p["ab"], p["r"]), p["tiefe"]))


def test_die_presets_zeigen_was_ihre_hilfe_sagt():
    ohne, mit = _zug("Matt, das spät gefunden wird")
    assert ohne["wert"] > 29000 and mit["wert"] < 29000 and ohne["tiefe"] == 4
    ohne, mit = _zug("Dasselbe Matt, eine Tiefe weiter")
    assert ohne["wert"] > 29000 and mit["wert"] > 29000 and ohne["zug"] == mit["zug"] == "h4h2"
    ohne, mit = _zug("Der beste Zug geht verloren")
    assert (ohne["zug"], ohne["wert"], mit["zug"], mit["wert"]) == ("d7d5", 183, "e7e6", -82)
    assert (A.suche(C.STELLUNGEN["doppel"][1], A.einstellung(False), 4)["zug"], A.suche(C.STELLUNGEN["doppel"][1], A.einstellung(True), 4)["zug"]) == ("d7d5", "e7e6")
    ohne, mit = _zug("Eine Tiefe weiter: wiedergefunden")
    assert ohne["zug"] == mit["zug"] == "d7d5"


def test_der_verlorene_zug_ist_auch_tiefer_besser():
    """Ohne Kürzung mit einem Halbzug mehr (volles Fenster je erstem Zug) ist d7–d5 deutlich mehr wert als e7–e6."""
    werte = {z: w for z, w, _, _ in schachkern.wurzelzuege(C.STELLUNGEN["doppel"][1], A.einstellung(False), 6)}
    assert werte["d7d5"] - werte["e7e6"] >= 200
    assert max(werte, key=werte.get) == "d7d5"


def test_matt_preset_bei_gleicher_knotenzahl():
    fen = C.STELLUNGEN["matt"][1]
    assert A.tiefe_bei_knoten(fen, A.einstellung(False), 8000)["matt"] == 3
    mit = A.tiefe_bei_knoten(fen, A.einstellung(True), 8000)
    assert mit["matt"] is None and mit["tiefe"] == 4
    assert A.tiefe_bei_knoten(fen, A.einstellung(True), 50000)["matt"] == 5
    assert "8.000 Knoten" in README
