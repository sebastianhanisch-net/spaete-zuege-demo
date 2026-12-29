"""Späte Züge: wie viel tiefer kommt man, wenn man sie kürzer rechnet? - interaktive Konzepte-Demo
Sebastian Hanisch - Operations Research und Machine Learning

Dieselbe Schachsuche mit und ohne Kürzung später Züge (Late Move Reductions): welche Züge flacher gerechnet und welche nachgesucht werden,
wie viel tiefer man bei gleicher Knotenzahl kommt, was dabei verloren gehen kann und was es im Spiel bringt. Rechenkern: `schachkern` (Rust).

Lauffähig mit: streamlit run app.py
"""
# ruff: noqa: E402  (die Hilfsimporte stehen absichtlich hinter dem ersten Aufruf von modul_frisch)

import streamlit as st

import modul_frisch

modul_frisch.aktualisieren(__file__)      # vor den Hilfsimporten: nach einem Update neu laden, bevor einzelne Namen importiert werden

import spz_algorithm as A
import spz_constants as C
import spz_evaluation as E
from schach_brett import am_zug, brett, notation, variante_text
from schach_pdf import bericht
from schach_wert import wert_text, zahl
from spz_layout import dunkles_design, kopf_css
from spz_presets import bounds, init_session_state_defaults, load_permalink_settings, sidebar_presets, sync_query_params
from spz_visualization import knoten_je_tiefe

modul_frisch.aktualisieren(__file__)      # zweiter Aufruf: Stand der eben erst geladenen Hilfsmodule merken

st.set_page_config(page_title="Späte Züge – Sebastian Hanisch", layout="wide")


@st.cache_data(show_spinner="Suche …", max_entries=300)
def _suche(start_fen, modus, tiefe, zuege):
    return A.suche(start_fen, modus, tiefe, 0, zuege)


@st.cache_data(show_spinner="Protokoll der ersten Züge …", max_entries=300)
def _protokoll(start_fen, modus, tiefe, zuege):
    return A.protokoll(start_fen, modus, tiefe, zuege)


@st.cache_data(show_spinner="Vertiefe bis zur Knotenzahl …", max_entries=300)
def _bei_knoten(start_fen, modus, knoten, zuege):
    return A.tiefe_bei_knoten(start_fen, modus, knoten, zuege)


# Fester Kopf: nur der Titel bleibt beim Scrollen oben (Stylesheet in spz_layout.py).
st.html(kopf_css(dunkles_design()))
with st.container(key="kopf"):
    st.title("✂️ Späte Züge: kürzer rechnen, tiefer kommen")
st.markdown(
    """
Eine einfache Schachsuche rechnet jeden Zug gleich tief, obwohl nach dem **Sortieren** die aussichtsreichen Züge vorne stehen sollen. Die **Kürzung später Züge**
(Fachwort: *Late Move Reductions*) rechnet die hinteren **stillen Züge** (die nichts schlagen) zuerst **flacher** und holt die volle Tiefe nur nach,
wenn einer dabei überrascht. **Wie viel tiefer kommt man damit, und was geht verloren?** Weiter unten: drei Experimente,
**🚧 Wann das schiefgeht** und die **📐 Mathematische Formulierung**.
"""
)

with st.expander("So funktioniert die Kürzung", expanded=True):
    st.markdown(
        """
1. Die Züge einer Stellung werden **sortiert**: zuerst der beste Zug aus dem letzten Durchgang, dann Schlagzüge, dann Züge, die sich früher bewährt haben.
2. Die **ersten Züge** (hier einstellbar) werden mit voller Tiefe gerechnet.
3. Spätere **stille Züge** werden zuerst **flacher** gerechnet, und nur mit der knappen Frage: „Ist dieser Zug besser als das Beste bisher?“
4. Sagt die flache Rechnung **ja**, wird derselbe Zug **noch einmal mit voller Tiefe** gerechnet (Nachsuche).
5. **Nicht gekürzt** werden Schlagzüge, Umwandlungen, Schachgebote, Züge aus dem Schach heraus, „Killerzüge“ (stille Züge, die auf derselben
   Ebene gerade gut waren) und Knoten mit weniger als 3 Halbzügen Resttiefe.
        """
    )

