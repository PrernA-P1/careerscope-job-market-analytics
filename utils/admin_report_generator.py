"""Exportable Excel and PDF reports for the Prerna Super Admin Dashboard."""
from io import BytesIO
import pandas as pd
from reportlab.lib.colors import HexColor, white
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from utils.excel_handler import workbook


def build_admin_excel(sheets: dict[str, pd.DataFrame]) -> bytes:
    non_empty = {}
    for name, df in sheets.items():
        non_empty[name[:31]] = df if isinstance(df, pd.DataFrame) and not df.empty else pd.DataFrame({'info': ['No records available']})
    return workbook(non_empty)


def build_admin_pdf(title: str, kpis: dict[str, object], sections: list[tuple[str, pd.DataFrame]],
                    filters_note: str = '') -> bytes:
    buf = BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    w, h = A4

    c.setFillColor(HexColor('#123A43'))
    c.rect(0, h - 92, w, 92, fill=1, stroke=0)
    c.setFillColor(white)
    c.setFont('Helvetica-Bold', 18)
    c.drawString(32, h - 42, f'CareerScope | {title}')
    c.setFont('Helvetica', 9)
    c.drawString(32, h - 62, filters_note or 'Authorized Super Admin Report · No sensitive credentials included')

    y = h - 120
    c.setFillColor(HexColor('#123A43'))
    c.setFont('Helvetica-Bold', 12)
    c.drawString(32, y, 'Key Metrics')
    y -= 18
    c.setFont('Helvetica', 9)
    for k, v in kpis.items():
        label = k.replace('_', ' ').title()
        c.drawString(38, y, f'{label}: {v}'[:95])
        y -= 13
        if y < 55:
            c.showPage()
            c.setFillColor(HexColor('#123A43'))
            y = h - 45

    for heading, frame in sections:
        y -= 12
        if y < 80:
            c.showPage()
            c.setFillColor(HexColor('#123A43'))
            y = h - 45
        c.setFont('Helvetica-Bold', 11)
        c.drawString(32, y, heading)
        y -= 16
        c.setFont('Helvetica', 8)
        if frame is None or frame.empty:
            c.drawString(38, y, 'No records available for the selected filters.')
            y -= 14
            continue
        cols = list(frame.columns)[:5]
        c.drawString(38, y, ' | '.join(str(col)[:20] for col in cols)[:105])
        y -= 12
        for row in frame[cols].head(15).itertuples(index=False):
            line = ' | '.join(str(x)[:20] for x in row)[:105]
            c.drawString(38, y, line)
            y -= 11
            if y < 50:
                c.showPage()
                c.setFillColor(HexColor('#123A43'))
                c.setFont('Helvetica', 8)
                y = h - 45

    c.save()
    return buf.getvalue()
