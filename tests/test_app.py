"""AppTest: Standard, jedes Preset, jede Stellung, jeder Knopf, Ziehen, Spielende, Permalink."""

import os

import pytest
from streamlit.testing.v1 import AppTest

import spz_constants as C

APP = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app.py")
TIMEOUT = int(os.environ.get("APPTEST_TIMEOUT", "300"))


def _app(**adresse) -> AppTest:
    at = AppTest.from_file(APP, default_timeout=TIMEOUT)
    for k, v in adresse.items():
        at.query_params[k] = v
    at.run()
    assert not at.exception, [str(e.value) for e in at.exception]
    return at


def _zugtabelle(at):
    return next(d.value for d in at.dataframe if "Warum" in d.value.columns)


def test_start_zeigt_gekuerzte_zuege_und_die_nachsuche():
    at = _app()
    assert any("**17** von 20 ersten Zügen" in m.value and "**3** davon" in m.value for m in at.markdown)
    t = _zugtabelle(at)
    assert list(t["Tiefe"])[:10] == ["4 von 4"] * 3 + ["3 von 4"] * 5 + ["2 von 4"] * 2
    assert list(t["Nachsuche"]).count("volle Tiefe") + list(t["Nachsuche"]).count("Tiefe + Fenster") == 3
    assert len(at.metric) == 6


@pytest.mark.parametrize("name", list(C.PRESETS))
def test_jedes_preset_laeuft(name):
    at = _app()
    at.sidebar.button(key=f"preset_{name}").click().run()
    assert not at.exception


@pytest.mark.parametrize("stellung", list(C.STELLUNGEN))
def test_jede_stellung_laeuft(stellung):
    at = _app()
    at.sidebar.selectbox(key="stellung_select").set_value(stellung).run()
    assert not at.exception


def test_regler_an_den_grenzen():
    at = _app(tiefe=str(C.TIEFE_MIN), ab=str(C.AB_MAX), r="3", pos="eroeffnung")
    assert at.sidebar.slider(key="tiefe_slider").value == C.TIEFE_MIN
    assert len(_app(tiefe=str(C.TIEFE_MAX), ab=str(C.AB_MIN), r="1", pos="kiwipete").metric) == 6


def test_kuerzung_erst_ab_einem_spaeten_zug_laesst_fast_alles_voll():
    at = _app(ab=str(C.AB_MAX))
    t = _zugtabelle(at)
    assert list(t["Tiefe"])[:12] == ["4 von 4"] * 12 and t["Tiefe"].iloc[12] == "2 von 4"


def test_jeder_knopf_im_hauptbereich_laeuft():
    anzahl = len(_app().main.button)
    for i in range(anzahl):
        at = _app()
        if at.main.button[i].disabled:
            continue
        at.main.button[i].click().run()
        assert not at.exception


def test_brett_kann_auf_die_engine_ohne_kuerzung_wechseln():
    at = _app(pos="doppel", tiefe="5")
    assert any("würde spielen" in m.value and "e7–e6" in m.value for m in at.markdown)
    at.radio(key="spz_zeigt").set_value(False).run()
    assert any("würde spielen" in m.value and "d7–d5" in m.value for m in at.markdown)


def test_engine_zieht_und_zurueck():
    at = _app()
    at.button(key="spz_engine").click().run()
    assert any("Gespielt:" in c.value for c in at.caption)
    at.button(key="spz_zurueck").click().run()
    assert not any("Gespielt:" in c.value for c in at.caption)


def test_bis_zum_matt_spielen():
    at = _app(pos="matt", tiefe="3")
    at.radio(key="spz_zeigt").set_value(False).run()
    for _ in range(3):
        at.button(key="spz_engine").click().run()
    assert not at.exception and any("Schachmatt" in i.value for i in at.info) and not at.metric
    at.button(key="spz_vorn").click().run()
    assert at.metric


def test_matt_preset_warnt_und_eine_tiefe_weiter_nicht():
    at = _app()
    at.sidebar.button(key="preset_Matt, das spät gefunden wird").click().run()
    assert any("sieht die Suche ohne Kürzung schon das Matt (Th4–h2)" in w.value for w in at.warning)
    at.sidebar.button(key="preset_Dasselbe Matt, eine Tiefe weiter").click().run()
    assert not any("Matt" in w.value for w in at.warning)


def test_verlust_preset_warnt_und_eine_tiefe_weiter_findet_sie_wieder():
    at = _app()
    at.sidebar.button(key="preset_Der beste Zug geht verloren").click().run()
    assert any("d7–d5" in w.value and "e7–e6" in w.value for w in at.warning)
    at.sidebar.button(key="preset_Eine Tiefe weiter: wiedergefunden").click().run()
    assert not at.warning
    assert any("Gleicher Zug (d7–d5)" in s.value for s in at.success)


def test_permalink_begrenzt_und_uebergeht_unsinn():
    at = _app(tiefe="99", pos="gibtsnicht", ab="vielleicht", r="9")
    assert at.sidebar.slider(key="tiefe_slider").value == C.TIEFE_MAX
    assert at.sidebar.selectbox(key="stellung_select").value == "start"
    assert at.sidebar.slider(key="ab_slider").value == C.AB_STANDARD
    assert at.sidebar.selectbox(key="r_select").value == 0