st.caption("🔗 Die Adresszeile oben spiegelt Stellung, Tiefe und Regel wider – einfach kopieren, um ein Szenario zu teilen.")

load_permalink_settings()
init_session_state_defaults()

with st.sidebar:
    sidebar_presets()  # Schnellstart oben, das aktive Preset ist hervorgehoben
    st.header("⚙️ Einstellungen")
    stellung = st.selectbox("Stellung", list(C.STELLUNGEN), format_func=lambda k: C.STELLUNGEN[k][0], key="stellung_select")
    tiefe = st.slider("Suchtiefe (Halbzüge)", *bounds("tiefe_slider"), key="tiefe_slider",
                      help="So viele Züge hintereinander rechnet die Suche voraus. Ein Halbzug ist ein Zug einer Seite.")
    ab = st.slider("Kürzen ab Zug Nr.", *bounds("ab_slider"), key="ab_slider",
                   help="Die Züge davor (in der Reihenfolge der Sortierung) werden immer voll gerechnet.")
    r = st.selectbox("Um wie viel kürzen?", list(C.R_WERTE), format_func=C.R_NAMEN.get, key="r_select",
                     help="Stufenregel: ein Halbzug weniger, ab Zug 9 zwei (ab 4 Halbzügen Resttiefe; ab 8 Halbzügen Resttiefe ab Zug 17 drei). "
                          "Die Zahl ist die Zahl der weggelassenen Halbzüge.")

sync_query_params({"stellung_select": stellung, "tiefe_slider": int(tiefe), "ab_slider": int(ab), "r_select": int(r)})
tiefe, ab, r = int(tiefe), int(ab), int(r)

if st.session_state.get("spz_fuer") != stellung:
    st.session_state["spz_fuer"] = stellung
    st.session_state["spz_zuege"] = []
zuege = tuple(st.session_state.setdefault("spz_zuege", []))

stand = A.stand(stellung, zuege)
fen = stand["fen"]
legal = stand["legal"]
ende = stand["ende"]
MODI = {False: A.einstellung(False), True: A.einstellung(True, ab, r)}
ergebnisse = None if ende else {k: _suche(C.STELLUNGEN[stellung][1], MODI[k], tiefe, zuege) for k in (False, True)}
TITEL = {False: "Ohne Kürzung", True: "Mit Kürzung"}


def _ziehen(zug):
    st.session_state["spz_zuege"] = [*st.session_state["spz_zuege"], zug]


def _zurueck(alle):
    st.session_state["spz_zuege"] = [] if alle else st.session_state["spz_zuege"][:-1]


# --- Brett ---------------------------------------------------------------------------------------------------------------------------------

st.markdown("## ♞ Brett")
links, rechts = st.columns([3, 2])
with links:
    zeigt = st.radio("Brett zeigt die Engine", (True, False), format_func=lambda k: TITEL[k].lower(), horizontal=True, key="spz_zeigt",
                     help="Bestimmt, wessen erwartete Zugfolge die Pfeile zeigen und wessen Zug „Engine zieht“ ausführt.")
    variante = ergebnisse[zeigt]["variante"] if ergebnisse else []
    st.plotly_chart(brett(fen, letzter=zuege[-1] if zuege else None, pfeile=tuple(variante[:4])), width="stretch", key="spz_brett",
                    config={"displayModeBar": False})
    st.caption(f"Pfeile: die ersten Züge der Zugfolge, die die Engine **{TITEL[zeigt].lower()}** für beide Seiten erwartet.")
with rechts:
    st.markdown(f"**Am Zug:** {am_zug(fen)}" + (" · **Schach!**" if stand["schach"] else ""))
    if ende:
        st.info({
            "matt": "**Schachmatt.**",
            "patt": "**Patt** – remis.",
            "50": "**50-Züge-Regel** – remis.",
            "dreifach": "**Dreimal dieselbe Stellung** – remis.",
            "material": "**Zu wenig Material** – remis.",
        }[ende])
    else:
        zug = ergebnisse[zeigt]["zug"]
        st.markdown(f"**Die Engine würde spielen:** {notation(fen, zug)}")
        st.button("Engine zieht diesen Zug", on_click=_ziehen, args=(zug,), width="stretch", key="spz_engine", type="primary")
        eigener = st.selectbox("Oder selbst ziehen", sorted(legal), format_func=lambda z: notation(fen, z), key=f"spz_zugwahl_{stellung}_{len(zuege)}")
        st.button("Ziehen", on_click=_ziehen, args=(eigener,), width="stretch", key="spz_ziehen")
    b1, b2 = st.columns(2)
    b1.button("Zug zurück", on_click=_zurueck, args=(False,), disabled=not zuege, width="stretch", key="spz_zurueck")
    b2.button("Von vorn", on_click=_zurueck, args=(True,), disabled=not zuege, width="stretch", key="spz_vorn")
    if zuege:
        st.caption("Gespielt: " + " · ".join(variante_text(C.STELLUNGEN[stellung][1], list(zuege))))

