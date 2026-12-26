# Calculus Connections Explorer — Mechanical Engineering

This folder is the **Mechanical Engineering** variant of the explorer. It uses the same calculus concept map topology as the main (CS) site (`graph_data_meche.json`), with ME courses and topics from `ME topic lists.csv`: Control Systems, Dynamics, Fluid Mechanics, Heat Transfer, and Mechanics of Materials.

- **Local:** serve the repo root and go to `/meche/`.
- **To refresh the data:** run `import_excel.py` (repo root) on the MechE workbook. It rebuilds the topic list, the rationales in `graph_data_meche.json`, and the downloadable tables under `resources/`. See `docs/UPDATE_NOTES_2026-12-26.md`.
