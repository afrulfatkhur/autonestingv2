# Jersey Auto Tool — Corel Template Raglan Smart Nesting

Desktop workflow intended for CorelDRAW 2024 on Windows.

## Workflow
1. Open CorelDRAW 2024 and the document containing garment pattern outlines.
2. Launch the app and click **CONNECT COREL**.
3. Select closed outline shapes in CorelDRAW; click **SELECT TEMPLATE** then **SET TEMPLATE**.
4. Configure fabric canvas width/length, margin, gap and search step in centimetres.
5. Import an Excel workbook (.xlsx/.xlsm) or CSV with headers such as Size and Qty/Jumlah; alternatively use direct size quantity entry.
6. Click **GENERATE** to expand template contours per size quantity and run nesting.
7. Click **AUTO LAYOUT** to export SVG and import it into the active CorelDRAW document.

## Excel format
At minimum use headers **Size** and **Qty** (or **Jumlah**). Optional headers Nama/Name and Nomor/Number are accepted. Example:
| Size | Qty |
|---|---:|
| S | 10 |
| M | 20 |
| L | 15 |

## Important prototype limitations
Template capture reads closed curve outlines from selected objects, including curves nested inside groups; text objects such as size labels are ignored. If direct curve reading is unavailable, the app falls back to Corel selection SVG export. The prototype presently treats every captured contour as the same template set repeated for each size quantity; it does not yet apply size-specific graded templates, distinguish front/back/sleeves automatically, or incorporate name/number artwork per individual order. SVG coordinate transforms and complicated compound paths may require validation. Inspect resulting layout and scale in CorelDRAW before production. Corel COM workflow can only be fully verified on a Windows machine with CorelDRAW 2024 installed.

## Setup / run
Install Python 3.11+ (64-bit), then in PowerShell:
```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
python src\app.py
```

Run unit tests:
```powershell
python -m unittest discover -s tests -v
```