# --- Ergebnis ------------------------------------------------------------------------------------------------------------------------------

st.markdown(f"## 🎯 Ohne und mit Kürzung bei Tiefe {tiefe}")
if ende:
    st.info("Die Partie ist zu Ende; „Zug zurück“ oder „Von vorn“ setzt die Suche fort.")
else:
    for spalte, k in zip(st.columns(2), (False, True)):
        with spalte:
            e = ergebnisse[k]
            st.markdown(f"**{TITEL[k]}**")
            st.metric("Bester Zug", notation(fen, e["zug"]))
            st.metric("Erwarteter Wert", wert_text(e["wert"]))
            st.metric("Angesehene Knoten", zahl(e["knoten"]))
    st.caption("Wert in Bauern, aus Sicht der Seite am Zug. Ein Knoten ist eine angesehene Stellung. Findet die Suche ein Matt, hört sie auf, "
               "sobald sie es sicher hat.")

    # ----- je erster Zug -----
    e_mit = ergebnisse[True]
    letzte = e_mit["tiefe"]
    prot = _protokoll(C.STELLUNGEN[stellung][1], MODI[True], tiefe, zuege)
    reihen = A.zugzeilen(fen, prot, letzte, ab)
    gekuerzt = [z for z in reihen if z["kuerzung"] > 0]
    nach = [z for z in gekuerzt if z["neu_voll"]]
    st.markdown("### 📋 Jeder erste Zug: was wird gekürzt?")
    st.markdown(f"**{len(gekuerzt)}** von {len(reihen)} ersten Zügen werden zuerst flacher gerechnet, **{len(nach)}** davon noch einmal mit "
                "voller Tiefe (Protokoll des letzten Durchgangs" + (f", Tiefe {letzte}" if letzte != tiefe else "") + ").")

    def _tiefe_zelle(z):
        if z["erst"] is None:
            return "–"
        return f"{z['erst']} von {z['voll']}"

    st.dataframe(
        [{"Nr.": z["nr"], "Zug": notation(fen, z["zug"]), "Tiefe": _tiefe_zelle(z), "Nachsuche": A.nachsuche_text(z), "Warum": z["warum"],
          "Knoten": zahl(z["knoten"])} for z in reihen],
        hide_index=True, width="stretch",
    )
    st.caption("„Tiefe“: Halbzüge, mit denen die Stellung nach dem Zug zuerst gerechnet wurde, von der vollen Zahl. „Nachsuche“: „volle Tiefe“, "
               "weil die flache Rechnung den Zug besser als das Beste bisher fand; „Fenster“, noch einmal ohne die knappe Frage, um den genauen Wert "
               "zu bekommen; „Tiefe + Fenster“, beides. „Warum“: welche Regel den Zug voll lässt oder kürzt.")

    # ----- Tiefe für Tiefe -----
    st.markdown("### 🪜 Tiefe für Tiefe")
    verlauf = {k: {v[0]: v for v in ergebnisse[k]["verlauf"]} for k in (False, True)}
    letzter = {k: ergebnisse[k]["verlauf"][-1] for k in (False, True)}
    st.dataframe(
        [{"Tiefe": t,
          "Ohne": notation(fen, verlauf[False].get(t, letzter[False])[1]), "Wert ohne": wert_text(verlauf[False].get(t, letzter[False])[2]),
          "Mit": notation(fen, verlauf[True].get(t, letzter[True])[1]), "Wert mit": wert_text(verlauf[True].get(t, letzter[True])[2])}
         for t in range(1, tiefe + 1)],
        hide_index=True, width="stretch",
    )
    st.caption("„Ohne“ und „Mit“: der jeweils beste Zug ohne und mit Kürzung. Bis Tiefe 2 wird nichts gekürzt. Hat die Suche ein Matt sicher, "
               "gilt ihr letzter Stand auch für die tieferen Zeilen.")

    # ----- gleiche Knotenzahl -----
    st.markdown("### 📏 Wie tief bei gleicher Knotenzahl?")
    tabelle_knoten = [
        {"Knoten je Zug": zahl(k), "Ohne Kürzung": E.tiefe_eintrag(_bei_knoten(C.STELLUNGEN[stellung][1], MODI[False], k, zuege)),
         "Mit Kürzung": E.tiefe_eintrag(_bei_knoten(C.STELLUNGEN[stellung][1], MODI[True], k, zuege))}
        for k in C.BUDGETS_LIVE
    ]
    st.dataframe(tabelle_knoten, hide_index=True, width="stretch")
    st.caption("Die Suche vertieft Halbzug für Halbzug, bis die Knoten verbraucht sind; gezählt wird die letzte abgeschlossene Tiefe.")

    zeilen = [f"Stellung: {C.STELLUNGEN[stellung][0]}", f"FEN: {fen}", f"Tiefe: {tiefe}", f"Kürzen ab Zug Nr. {ab}, {C.R_NAMEN[r]}"]
    for k in (False, True):
        e = ergebnisse[k]
        zeilen.append(f"{TITEL[k]}: {notation(fen, e['zug'])}, Wert {wert_text(e['wert'])}, {zahl(e['knoten'])} Knoten, "
                      f"Zugfolge {' '.join(variante_text(fen, e['variante']))}")
    st.download_button(
        "📄 Vergleich als PDF",
        data=lambda: bericht("Späte Züge", fen, zeilen, ["Nr.", "Zug", "Tiefe", "Nachsuche", "Warum", "Knoten"],
                             [[str(z["nr"]), notation(fen, z["zug"]), _tiefe_zelle(z), A.nachsuche_text(z), z["warum"], zahl(z["knoten"])]
                              for z in reihen]),
        file_name="spaete-zuege.pdf", mime="application/pdf", key="spz_pdf",
    )

