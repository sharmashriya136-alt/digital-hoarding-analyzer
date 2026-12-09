# Digital Hoarding Analyzer

**Author:** Shriya Sharma  
**Course:** CS210 — Data Management for Data Science, Rutgers University–New Brunswick, Fall 2026

## Overview

A local Streamlit application that uses file metadata and a trained Random Forest classifier to identify potential digital clutter. It scans the current user's Downloads, Desktop and Documents folders, checks potential exact duplicates using SHA-256, and presents file-level recommendations, storage summaries, search, filters and CSV export. It never automatically deletes files.

## Project files

| File | Purpose |
|---|---|
| `app.py` | Streamlit application |
| `digital_clutter_model.joblib` | Trained preprocessing and classification pipeline |
| `requirements.txt` | Python dependencies |
| `Digital_Hoarding.ipynb` | Original research and model development notebook |
| `digital_hoarding.db` | Research SQLite database |
| `manual_labels.csv` | Manually labeled research data |
| `README.md` | Setup and usage instructions |

Only the application, model and dependencies are needed to run the website. The research database, labels and notebook are not required at runtime. Review research files for sensitive metadata before sharing.

## Installation

1. Install Python in a version compatible with the supplied dependencies.
2. Place `app.py`, `digital_clutter_model.joblib` and `requirements.txt` in the same folder.
3. Open a terminal in that folder.
4. Create and activate a virtual environment (recommended).

macOS / Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

Windows (Command Prompt):

```bat
py -m venv .venv
.venv\Scripts\activate.bat
python -m pip install -r requirements.txt
```

Use the scikit-learn version used to train the supplied model; serialized models are not guaranteed to work across versions. Only load the trusted model supplied with this project.

## Run the application

```bash
python -m streamlit run app.py --server.address 127.0.0.1
```

Open http://localhost:8501 in a browser if it does not open automatically. Keep the terminal running. Press Ctrl+C to stop the server.

## Usage

1. Select Downloads, Desktop and/or Documents in the sidebar.
2. Click **Scan files** and wait for processing.
3. Inspect file counts and storage charts.
4. Search filenames or filter by category and recommendation.
5. Optionally export filtered results as CSV.
6. Manually review any flagged files before taking action.

| Model clutter score | Recommendation |
|---|---|
| Below 0.50 | Keep |
| 0.50 to below 0.75 | Review |
| 0.75 or above | Clutter |

Scores are model estimates, not guarantees of safe deletion. Duplicate detection is limited to the selected folders.

## Research results

The original research scan collected 36,513 files, of which 927 remained after cleaning. A subset of 200 files was manually labeled. Logistic Regression, Decision Tree and Random Forest were compared using group-aware validation. The optimized Random Forest achieved 81.14% cross-validation accuracy, 84.27% cross-validation F1, 75% held-out accuracy (30 of 40 files), and ROC-AUC of 0.8120. A separate live application demonstration analyzed 3,120 files; these predictions were not independently validated.

## Compatibility and troubleshooting

- macOS was used for the demonstration. Windows and Linux have not been comprehensively tested.
- The scanner uses the current user's home directory. Redirected, localized or missing standard folders may not be detected.
- Where creation timestamps are unavailable, the application uses a platform-dependent fallback, which can affect predictions.
- If the model cannot be loaded, check its filename, location and dependency versions.
- If no files appear, check folder locations and permissions. On macOS, the terminal or Python may need permission to access selected folders.
- Large scans may take time; unreadable files and failed hash candidates may be skipped.

## Privacy and limitations

File metadata is processed locally, and candidate duplicate files are read locally to calculate hashes. No personal research dataset is needed to scan another user's files. CSV exports may contain sensitive filenames; review them before sharing. The model was trained on one person's labels and has not been validated across users. It is an advisory tool, not a diagnostic system or an automated deletion utility.
