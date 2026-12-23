from io import BytesIO
import pandas as pd
from utils.data_cleaning import normalize

def read_file(file):
    return normalize(pd.read_excel(file,engine='openpyxl') if file.name.lower().endswith('.xlsx') else pd.read_csv(file))

def workbook(sheets):
    out=BytesIO()
    with pd.ExcelWriter(out,engine='openpyxl') as writer:
        for name,df in sheets.items():
            df.to_excel(writer,sheet_name=name[:31],index=False)
            ws=writer.sheets[name[:31]]
            ws.freeze_panes='A2'
            ws.auto_filter.ref=ws.dimensions
    return out.getvalue()
