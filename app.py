"""Streulager: Wie viele Regale müssen kommen? - interaktive Fall-Demo
Sebastian Hanisch - Operations Research und Machine Learning

In manchen Versandlagern mit fahrenden Regalen liegen die Artikel verstreut. Die Demo rechnet an einem ausgedachten Lager, wie viele Regale
für die wartenden Bestellungen kommen müssen (Mengenüberdeckung), und zerlegt, was das Verstreuen dabei bringt.

Lauffähig mit: streamlit run app.py
"""

# ruff: noqa: E402  (die Hilfsimporte stehen absichtlich hinter dem ersten Aufruf von modul_frisch)
import streamlit as st

import modul_frisch

modul_frisch.aktualisieren(__file__)      # vor den Hilfsimporten: nach einem Update neu laden, bevor einzelne Namen importiert werden

from dataclasses import replace

import slg_constants as C
import slg_cover as cover
import slg_evaluation as ev
import slg_goods as goods
import slg_table as table
from slg_layout import dunkles_design, kopf_css
from slg_pdf_export import build_pdf
from slg_presets import (
    init_session_state_defaults,
    load_permalink_settings,
    randomize_seed,
    sidebar_presets,
    sync_query_params,
)
from slg_visualization import build_bars, build_grid, build_load, build_sweep

modul_frisch.aktualisieren(__file__)      # zweiter Aufruf: Stand der eben erst geladenen Hilfsmodule merken

st.set_page_config(page_title="Streulager – Sebastian Hanisch", layout="wide")


@st.cache_data(show_spinner=False)
def _analysis(settings):
    return ev.analyse(settings)


@st.cache_data(show_spinner=False)
def _effects(settings):
    return ev.effects(settings)


@st.cache_data(show_spinner=False)
def _layouts(settings):
    return ev.compare_layouts(settings)


@st.cache_data(show_spinner=False)
def _loads(settings):
    return ev.loads(settings)


@st.cache_data(show_spinner=False)
def _sweep(settings):
    return ev.sweep_b(settings)


def komma(x: float, digits: int = 1) -> str:
    return ev.num(x, digits)


def tausend(x: int) -> str:
    return f"{x:,}".replace(",", ".")


def plaetze(n: int) -> str:
    return f"{n} {'Platz' if n == 1 else 'Plätze'}"


# Fester Kopf: nur der Titel bleibt beim Scrollen oben (Stylesheet in slg_layout.py).
st.html(kopf_css(dunkles_design()))
with st.container(key="kopf"):
    st.title("📦 Streulager: Wie viele Regale müssen kommen?")
st.markdown(
    f"""
In manchen großen Versandlagern hat ein Artikel keinen festen Platz: Beim Einräumen geht er in **irgendein Fach, das gerade frei ist** – man nennt
das **chaotische Lagerung**. Hier fahren ganze **Regale** zum Packplatz, und für die wartenden Bestellungen will man möglichst **wenige Fahrten**.
Warum legt man Ware mit Absicht durcheinander, und was davon wirkt: **mehr verschiedene Artikel je Regal** oder **mehrere Orte je Artikel**?

Hier rechnet ein **ausgedachtes Lager** mit {tausend(C.N_ARTICLES)} Artikeln in {C.N_RACKS} Regalen; die Zahlen sind keine Daten eines Unternehmens.
"""
)

st.caption("🔗 Die Adresszeile oben spiegelt Ihre aktuelle Konfiguration wider – einfach kopieren, um ein Szenario zu teilen.")

load_permalink_settings()
init_session_state_defaults()

