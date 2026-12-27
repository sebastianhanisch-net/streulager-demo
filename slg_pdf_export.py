"""PDF der aktuellen Einstellung (fpdf2). Die Kernschriften sind latin-1: Umlaute gehen, andere Sonderzeichen werden ersetzt."""

_REPLACE = {"→": "->", "–": "-", "—": "-", "−": "-", "≤": "<=", "≥": ">=", "·": "*", "„": '"', "“": '"', "×": "x", "**": ""}


def latin(text) -> str:
    out = str(text)
    for old, new in _REPLACE.items():
        out = out.replace(old, new)
    return out.encode("latin-1", "replace").decode("latin-1")


def build_pdf(rows: list, texts: list) -> bytes:
    """`rows`: (Bezeichnung, Wert)-Paare; `texts`: Verdikte als ganze Sätze."""
    from fpdf import FPDF

    pdf = FPDF(orientation="P", unit="mm", format="A4")
    pdf.set_auto_page_break(auto=True, margin=12)
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 15)
    pdf.cell(0, 9, latin("Streulager: Wie viele Regale müssen kommen?"), new_x="LMARGIN", new_y="NEXT")
    pdf.ln(2)
    pdf.set_font("Helvetica", "", 10)
    for name, value in rows:
        pdf.cell(95, 6, latin(name), border=1)
        pdf.cell(85, 6, latin(value), border=1, new_x="LMARGIN", new_y="NEXT")
    pdf.ln(3)
    for text in texts:
        pdf.multi_cell(0, 5, latin(text), new_x="LMARGIN", new_y="NEXT")
        pdf.ln(2)
    pdf.set_font("Helvetica", "I", 8)
    pdf.multi_cell(0, 4, latin("Ausgedachtes Lager, gerechnet in der Demo streulager-demo von Sebastian Hanisch."), new_x="LMARGIN", new_y="NEXT")
    return bytes(pdf.output())
