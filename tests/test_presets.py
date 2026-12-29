"""Presets: vollständig, Werte gültig, Voreinstellung = Standardwerte."""

import pytest

import spz_constants as C
import spz_presets as P


def test_jedes_preset_hat_hilfe_und_alle_schluessel():
    assert set(C.PRESETS) == set(C.PRESET_HELP)
    for name, preset in C.PRESETS.items():
        assert set(preset) == set(P.PRESET_KEYS), name
        assert C.PRESET_HELP[name]


def test_preset_werte_liegen_in_den_grenzen():
    for preset in C.PRESETS.values():
        assert preset["stellung"] in C.STELLUNGEN
        assert C.TIEFE_MIN <= preset["tiefe"] <= C.TIEFE_MAX
        assert C.AB_MIN <= preset["ab"] <= C.AB_MAX
        assert preset["r"] in C.R_WERTE


def test_voreinstellung_gleich_standardwerte():
    erstes = next(iter(C.PRESETS.values()))
    assert all(erstes[k] == P.SETTING_SPECS[s].default for k, s in P.PRESET_KEYS.items())


def test_setting_specs_decken_alle_preset_schluessel():
    assert set(P.PRESET_KEYS.values()) == set(P.SETTING_SPECS)


def test_presets_sind_verschieden():
    werte = [tuple(sorted(p.items())) for p in C.PRESETS.values()]
    assert len(set(werte)) == len(werte)


@pytest.mark.parametrize("text, wert", [("3", 3), ("6", 6)])
def test_zahlen_aus_der_adresszeile(text, wert):
    assert P.SETTING_SPECS["tiefe_slider"].caster(text) == wert


def test_unsinn_aus_der_adresszeile_wird_abgelehnt():
    with pytest.raises(ValueError):
        P.SETTING_SPECS["ab_slider"].caster("vielleicht")


def test_regler_grenzen():
    assert P.bounds("tiefe_slider") == (C.TIEFE_MIN, C.TIEFE_MAX)
    assert P.bounds("ab_slider") == (C.AB_MIN, C.AB_MAX)