with st.sidebar:
    sidebar_presets()  # Schnellstart oben, das aktive Preset ist hervorgehoben
    st.header("⚙️ Einstellungen")
    b = st.select_slider("Gleichzeitig wartende Bestellungen", options=list(C.B_VALUES), key="b_slider",
                         help="So viele Bestellungen liegen gleichzeitig am Packplatz; ein Regal kann für mehrere davon etwas mitbringen.")
    k = st.radio("Lagerplätze je Artikel", list(C.K_VALUES), key="k_radio", horizontal=True,
                 help="Derselbe Bestand liegt auf so viele Regale verteilt. Die Fächer werden dabei kleiner: Jedes Regal hat bei 1, 2 oder 4 "
                      f"Plätzen {C.BASE_SLOTS}, {2 * C.BASE_SLOTS} oder {4 * C.BASE_SLOTS} Fächer.")
    lage = st.radio("Einräumen", list(C.LAYOUTS), key="lage_radio", format_func=C.LAYOUT_NAMES.get,
                    help="zufällig: jedes Fach irgendwo. Bestseller zusammen: beim ersten Platz teilen sich die beliebtesten Artikel Regale, "
                         "weitere Plätze liegen zufällig. Nach früheren Bestellungen: oft zusammen Bestelltes wird möglichst zusammengelegt.")
    s = st.select_slider("Nachfrage", options=list(C.S_VALUES), format_func=C.S_NAMES.get, key="s_slider",
                         help="Wie ungleich die Artikel gefragt sind.")
    q = st.select_slider("Zusammen bestellt", options=list(C.Q_VALUES), format_func=C.Q_NAMES.get, key="q_slider",
                         help=f"Wie oft die weiteren Positionen einer Bestellung aus derselben Familie von {C.FAMILY} Artikeln kommen.")
    seed = st.number_input("Zufalls-Seed", 0, C.SEED_MAX, key="seed_input", step=1,
                           help="Bestimmt Familien, Einräumen und Bestellungen.")
    st.button("🎲 Neues Lager würfeln", width="stretch", on_click=randomize_seed)

sync_query_params({"b_slider": int(b), "k_radio": int(k), "lage_radio": lage, "s_slider": float(s), "q_slider": float(q), "seed_input": int(seed)})

settings = ev.Settings(int(b), int(k), lage, float(s), float(q), int(seed))
ohne_lage = replace(settings, lage="zufall")        # „Was wirkt da?“ und der Vergleich der Einräumarten hängen nicht von der Wahl ab
with st.spinner("Rechne die Regalwahl..."):
    a = _analysis(settings)

# --- Ergebnis ------------------------------------------------------------------------------------------------------------------------------

st.markdown("## 🎯 Ergebnis")
st.markdown(f"**Regalfahrten für {settings.b} wartende Bestellung{'en' if settings.b != 1 else ''}**, Mittel über "
            f"{len(a.run.counts)} Durchgänge:")
m1, m2, m3 = st.columns(3)
m1.metric("Vergleichsbasis", komma(a.base.mean), help="Ein Platz je Artikel, zufällig eingeräumt. Diese Zahl ändert sich nicht, wenn Sie links Plätze oder Einräumen wählen.")
m2.metric("Ihre Einstellung", komma(a.run.mean), delta=f"{'+' if a.run.mean > a.base.mean else ''}{komma(a.run.mean - a.base.mean)} Fahrten",
          delta_color="inverse" if a.pair.reliable else "off")
m3.metric("Ein Regal je Artikel", komma(a.single.mean),
          help=f"Läge jeder der {tausend(C.N_ARTICLES)} Artikel für sich in einem eigenen Regal, wäre je verschiedenem Artikel eine Fahrt nötig. "
               "So viele Regale hat dieses Lager nicht.")

stock_rows = table.stock_rows(table.load())
if a.same:
    main_kind, main_text = "info", ("Das ist die Vergleichsbasis selbst. Wählen Sie 2 oder 4 Lagerplätze je Artikel oder eine andere Art "
                                    "einzuräumen.")
else:
    main_kind, main_text = ev.verdict_main(a.pair)
    if settings.k == 4 and a.pair.reliable and a.pair.value < a.pair.base:
        main_text += (" **Bei knappem Bestand** (Messreihe unten: 4 Plätze, 20 Bestellungen, zufällig eingeräumt; für andere Einstellungen "
                      "nicht gemessen): " + table.verdict_stock(stock_rows)[1])