# --- Kernfrage -----------------------------------------------------------------------------------------------------------------------------

st.markdown("## ❓ Kernfrage: Wie viel tiefer, und was geht verloren?")
if ende:
    st.info("Am Ende einer Partie gibt es nichts zu wählen.")
else:
    o, m = ergebnisse[False], ergebnisse[True]
    art, text = E.verdikt(notation(fen, o["zug"]), o["wert"], notation(fen, m["zug"]), m["wert"], o["knoten"], m["knoten"], tiefe, C.SCHWELLE)
    getattr(st, art)(text)

st.markdown("---")

# --- Experimente ---------------------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Experiment: Wie viel tiefer kommt man bei gleicher Knotenzahl?")
tiefen = E.lade("tiefe.json")
st.caption(f"{len(tiefen[0]['ohne'])} Stellungen nach je sechs zufälligen, ungefähr ausgeglichenen Eröffnungszügen, Vorgabe der Regel; vorab "
           "gerechnet (tools/messen.py).")
st.dataframe(
    [{"Knoten je Zug": zahl(z["knoten"]), "Ohne": E.komma(z["ohne"], 2), "Mit": E.komma(z["mit"], 2), "Tiefer": z["tiefer"],
      "Gleich": z["gleich"], "Flacher": z["flacher"]} for z in (E.tiefe_zusammen(x) for x in tiefen)],
    hide_index=True, width="stretch",
)
st.caption("„Ohne“ und „Mit“: erreichte Tiefe im Mittel, ohne und mit Kürzung. „Tiefer“, „Gleich“, „Flacher“: in wie vielen Stellungen die Suche "
           "mit Kürzung eine größere, gleiche oder kleinere Tiefe erreicht.")
art, text = E.verdikt_tiefe(tiefen)
getattr(st, art)(text)

