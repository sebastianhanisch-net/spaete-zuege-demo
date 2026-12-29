"""Stellungen, Regler-Grenzen, Presets und Partie-Einstellungen der Demo „Späte Züge“."""

START = "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"

# Die Engine bis zum Stück davor (Ruhesuche, Sortierung, Tabelle, Nullfenster, Null-Zug, volle Bewertung) ohne und mit Kürzung später Züge
BASIS = "qs,order,tt,pvs,asp,nmp,eval=full,ttbits=16"
KUERZUNG = "lmr"

# Schlüssel -> (Anzeigename, FEN)
STELLUNGEN = {
    "start": ("Startstellung", START),
    "matt": ("Matt durch einen stillen Zug", "2Q5/5Np1/5n2/8/3P1N1R/4P3/8/1k1K4 w - - 1 1"),
    "doppel": ("Doppelangriff durch d7–d5", "rnbqkb1r/p1pppp2/1p3n1p/5Q2/2B1P3/1PP5/P2P1PPP/RNB1K1NR b KQkq - 2 1"),
    "kiwipete": ("Volles Mittelspiel („Kiwipete“)", "r3k2r/p1ppqpb1/bn2pnp1/3PN3/1p2P3/2N2Q1p/PPPBBPPP/R3K2R w KQkq - 0 1"),
    "endspiel": ("Turmendspiel mit Bauern", "8/2p5/3p4/KP5r/1R3p1k/8/4P1P1/8 w - - 0 1"),
    "mittelspiel": ("Ruhiges Mittelspiel", "r4rk1/1pp1qppp/p1np1n2/2b1p1B1/2B1P1b1/P1NP1N2/1PP1QPPP/R4RK1 w - - 0 10"),
    "eroeffnung": ("Abtausch in der Eröffnung", "r2qkb1r/ppp2ppp/2n2n2/3pp1B1/2B1P1b1/3P1N2/PPP2PPP/RN1QK2R w KQkq - 0 1"),
}

# Zwölf feste Stellungen für die Knotenzählung: vier bekannte Teststellungen und acht zufällig erspielte Eröffnungen.
ZWOELF = (
    START,
    STELLUNGEN["kiwipete"][1],
    STELLUNGEN["endspiel"][1],
    STELLUNGEN["mittelspiel"][1],
    "rnb1kbn1/pp1ppppr/1q6/7p/2pNP2P/5P2/PPPP2P1/RNBQKB1R w KQq - 3 1",
    "rnbqkbnr/1pppp3/p4p2/5Ppp/2P5/1P6/P2PP1PP/RNBQKBNR w KQkq - 0 1",
    "rnbqkbn1/ppp1p1pr/3p1p2/1P5p/8/P1P2N2/3PPPPP/RNBQKB1R w KQq - 0 1",
    "rn1qkbnr/pb1pppp1/2p4p/7Q/1pP1P2P/N7/PP1P1PP1/R1B1KBNR w KQkq - 2 1",
    "1rbqkbnr/ppp3pp/2n5/3ppp2/7P/1P4P1/P1PPPP1R/RNBQKBN1 w Qk - 1 1",
    "rnb1kbnr/pppp1pp1/4p2p/8/1P1q4/P2P2PN/2P1PP1P/RNBQKB1R w KQkq - 1 1",
    "r1b1kb1r/pppp1pp1/2n4n/4p1qp/1P3N2/2P3P1/P2PPP1P/RNBQKB1R w KQkq - 1 1",
    "rnbqkbnr/1p3pp1/p1ppp2p/7P/6P1/1PP5/P2PPP2/RNBQKBNR w KQkq - 0 1",
)

# Regler. Die Suchtiefe beginnt bei 3, weil vorher nichts gekürzt wird. `ab` ist die Nummer des ersten Zugs, der gekürzt werden darf
# (der Rechenkern zählt die Züge davor: lmr_ab = ab - 1).
TIEFE_MIN, TIEFE_MAX, TIEFE_STANDARD = 3, 6, 5
AB_MIN, AB_MAX, AB_STANDARD = 2, 13, 4
R_WERTE = (0, 1, 2, 3)                    # 0 = Stufenregel
R_NAMEN = {0: "Stufenregel (1, ab Zug 9 meist zwei)", 1: "immer 1 Halbzug", 2: "immer 2 Halbzüge", 3: "immer 3 Halbzüge"}
BUDGETS = (8000, 50000, 200000)           # Knoten je Zug für den Tiefenvergleich in messung/
BUDGETS_LIVE = (8000, 50000)              # dieselbe Frage live an der gewählten Stellung

# ---------- Partien ----------

VOLL = "qs,order,tt,pvs,asp,nmp,lmr,chk,prune,see,eval=full,ttbits=16"     # alle Suchtechniken der Reihe, Bewertung von Hand
DUELLE = (
    {"name": "Volle Engine mit gegen ohne Kürzung", "a": VOLL, "b": VOLL.replace("lmr,", ""), "knoten": 8000},
    {"name": "Engine bis zum Null-Zug mit gegen ohne Kürzung", "a": BASIS + "," + KUERZUNG, "b": BASIS, "knoten": 8000},
)

# ---------- Messreihen über die Regler (Tiefe und Varianten) ----------

REGEL_TIEFE = 5
REGEL_VARIANTEN = (
    ("Stufenregel ab Zug 4 (Vorgabe)", 4, 0),
    ("Stufenregel ab Zug 2", 2, 0),
    ("Stufenregel ab Zug 9", 9, 0),
    ("ab Zug 4, immer 1 Halbzug", 4, 1),
    ("ab Zug 4, immer 2 Halbzüge", 4, 2),
    ("ab Zug 4, immer 3 Halbzüge", 4, 3),
)
SCHWELLE = 50     # Bewertungspunkte (100 = ein Bauer): ab dieser Differenz gilt ein Zug als schlechter oder besser

PRESETS = {
    "Startstellung (Voreinstellung)": {"stellung": "start", "tiefe": 5, "ab": 4, "r": 0},
    "Matt, das spät gefunden wird": {"stellung": "matt", "tiefe": 4, "ab": 4, "r": 0},
    "Dasselbe Matt, eine Tiefe weiter": {"stellung": "matt", "tiefe": 5, "ab": 4, "r": 0},
    "Der beste Zug geht verloren": {"stellung": "doppel", "tiefe": 5, "ab": 4, "r": 0},
    "Eine Tiefe weiter: wiedergefunden": {"stellung": "doppel", "tiefe": 6, "ab": 4, "r": 0},
}
PRESET_HELP = {
    "Startstellung (Voreinstellung)": "Späte stille Züge werden flacher gerechnet, drei davon ein zweites Mal mit voller Tiefe.",
    "Matt, das spät gefunden wird": "Ohne Kürzung sieht die Engine das Matt, mit Kürzung bei Tiefe 4 noch nicht.",
    "Dasselbe Matt, eine Tiefe weiter": "Bei Tiefe 5 findet auch die kürzende Engine das Matt.",
    "Der beste Zug geht verloren": "Mit Kürzung spielt die Engine bei Tiefe 5 einen anderen, schlechter bewerteten Zug.",
    "Eine Tiefe weiter: wiedergefunden": "Bei Tiefe 6 spielt die kürzende Engine denselben Zug wie ohne Kürzung.",
}