getattr(st, main_kind)(main_text)

where_base, where_set = goods.index(a.base_racks), goods.index(a.racks)
artikel_eins = " (Artikel 1 ist der gefragteste)" if settings.s > 0 else ""
positions = sum(len(order) for order in a.orders)
grid_base = build_grid(C.N_RACKS, cover.positions_per_rack(a.orders, where_base, a.base_choice))
if a.same:
    st.plotly_chart(grid_base, width="stretch", key="grid_base")
    st.caption(f"Ein Durchgang: {positions} bestellte Positionen, {len(a.base_choice)} Regale fahren. Die Zahl im Regal nennt die "
               f"Positionen, die es mitbringt; beim Darüberfahren stehen die Artikel{artikel_eins}. Gezeigt ist eine der kleinsten "
               "Auswahlen.")
else:
    left, right = st.columns(2)
    with left:
        st.markdown(f"**Ein Platz je Artikel, zufällig:** {len(a.base_choice)} Regale")
        st.plotly_chart(grid_base, width="stretch", key="grid_base")
    with right:
        st.markdown(f"**Ihre Einstellung:** {len(a.choice)} Regale")
        st.plotly_chart(build_grid(C.N_RACKS, cover.positions_per_rack(a.orders, where_set, a.choice)), width="stretch", key="grid_set")
    st.caption(f"Ein Durchgang mit {positions} bestellten Positionen. Die Zahl im Regal nennt die Positionen, die es mitbringt; beim "
               f"Darüberfahren stehen die Artikel{artikel_eins}. Gezeigt ist je eine der kleinsten Auswahlen; die Mittelwerte oben zählen "
               "alle Durchgänge.")

if st.button("📄 PDF der Auswertung erstellen", key="pdf_make"):
    pdf_rows = [("Gleichzeitig wartende Bestellungen", str(settings.b)), ("Lagerplätze je Artikel", str(settings.k)),
                ("Einräumen", C.LAYOUT_NAMES[settings.lage]), ("Nachfrage", C.S_NAMES[settings.s]),
                ("Zusammen bestellt", C.Q_NAMES[settings.q]), ("Zufalls-Seed", str(settings.seed)),
                ("Regalfahrten: ein Platz je Artikel, zufällig", komma(a.base.mean)), ("Regalfahrten: Ihre Einstellung", komma(a.run.mean)),
                ("Regalfahrten: ein Regal je Artikel", komma(a.single.mean)), ("Durchgänge", str(len(a.run.counts)))]
    st.session_state["pdf_made"] = (settings, build_pdf(pdf_rows, [main_text]))
made = st.session_state.get("pdf_made")
if made and made[0] == settings:
    st.download_button("⬇️ PDF herunterladen", data=made[1], file_name="streulager.pdf", mime="application/pdf", key="pdf_download")

st.markdown("---")

# --- Was wirkt da? -------------------------------------------------------------------------------------------------------------------------

st.markdown("## ❓ Was wirkt da: mehr im Regal oder mehrere Orte?")
if settings.k == 1:
    st.info("Mit einem Platz je Artikel gibt es nichts zu zerlegen. Wählen Sie links 2 oder 4 Lagerplätze je Artikel.")
