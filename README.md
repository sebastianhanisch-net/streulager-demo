# Streulager: Wie viele Regale müssen kommen? – Streamlit-Demo

**[→ Demo live ausprobieren](https://sebastianhanisch-streulager-demo.streamlit.app/)**

Fall-Demo für die Website „Sebastian Hanisch – Operations Research und Machine Learning“ (`demos.html`). In manchen Versandlagern hat ein Artikel keinen festen Platz: Beim Einräumen geht er in irgendein Fach, das gerade frei ist (**chaotische Lagerung**, englisch *random stow*). Hier fahren ganze Regale zum Packplatz. Die Demo rechnet an einem ausgedachten Lager (2.000 Artikel, 100 Regale), wie viele Regalfahrten die gleichzeitig wartenden Bestellungen brauchen.

## Warum dieses Problem

Ware mit Absicht durcheinanderzulegen klingt falsch. Die Kernfrage: **Was davon wirkt – dass in einem Regal mehr Verschiedenes liegt, oder dass es jeden Artikel an mehreren Orten gibt?** Die kleinste Zahl von Regalen zu finden ist ein Problem der **Mengenüberdeckung**; Allgor, Cezik und Chen (INFORMS Journal on Applied Analytics, 2023) beschreiben die Regalwahl in Amazons Lagern mit Robotern als Folge solcher Probleme, Valle und Beasley (arXiv 1903.06702, Theorem 1) zeigen, dass schon der Fall mit einer Bestellung und einem Picker NP-schwer ist.

## Modell

* 2.000 Artikel, 100 Regale. Jeder Artikel liegt an 1, 2 oder 4 Orten; dieselbe Ware, die Fächer werden kleiner, jedes Regal hat dann 20, 40 oder 80 Fächer. Jedes Fach ist voll.
* Gleichzeitig wartende Bestellungen: 1, 5, 10, 20 oder 40, alle am selben Packplatz. Je Bestellung 1 bis 4 Positionen (60, 25, 10, 5 %).
* Beliebtheit nach Zipf (Regler von gleich bis stark ungleich); Familien von 5 Artikeln, aus denen weitere Positionen mit der eingestellten Wahrscheinlichkeit kommen.
* Gesucht: die wenigsten Regale, die alle gebrauchten Artikel führen. Die Hauptanzeige vergleicht mit „ein Platz je Artikel, zufällig eingeräumt“; die übrigen Vergleiche nennen ihre Basis.

Die Formeln stehen im Ausklapper „📐 Mathematische Formulierung“ der App.

## Methodik

* **Exakt:** erst sichere Verkleinerungen (Zwangsregale, überflüssige Regale, mitgedeckte Artikel); ein Rest mit bis zu 32 offenen Artikeln wird durch Verzweigen mit Schranke gelöst, ein größerer oder nach 2.000 Knoten offener als ganzzahliges Programm (HiGHS). **Gierig:** immer das Regal mit den meisten noch fehlenden Artikeln.
* **Drei Arten einzuräumen:** zufällig; Bestseller zusammen (ordnet nur den ersten Platz je Artikel, weitere liegen zufällig); nach früheren Bestellungen (eine einfache Regel, die aus 50.000 früheren Bestellungen derselben Nachfrage lernt).
* **Gepaart gerechnet:** jede Lage bekommt dieselben Bestellungen. In den Urteilen der App zu Regalfahrten gilt ein Unterschied erst ab 2 Standardfehlern und 3 % der Basis.
* **Messreihen** (`tools/messen.py`): Mittel über die Zufalls-Seeds 100 bis 104, je 20 Durchgänge (bei einer Bestellung 400; Kehrseite 1.000; Bestandsreihe 100 gemessene Durchgänge nach 300 zum Einlaufen); Werte in `slg_messwerte.json`.

## Befunde (gemessen, keine Behauptungen)

Nachfrage deutlich ungleich, Zusammenkäufe manchmal, sofern nichts anderes steht.

| Frage | Befund |
|---|---|
| Vier Plätze statt einem, zufällig | Regalfahrten sinken bei 10 Bestellungen von 14,9 auf 8,7 (−42 %), bei 20 von 26,4 auf 12,6 (−52 %) (`test_vier_plaetze_gegen_einen`) |
| Nur mehr Verschiedenes je Regal (25 Regale zu 80 Fächern, ein Platz) | 21 % und 33 % weniger bei 10 und 20 Bestellungen (`test_die_zwei_hebel_einzeln`) |
| Nur mehrere Orte (400 Regale zu 20 Fächern, vier Plätze) | 13 % und 21 % weniger: mehr Verschiedenes je Regal bringt für sich genommen mehr als mehrere Orte; die Anteile addieren sich nicht (`test_die_zwei_hebel_einzeln`) |
| Eine einzige wartende Bestellung, zufällig eingeräumt | kaum ein Unterschied: 2 % bei zwei Plätzen, 7 % bei vier (`test_eine_einzige_bestellung`) |
| Bestseller zusammen, ohne Zusammenkäufe | bei 10 bis 40 Bestellungen mit einem Platz 22 bis 26 % weniger, mit vier rund 10 %; bei gleicher Nachfrage (20 Bestellungen) unter 2 % (`test_bestseller_ohne_zusammenkaeufe`) |
| Nach früheren Bestellungen statt Bestseller zusammen, 20 Bestellungen, 1 / 2 / 4 Plätze | manchmal zusammen bestellt: 5 / 10 / 12 %; fast immer: 22 / 22 / 16 % weniger. Aus einer Vergangenheit ohne Zusammenkäufe gelernt bleiben bei vier Plätzen 9 % von 12 % (`test_frueheres_bestellverhalten_gegen_bestseller`) |
| Kehrseite (ein Platz, 20 Bestellungen) | auf die 10 gefragtesten Regale entfallen zufällig 20 % aller Fahrten, mit Bestsellern zusammen 30 %; das gefragteste Regal kommt in 82 % der Durchgänge bzw. praktisch in jedem (`test_kehrseite`) |
| Gierig statt exakt, vier Plätze, 10 bis 40 Bestellungen | 4 bis 9 % mehr Regalfahrten (`test_gierig_braucht_mehr`) |

**Knapper Bestand.** Feste Fächer, Nachschub nach 10 Durchgängen, 20 Bestellungen, zufällig eingeräumt, vier Plätze gegen einen (`test_bestandstabelle_steht_in_der_readme`):

| Bestand je Artikel | fehlende Teile | Pickfahrten | Pick- und Nachfüllfahrten |
|---|---|---|---|
| 4 | 9,1 % | −39 % | +7 % |
| 12 | 2,6 % | −47 % | −9 % |
| 24 | 0,5 % | −49 % | −23 % |
| 48 | 0,0 % | −49 % | −34 % |

Die Ersparnis beim Picken bleibt. Wer in feste Fächer nachfüllt, kann sie bei kleinem Bestand beim Einräumen wieder verlieren.

**Freie Fächer** (doppelt bis dreimal so viele wie belegte), ebenfalls vier Plätze gegen einen, Summe aus Pick- und Nachfüllfahrten:

* Kommt beim Nachschub stets das Regal, das die meisten wartenden Portionen aufnimmt, ist die Summe 29 bis 40 % kleiner.
* Wird je Portion ein zufälliges Regal mit freiem Fach gewählt, reicht die Änderung von −35 % bis +26 %; mehr Fahrten sind es beim Bestand von 4 Stück.
* Beim gebündelten Einräumen liegt auch „ein Platz“ im Mittel an 1,2 bis 1,9 Orten, weil Restmengen liegen bleiben.

## Ehrliche Grenzen

* Gezählt werden Regalfahrten, keine Wege, Zeiten, Roboter oder Wartezeiten. Fläche und Aufwand beim Einräumen kosten nichts, außer in der Bestandsreihe, die Nachfüllfahrten mitzählt.
* Ein Packplatz: Alle wartenden Bestellungen stehen dort und sind der Regalwahl bekannt.
* Der Hauptvergleich kennt keine Bestandsgrenze; die Messreihe dazu läuft nur bei 20 Bestellungen und zufälligem Einräumen.
* Wie sich der Gewinn auf „mehr im Regal“ und „mehrere Orte“ verteilt, hängt davon ab, was man festhält (hier wechselt die Zahl der Regale).
* Die Nachfrage ist ausgedacht; die Regel „nach früheren Bestellungen“ ist einfach, bessere sind möglich.
* Die App mittelt bei 40 Bestellungen nur über 10 Durchgänge.

## Verifikation

- **138 Tests** (`pytest tests/`).
- **Exakte Regalwahl** gegen vollständiges Durchprobieren auf rund 600 kleinen Fällen (mit Stückzahlen auf rund 300 weiteren), gierig nie besser; die eigene Suche zusätzlich gegen das ganzzahlige Programm; die Lernregel gegen eine zweite, schlichte Fassung; zufällige Lage gegen die Formel für die erwartete Regalzahl; jede Lage gegen einen unabhängigen Prüfer.
- **Regeln von Hand:** Mini-Lager (`tests/conftest.py`), Lage nach früheren Bestellungen an einem Vier-Artikel-Beispiel.
- **Zahlen:** `tests/test_claims.py` liest die README-Zahlen aus den Messwerten und rechnet eine Auswahl neu.
- **Oberfläche:** jeder Regler auf jedem Wert, jeder Knopf, jedes Preset mit erwartetem Urteil, Permalink, Footer.

## Dateistruktur

| Datei | Zweck |
|---|---|
| `.github/workflows/tests.yml` | CI: Push, Pull Request, wöchentlicher Canary |
| `.gitignore` | venv, Caches, Streamlit-Secrets |
| `.streamlit/config.toml` | Streamlit-Einstellungen (keine Nutzungsstatistik) |
| `app.py` | Streamlit-App |
| `modul_frisch.py` | lädt geänderte Hilfsmodule nach einem Update neu |
| `requirements-dev.txt` | Laufzeit plus pytest |
| `requirements.txt` | Laufzeit-Bibliotheken (ungepinnt) |
| `slg_constants.py` | Lager, Regler, Presets, Farben |
| `slg_cover.py` | Regalwahl: gierig und exakt |
| `slg_demand.py` | Beliebtheit, Familien, Bestellungen |
| `slg_evaluation.py` | Vergleiche und Urteile |
| `slg_goods.py` | Einräumen (drei Arten) und Prüfer |
| `slg_layout.py` | Fester Kopf (Stylesheet) |
| `slg_messwerte.json` | Ergebnisse der Messreihen |
| `slg_pdf_export.py` | PDF der Auswertung |
| `slg_presets.py` | Permalink, Presets, Zufalls-Seed-Button |
| `slg_rng.py` | SplitMix64 |
| `slg_stock.py` | Knapper Bestand: Verbrauch und Nachschub |
| `slg_table.py` | Tabelle zum knappen Bestand |
| `slg_visualization.py` | Plotly-Abbildungen (Achsen gesperrt) |
| `tests/` | Handbeispiele, Orakel, Zahlen, Urteile, Oberfläche |
| `tools/messen.py` | Messreihen |

## Bewusst nicht umgesetzt

* Roboterfahrten, Abstellplätze der Regale, mehrere Packplätze und Wartezeiten: Das wären eigene Fragen.
* Zusätzliche Plätze nur für beliebte Artikel: Der Vorteil verschwand in der Vormessung bei sehr knappem Bestand; hier nicht weiter untersucht.
* Optimales Einräumen: Die Demo vergleicht zwei einfache Regeln, ohne einen Bestwert zu behaupten.

## Lokal ausführen

```bash
python3 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate

pip install -r requirements.txt
streamlit run app.py
```

## Tests ausführen

```bash
pip install -r requirements-dev.txt
pytest tests/ -v
```

Gebaut mit Streamlit, Plotly, NumPy, SciPy (HiGHS) und fpdf2.

---

Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html).
