# Add Labs 5–7 to your existing project

1. Stop the server with **Ctrl+C**. Keep your existing project and `.venv`.
2. Extract **Greenhouse_Labs_5_6_7_Update.zip** to a separate folder, for example Downloads. Do not extract the update inside your project.
3. Open the extracted update folder and double-click **apply_update.bat**. Paste your project path when asked:
   `D:\AFunctionalPFolder\greenhouse`
4. The installer checks that files match the ZIP you uploaded, backs up overwritten files beside your project, and copies in the update. It leaves `.venv`, `.git` and unchanged files alone. If you changed a file since uploading it, it stops and names the conflict; keep that work and compare before replacing it.
5. In VS Code open the existing greenhouse folder and run:

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

The tests should show **71 passed**. Open http://127.0.0.1:8000 and press **Ctrl+F5** to refresh cached JavaScript. Stop the server with Ctrl+C.

If the installer cannot find Python, open its folder in a VS Code terminal and run `py apply_update.py`. If `py` is unavailable, run your existing environment's Python with the full path to `apply_update.py`.

Manual alternative: copy everything **inside** the update's `files` folder into your existing project root (the folder with `README.md`, `app`, `core`, `web` and `tests`). Replace matching files after keeping a backup. Do not put `files` itself inside the project.

The separate **Greenhouse_Labs_1_7.zip** is the complete clean project. You do not need both packages. It excludes your computer-specific virtual environment; for a fresh copy create `.venv` and install `requirements-dev.txt` as described in README.

No new runtime dependency is needed. If your environment lacks a tool, install the existing development requirements:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
```

After checking locally, you may commit and push your changes using your usual Git workflow. The update does not publish anything to GitHub.