kosten = E.lade("kosten.json")
st.markdown("**Umgekehrt: Knoten bis zu fester Tiefe**")
st.plotly_chart(knoten_je_tiefe(kosten), width="stretch", key="spz_kosten", config={"displayModeBar": False})
st.dataframe(
    [{"Tiefe": z["tiefe"], "Ohne": zahl(z["ohne"]), "Mit": zahl(z["mit"]), "Faktor": E.komma(E.faktor(z), 2),
      "Gleicher Zug": f"{z['gleich']} von {z['stellungen']}", "Nachsuche": E.anteil(z["nach"], z["gekuerzt"])} for z in kosten],
    hide_index=True, width="stretch",
)
st.caption("Knoten über zwölf feste Stellungen zusammengezählt, mit allen flacheren Tiefen davor. „Faktor“: ohne geteilt durch mit. "
           "„Nachsuche“: Anteil der flach gerechneten Züge (in der ganzen Suche), die ein zweites Mal mit voller Tiefe gerechnet wurden.")
art, text = E.verdikt_kosten(kosten)
getattr(st, art)(text)

st.subheader("🔬 Experiment: Ab welchem Zug und um wie viel?")
regeln = E.regel_zusammen(E.lade("regeln.json"), C.SCHWELLE)
st.caption(f"{regeln[0]['stellungen']} Eröffnungsstellungen, Tiefe {regeln[0]['tiefe']}; vorab gerechnet (tools/messen.py).")
st.dataframe(
    [{"Regel": z["name"], "Knoten": E.anteil(z["knoten"], regeln[0]["knoten"]), "Gleich": z["gleich"],
      "Schlechter": z["schlechter"], "Besser": z["besser"]} for z in regeln],
    hide_index=True, width="stretch",
)
st.caption("„Knoten“: Anteil an den Knoten ohne Kürzung. „Gleich“: Stellungen mit demselben Zug wie ohne Kürzung. „Schlechter“ und „Besser“: "
           "Stellungen, in denen der andere Zug um mindestens einen halben Bauern schlechter oder besser bewertet ist. Die Bewertung rechnet die "
           "Stellung nach dem Zug ohne Kürzung mit einem Halbzug weniger aus, sie ist also selbst nur eine Näherung.")
art, text = E.verdikt_regeln(regeln)
getattr(st, art)(text)

st.subheader("🔬 Experiment: Was bringt die Kürzung im Spiel?")
duelle = E.lade("partien.json")
st.caption("Je 200 Eröffnungen mit getauschten Farben (400 Partien), feste Knotenzahl je Zug für beide Seiten; vorab gerechnet (tools/messen.py).")
tabelle = []
for d in duelle:
    b = E.bilanz(d["paare"])
    tabelle.append({"Engine": "volle" if d["name"].startswith("Volle") else "bis Null-Zug", "Knoten je Zug": zahl(d["knoten"]),
                    "Elo": f"{b['elo']:+.0f}", "95-%-Bereich": f"{b['von']:+.0f} bis {b['bis']:+.0f}",
                    "S / R / N": f"{b['siege']} / {b['remis']} / {b['niederlagen']}"})
st.dataframe(tabelle, hide_index=True, width="stretch")
art, text = E.verdikt_partien(duelle)
getattr(st, art)(text)
st.caption("Jeweils mit gegen ohne Kürzung; S / R / N: Siege, Remis, Niederlagen der Seite mit Kürzung. „Volle“: alle Suchtechniken der Reihe mit der Bewertung von Hand "
           "(ohne gelernte Gewichte und Netz); „bis Null-Zug“: die Engine dieser Demo (Ruhesuche, Sortierung, Tabelle, Null- und Aspirationsfenster, Null-Zug, volle Bewertung). "
           "Elo-Unterschiede zwischen zwei Einstellungen derselben Engine, keine Angabe zur Spielstärke gegen Menschen oder andere Programme.")

st.markdown("---")

# --- Grenzen -------------------------------------------------------------------------------------------------------------------------------

st.subheader("🚧 Wann das schiefgeht")
st.markdown(
    """
| Grenze | Was passiert | Beispiel oder Abhilfe |
|---|---|---|
| **Stille Mattzüge** | Ein stiller Mattzug kann flach gerechnet und zunächst übersehen werden | Preset „Matt, das spät gefunden wird“ |
| **Stille Doppelangriffe** | Im Beispiel sieht die flache Rechnung den Gewinn nicht und sucht nicht nach | Preset „Der beste Zug geht verloren“ |
| **Schlechte Sortierung** | Steht der beste Zug weit hinten, ist er still und gibt kein Schach, wird er in der Regel zunächst flacher gerechnet | Stück **Zugsortierung** |
| **Kein Beweis** | Zug und Wert können vom vollen Durchrechnen abweichen | tiefer suchen |
"""
)

