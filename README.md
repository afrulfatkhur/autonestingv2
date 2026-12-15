# Jersey Auto Tool — Raglan Smart Nesting

A fresh Windows desktop application prototype for contour-aware raglan panel placement and vector SVG handoff to CorelDRAW.

## Included functionality

- Dark charcoal / gold Tkinter desktop interface with eight workflow navigation actions.
- Import custom polygon contour definitions from JSON; quantity expansion and 0°/180° rotation options.
- Improved deterministic bottom-left contour search: area/longest-edge ordering, edge-aligned candidates, stable orientation comparison, usable-sheet bounds and buffered contour collision checks for gap control.
- Stronger input validation for finite dimensions/coordinates, integer quantities and single valid polygon contours.
- On-screen nesting preview and sheet/margin/gap/search-step controls displayed in centimetres (cm).
- SVG vector export and Windows CorelDRAW 2024 COM connection/import of generated SVG into the active document.
- Unit tests for no overlap, bounds, quantity expansion and too-large piece rejection.

## Important production limitation

The supplied `sample_pieces.json` and in-app sample are simplified demonstration contours, **not garment-grade pattern files**. The nesting method remains a deterministic grid-search bottom-left heuristic (with added edge-aligned candidates and stricter validation); it is not a globally optimal industrial nesting solver. Contour support currently accepts polygon outlines (not curves, holes, or multi-contour DXF parsing). Validate imported output with the actual jersey pattern outlines, printer width, fabric grain/rotation constraints, and CorelDRAW version before production. CorelDRAW COM import can only be verified on a Windows machine with CorelDRAW installed; this build environment is Linux.

## Run on Windows

1. Install Python 3.11+ (64-bit recommended).
2. Open PowerShell in the project folder.
3. Create environment and install dependencies:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

4. Start the app:

```powershell
python src\app.py
```

5. Click **LOAD RAGLAN SAMPLE** or import JSON. Adjust sheet dimensions, margin and contour gap, then **GENERATE NESTING**. For Corel, click **CONNECT COREL** then **IMPORT INTO COREL**.

## Units and JSON format

All geometry and JSON point coordinates use centimetres (cm). SVG export writes cm page dimensions for CorelDRAW. Convert outlines to cm before importing if source data uses another unit.

`sample_pieces.json` is a full example. `points` are closed polygon vertices expressed in centimetres (cm) relative to a local origin (closing vertex may be omitted). `quantity` expands identical pieces. `kind` is metadata; `allow_180` enables 180-degree rotation.

## Build executable

On Windows, after installing dependencies:

```powershell
.\.venv\Scripts\Activate.ps1
pyinstaller --noconfirm --clean --windowed --name "Jersey Auto Tool" --paths src src\app.py
```

Executable is produced in `dist\Jersey Auto Tool\Jersey Auto Tool.exe` (onedir output). This project ZIP includes source and the build recipe; a Windows EXE is not generated from the Linux environment.

## Tests

```powershell
python -m unittest discover -s tests -v
```

Application logs are written to `jersey_auto_tool.log` in the project root.
