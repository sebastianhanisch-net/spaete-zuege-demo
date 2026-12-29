"""Der PDF-Bericht entsteht mit der Zugtabelle einer echten Suche."""

from fpdf import FPDF

import spz_algorithm as A
import spz_constants as C
from schach_brett import notation
from schach_pdf import bericht, klartext


def test_bericht_mit_zugtabelle():
    fen = C.STELLUNGEN["kiwipete"][1]
    modus = A.einstellung(True)
    reihen = A.zugzeilen(fen, A.protokoll(fen, modus, 3), 3, C.AB_STANDARD)
    tabelle = [[str(z["nr"]), notation(fen, z["zug"]), f"{z['erst']} von {z['voll']}", A.nachsuche_text(z), z["warum"], str(z["knoten"])]
               for z in reihen]
    daten = bericht("Späte Züge", fen, ["Zeile mit Umlaut: Züge – gekürzt"], ["Nr.", "Zug", "Tiefe", "Nachsuche", "Warum", "Knoten"], tabelle)
    assert daten.startswith(b"%PDF") and len(daten) > 2000
    pdf = FPDF()
    pdf.set_font("Helvetica", "", 9)
    breite = 186 / 6
    for reihe in tabelle:
        for eintrag in reihe:
            assert pdf.get_string_width(klartext(eintrag)) < breite, eintrag          # passt in die Zelle
    for eintrag in ("volle Tiefe", "Tiefe + Fenster", "Schlag, Umwandlung", "unter den ersten 12"):   # längste Einträge der Spalten
        assert pdf.get_string_width(eintrag) < breite, eintrag