else:
    with st.spinner("Vergleiche die vier Lager..."):
        e = _effects(ohne_lage)
    shapes = ev.control_shapes(settings.k)
    st.markdown(f"Vier Lager mit demselben Bestand, alle **zufällig** eingeräumt. Beim Verstreuen auf {settings.k} Orte ändern sich zwei "
                "Dinge zugleich, hier einzeln:")
    labels = [f"{name}<br>{shapes[key][0]} Regale, {plaetze(shapes[key][1])}"
              for key, name in (("basis", "Ausgangslage"), ("vielfalt", "nur mehr im Regal"), ("orte", "nur mehrere Orte"), ("beides", "beides"))]
    values = [e.runs[key].mean for key in ("basis", "vielfalt", "orte", "beides")]
    st.plotly_chart(build_bars(labels, values, [C.COLOR_BASE, C.COLOR_ALT, C.COLOR_ALT, C.COLOR_CHOSEN], "Regalfahrten"),
                    width="stretch", key="effects_chart")
    kind, text = ev.verdict_effects(settings.k, e.pairs["vielfalt"], e.pairs["orte"], e.pairs["beides"], e.full)
    getattr(st, kind)(text)
    st.caption(f"„Nur mehr im Regal“: {shapes['vielfalt'][0]} Regale mit {settings.k}-mal so vielen Artikeln, jeder Artikel an einem Ort. "
               f"„Nur mehrere Orte“: {shapes['orte'][0]} Regale in der alten Größe, jeder Artikel an {settings.k} Orten. Die Aufteilung "
               "hängt davon ab, was man festhält: Hier wechselt die Zahl der Regale.")

st.markdown("---")

# --- Einräumen ------------------------------------------------------------------------------------------------------------------------------

st.markdown("## 🧺 Geht es klüger als zufällig?")
with st.spinner("Räume das Lager auf drei Arten ein..."):
    lay = _layouts(ohne_lage)
st.plotly_chart(build_bars([C.LAYOUT_NAMES[x] for x in C.LAYOUTS], [lay.runs[x].mean for x in C.LAYOUTS],
                           [C.COLOR_BASE, C.COLOR_WARN, C.COLOR_CHOSEN], "Regalfahrten"), width="stretch", key="layout_chart")
kind, text = ev.verdict_layouts(lay.pairs["bestseller"], lay.pairs["verlauf"])
getattr(st, kind)(text)
st.caption(f"Gleich viele Plätze ({settings.k}) und dieselben Bestellungen. „Nach früheren Bestellungen“ ist eine einfache Regel: Sie füllt ein "
           f"Regal nach dem anderen und legt dazu, was in {tausend(C.HISTORY)} früheren Bestellungen oft mit dem Inhalt zusammen bestellt wurde. "
           "Die früheren Bestellungen folgen derselben Nachfrage wie die geprüften. „Bestseller zusammen“ ordnet nur den ersten Platz, "
           "weitere liegen zufällig. Bessere Regeln sind möglich.")

st.markdown("---")

# --- Kehrseite ------------------------------------------------------------------------------------------------------------------------------

st.markdown("## ⚠️ Die Kehrseite: Welche Regale sind gefragt?")
st.markdown("Liegen gefragte Artikel zusammen, werden ihre Regale häufiger gebraucht als andere. Gezeigt bei **einem Platz je Artikel**, damit "
            f"nur das Einräumen zählt ({tausend(C.LOAD_BATCHES)} Durchgänge).")
load = _loads(replace(ohne_lage, k=1))
st.plotly_chart(build_load(load.visits, load.rounds), width="stretch", key="load_chart")
shown = settings.lage if settings.lage != "zufall" else "bestseller"
kind, text = ev.verdict_load(load.shares["zufall"], load.shares[shown], C.LAYOUT_NAMES[shown])
getattr(st, kind)(text)

st.markdown("---")

# --- Knapper Bestand ------------------------------------------------------------------------------------------------------------------------

st.markdown("## 🪫 Wenn der Bestand knapp wird")
st.markdown("Oben ist jedes Fach immer voll. Hier eine **feste Messreihe** mit Stückzahlen (20 wartende Bestellungen, zufällig eingeräumt, "
            "Nachschub nach 10 Durchgängen, fünf Zufalls-Seeds; unabhängig von den Reglern): **4 Plätze gegen 1 Platz je Artikel**.")
st.table({
    "Bestand je Artikel (Stück)": [str(r["v"]) for r in stock_rows],
    "fehlende Teile": [f"{komma(r['fehlt'], 1)} %" for r in stock_rows],
    "Pickfahrten": [f"{komma(r['pick'], 0)} %" for r in stock_rows],
    "Pick- und Nachfüllfahrten": [f"{'+' if r['summe'] > 0.5 else ''}{komma(r['summe'], 0)} %" for r in stock_rows],
})
kind, text = table.verdict_stock(stock_rows)
getattr(st, kind)(text)
st.markdown(table.free_text(stock_rows, table.load(), komma))

