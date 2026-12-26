# Update Notes — December 26, 2026

Data refresh from the two workbooks dated 12/21/26:
*CS Topic lists and rationales_122126.xlsx* and *MechE Topic lists and rationales_122126.xlsx*.

## Calculus topics (both tracks)

- `Der1` renamed from "Introduction to derivatives" to **"The derivative as a limit"** in the CSVs, both graphs, and the hard-coded names in `app.js` / `meche/app-meche.js`.
- Concept map nodes and edges are unchanged.

## Computer Science

- Same 94 topics and 175 connections.
- Garbled characters in rationales (e.g. `Na√Øve`, `‚Äî`) repaired. They are also present in the workbook; the import script repairs them.

## Mechanical Engineering

All previous rationales are replaced by the workbook's.

| Course | Topics | Connections |
|---|---|---|
| Control Systems (new) | 12 | 53 |
| Dynamics | 12 | 63 |
| Fluid Mechanics | 16 | 67 |
| Heat Transfer (new) | 14 | 55 |
| Mechanics of Materials (new) | 15 | 47 |

- Two Mechanics of Materials topics have no connections yet and are shown disabled, as on the CS site: "Stress-Strain Behavior and Material Properties" and "Equilibrium and Compatibility of Deformable Bodies".
- Downloadable tables are in `resources/MechE-Calc connections_122126/`. The *Retrieval Sources* column is left out. The March tables stay in the repository but are no longer linked.
- *Strength* (1/2) is in the downloadable tables but is not used by the site.

## Refreshing the data next time

```bash
pip install openpyxl
python3 import_excel.py --cs "<CS workbook>.xlsx" --me "<MechE workbook>.xlsx" \
    --me-out "resources/MechE-Calc connections_<MMDDYY>"
```

The script validates everything first and writes nothing if a topic name does not match. It replaces `convert_data.py` for this purpose. If the output folder is new, update the links in `sources.html`. Do not commit the ME workbook: its sources column contains internal reviewer notes.
