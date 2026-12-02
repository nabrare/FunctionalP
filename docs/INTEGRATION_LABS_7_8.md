# Add Labs 7 and 8 to the project you already run

Use Greenhouse_Labs_7_8_Update.zip for your existing project. The separate Greenhouse_Labs_1_8.zip is a complete fresh copy; you do not need both.

1. In the running website terminal press Ctrl+C.
2. Extract the update ZIP into Downloads or another folder OUTSIDE your project.
3. Open the extracted Greenhouse_Labs_7_8_Update folder. Double-click apply_update.bat.
4. Paste your actual project folder path. Choose the folder that contains app, core, data, tests, web and README.md. You previously ran the site from D:\AFunctionalPFolder\greenhouse\greenhouse; use that path if it is still the working project root.
5. The installer backs up replaced files beside your project and preserves .venv and .git. If it finds edits made since the previous package, it stops before copying anything and lists the conflicts for comparison.
6. Open that same project root in VS Code. Run:

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

Expected test result: 102 passed. Open http://127.0.0.1:8000, then press Ctrl+F5 to reload JavaScript. Go to Async/FRP → Run weekly integration → View weekly report.

No new runtime packages are required. If using the COMPLETE fresh project instead, its ZIP excludes .venv. Create it once:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
```

If double-clicking cannot find Python, open the update folder in a terminal and run `py apply_update.py`, or launch that script using the full path to your existing .venv's python.exe.

Manual installation: back up your project, then copy the CONTENTS of the update's files folder into the existing project root and replace matching files. Do not copy the files folder itself into the project. Keep your existing environment and Git directory.

The update has not been pushed to GitHub. The explanation is in docs/LABS_7_8_EXPLANATION.md and its phone-friendly HTML copy. Older guides describe their previous snapshots.