st.markdown("---")

# --- Kurve ----------------------------------------------------------------------------------------------------------------------------------

st.markdown("## 📈 Und bei mehr oder weniger wartenden Bestellungen?")
if st.button("Kurve über 1 bis 40 Bestellungen rechnen", key="sweep_start"):
    st.session_state["sweep_done"] = replace(settings, b=1)
if st.session_state.get("sweep_done") == replace(settings, b=1):
    with st.spinner("Rechne alle Stufen..."):
        rows = _sweep(replace(settings, b=1))
    st.plotly_chart(build_sweep(rows), width="stretch", key="sweep_chart")
    st.caption("Mit einer einzigen Bestellung gibt es wenig zu bündeln: Dann liegen die Linien, in Fahrten gerechnet, dicht beieinander.")

# --- Methodenvergleich ----------------------------------------------------------------------------------------------------------------------

with st.expander("🔧 Wie wir das erreichen – vollständiger Methodenvergleich"):
    tab_grid, tab_greedy, tab_exact = st.tabs(["Einräumen × Plätze", "Gierig gegen exakt", "🧮 Exakt"])
    with tab_grid:
        st.markdown("Regalfahrten für jede Art einzuräumen und 1, 2 oder 4 Plätze, bei Ihren übrigen Einstellungen.")
        if st.button("Alle neun Kombinationen rechnen", key="grid_start"):
            st.session_state["grid_done"] = replace(ohne_lage, k=1)
        if st.session_state.get("grid_done") == replace(ohne_lage, k=1):
            with st.spinner("Rechne neun Kombinationen..."):
                by_k = {kk: _layouts(replace(ohne_lage, k=kk)) for kk in C.K_VALUES}
            st.table({"Einräumen": [C.LAYOUT_NAMES[x] for x in C.LAYOUTS],
                      **{plaetze(kk): [komma(by_k[kk].runs[x].mean) for x in C.LAYOUTS] for kk in C.K_VALUES}})
    with tab_greedy:
        st.markdown("**Gierig** nimmt immer das Regal, das die meisten noch fehlenden Artikel bringt. **Exakt** findet die kleinste Zahl "
                    "(kleine Reste durch Verzweigen mit Schranke, größere als ganzzahliges Programm, HiGHS). Bei einem Platz je Artikel gibt es nichts zu wählen.")
        st.table({"Einräumen": [C.LAYOUT_NAMES[x] for x in C.LAYOUTS],
                  "gierig": [komma(lay.greedy[x].mean, 2) for x in C.LAYOUTS],
                  "exakt": [komma(lay.runs[x].mean, 2) for x in C.LAYOUTS],
                  "gierig braucht mehr": [f"{komma(100 * (lay.greedy[x].mean - lay.runs[x].mean) / lay.runs[x].mean)} %" for x in C.LAYOUTS]})
    with tab_exact:
        st.markdown("Die kleinste Regalwahl des gezeigten Durchgangs, mit Ihrer Einstellung.")
        if st.button("Diesen Durchgang exakt lösen", key="exact_start"):
            st.session_state["exact_done"] = settings
        if st.session_state.get("exact_done") == settings:
            need = ev.needs([a.orders])[0]
            with st.spinner("Suche die kleinste Regalzahl..."):
                best = cover.exact(need, where_set)
                gierig = cover.greedy(need, where_set)
            c1, c2, c3 = st.columns(3)
            c1.metric("verschiedene Artikel", len(need))
            c2.metric("Regale exakt", len(best.racks))
            c3.metric("Regale gierig", len(gierig.racks))
            if best.proven:
                st.success(f"Bewiesen: Weniger als {len(best.racks)} Regale reichen nicht. Gewählt: Regal "
                           f"{', '.join(str(r + 1) for r in best.racks)}.")
            else:
                st.warning(f"Die Zeitgrenze von {komma(C.TIME_LIMIT, 0)} s wurde erreicht: {len(best.racks)} Regale, ohne Beweis.")
        if a.run.unproven:
            st.warning(f"In {a.run.unproven} von {len(a.run.counts)} Durchgängen blieb die kleinste Zahl unbewiesen.")