st.markdown("---")

with st.expander("📐 Mathematische Formulierung"):
    st.markdown(
        r"""
**Lesehilfe.** Gegeben ist ein Knoten (eine Stellung) mit Resttiefe $d$ Halbzügen und dem Fenster $(\alpha, \beta)$: $\alpha$ ist das Beste, was die Seite am Zug
schon sicher hat, $\beta$ die Schranke, ab der die Gegenseite diesen Knoten gar nicht zulässt. Gesucht ist der Wert jedes Zugs $z_i$, wobei $i$ die
Nummer in der Sortierung ist.

| Symbol | Bedeutung |
|---|---|
| $a$ | erste Zugnummer, die gekürzt werden darf (Regler, Vorgabe 4) |
| $R$ | feste Kürzung in Halbzügen (Regler); bei der Stufenregel abhängig von $i$ und $d$ |
| $r(i,d)$ | tatsächliche Kürzung des Zugs $z_i$ |
| $v(t,\alpha,\beta)$ | Wert der Stellung nach dem Zug aus Sicht der ziehenden Seite, gerechnet mit Tiefe $t$ und Fenster $(\alpha, \beta)$ |

$$r(i,d) = \begin{cases} 0 & \text{falls } d < 3,\; i < a,\; i = 1,\; z_i \text{ schlägt oder wandelt um, Schach, } z_i \text{ gibt Schach oder Killerzug} \\ \min\big(d-2,\ R\big) & \text{sonst} \end{cases}$$

**Stufenregel** (Vorgabe): $R = 1 + [\,i > 8\,] + [\,d \ge 8 \text{ und } i > 16\,]$. Bei der gewählten Suchtiefe (höchstens 6) bleibt $d$ unter 8, gekürzt wird also um 1 oder 2; um 3 erst beim Vertiefen bis zur Knotenzahl oder in Partien.
Mit $\min(d-2, R)$ bleibt nach dem Zug mindestens ein Halbzug.

**Ablauf je spätem Zug** (mit Nullfenster, $\alpha{+}1$ = die kleinste Schranke über $\alpha$):
1. $v_1 = v(d-1-r,\ \alpha,\ \alpha+1)$: flach und nur die Frage „besser als $\alpha$?“.
2. Falls $v_1 > \alpha$ und $r > 0$: $v_2 = v(d-1,\ \alpha,\ \alpha+1)$, volle Tiefe.
3. Falls danach $\alpha < v < \beta$: $v_3 = v(d-1,\ \alpha,\ \beta)$, der genaue Wert.

Der erste Zug wird immer direkt mit $v(d-1, \alpha, \beta)$ gerechnet.

**Ein Beispiel von Hand** (Startstellung, Tiefe 5, Vorgabe): Die Züge 1 bis 3 werden mit 4 Halbzügen gerechnet, die Züge 4 bis 8 mit 3, ab Zug 9
mit 2. Kein Zug schlägt oder gibt Schach, deshalb gilt nur die Zugnummer.

**Stockfish** ([search.cpp, `reduction`](https://github.com/official-stockfish/Stockfish/blob/bdd7e18ed883af61cb429931b0ee4e4a908ec05c/src/search.cpp))
rechnet die Kürzung aus einer Tabelle $\lfloor 2872/128 \cdot \ln i \rfloor$ für Tiefe und Zugnummer in 1024stel Halbzügen, mit vielen Korrekturen (etwa weniger bei
guter Vorgeschichte eines Zugs und beim Zug aus der Tabelle, mehr in bestimmten Knoten); schlägt die gekürzte Suche $\alpha$, sucht es nach, je nach Ergebnis
etwas tiefer oder flacher. Die Anmerkungen im Quelltext von Stockfish 16 und 17 nennen rund 117 Elo für diese Technik; die Zahl ist alt, gilt für das
Entfernen aus dem ganzen Stockfish und lässt sich nicht auf diese kleine Engine übertragen.
        """
    )

st.markdown("---")
st.caption(
    "Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – "
    "Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). "
    "Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html)."
)
