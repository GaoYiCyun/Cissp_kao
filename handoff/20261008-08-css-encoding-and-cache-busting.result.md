## Result
- Fixed `styles.css` by removing the duplicated UTF-16 block containing NUL bytes and ensuring pure UTF-8 without BOM.
- Appended cache-busting logic to `scripts/update_all_stores.py` to append SHA-256 hashes to `styles.css`, `quiz-core.js`, and `script.js` inside `index.html`.
- Also made `update_all_stores.py` copy the updated files to `dist_static/`.
- Re-ran `update_all_stores.py` to sync `dist_static/`.
- All checks (`check_08_assets.py`, `check_07_scenario_sets.py`, `check_03_figures.py`) and JS tests passed successfully.