with st.expander("⚠️ Annahmen, Grenzen und bekannte Probleme"):
    st.markdown(
        f"""
**Annahmen**
* {tausend(C.N_ARTICLES)} Artikel, {C.N_RACKS} Regale; jedes Regal hat {C.BASE_SLOTS} Fächer bei einem Platz je Artikel, {C.BASE_SLOTS * 4} bei vier.
* Bestellungen mit 1 bis 4 Positionen (60, 25, 10, 5 %), ausgedachte Beliebtheit und Familien.
* Alle wartenden Bestellungen liegen am selben Packplatz, und die Regalwahl kennt sie alle.
* Oben ist jedes Fach immer voll; knappen Bestand zeigt nur die feste Messreihe.

**Grenzen**
* Gezählt werden **Regalfahrten**, keine Wege, Zeiten, Roboter oder Wartezeiten am Platz.
* Fläche und Aufwand beim Einräumen kosten hier nichts.
* Wie sich der Gewinn auf „mehr im Regal“ und „mehrere Orte“ verteilt, hängt davon ab, was man beim Vergleich festhält.
* „Nach früheren Bestellungen“ ist eine einfache Regel, kein bewiesenes Bestes.

**Bekannte Probleme**
* Bei 40 wartenden Bestellungen mittelt die Demo nur über {C.BATCHES[40]} Durchgänge; die Mittelwerte sind dort, in Fahrten gerechnet, ungenauer.
* Bei 40 wartenden Bestellungen rechnet der erste Aufruf einer neuen Einstellung einige Sekunden.
"""
    )

with st.expander("📐 Mathematische Formulierung"):
    st.markdown(
        """
**Lesehilfe.** Zuerst wird eingeräumt (welche Artikel in welchem Regal), dann für die wartenden Bestellungen die kleinste Zahl von Regalen gesucht,
die alle gebrauchten Artikel führen. Das zweite ist eine **Mengenüberdeckung**.
"""
    )
    st.latex(r"\min \sum_{r=1}^{R} x_r \quad\text{s.\,t.}\quad \sum_{r \,:\, a \in I_r} x_r \ge 1 \;\; \forall a \in A, \qquad x_r \in \{0,1\}")
    st.markdown("Mit Stückzahlen (Messreihe zum knappen Bestand) muss die Auswahl die gebrauchte Menge liefern:")
    st.latex(r"\sum_{r} \min(u_{ar}, d_a)\, x_r \ge d_a \;\; \forall a \in A")
    st.markdown("Beliebtheit (Zipf) und Einräumen:")
    st.latex(r"p_i \propto i^{-s}, \qquad |\{r : a \in I_r\}| = k \;\; \forall a, \qquad |I_r| = \frac{N k}{R} \;\; \forall r")
    st.markdown(
        """
| Zeichen | Bedeutung |
|---|---|
| $x_r$ | 1, wenn Regal $r$ kommt |
| $I_r$ | Artikel im Regal $r$ |
| $A$ | gebrauchte Artikel der wartenden Bestellungen |
| $R$, $N$ | Zahl der Regale und Artikel |
| $k$ | Lagerplätze je Artikel |
| $u_{ar}$ | Stück von Artikel $a$ im Regal $r$ |
| $d_a$ | gebrauchte Stück von Artikel $a$ |
| $p_i$, $s$ | Anteil des $i$-t beliebtesten Artikels und wie ungleich die Nachfrage ist |
"""
    )

st.markdown("---")
st.caption(
    "Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – "
    "Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). "
    "Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html)."
)
