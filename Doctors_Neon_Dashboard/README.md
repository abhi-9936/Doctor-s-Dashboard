# MediPulse | Doctors Dashboard

A Streamlit hospital analytics dashboard built from the supplied `hims.db` SQLite database and the Doctors Dashboard EDA notebook.

## Project structure

- `app.py` — Streamlit frontend, dark/neon styling, interactive Plotly charts.
- `backend.py` — SQLite loading, data preparation, filters, KPI calculations, category summaries and EDA functions.
- `hims.db` — source SQLite database.
- `Doctors_Dashboard_EDA_source.ipynb` — supplied notebook retained as the analysis reference.

## Run on Windows (VS Code terminal)

Open this folder in VS Code, then run:

```powershell
python -m venv .venv
.venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
python -m streamlit run app.py
```

Open the local URL printed in the terminal (normally `http://localhost:8501`).

## Dashboard sections

1. Executive snapshot KPIs.
2. Patient demographics, clinical profile and hospital operations tabs.
3. India patient footprint map (state markers use approximate state-centre coordinates and work without downloading GeoJSON).
4. Department → Allergy interactive Sunburst.
5. Full category explorer.
6. Statistical EDA: histogram, box plot, IQR fences, outlier counts, summary statistics and correlation heatmap.
7. Data quality: missing values, duplicates and column profile.

## Privacy

The backend reads patient rows for aggregate analysis, but the dashboard does not display patient names, contact details, Aadhaar/policy identifiers or doctor passwords. Do not publish the database publicly because it contains sensitive records.

## Notes

- Map markers are approximate geographic state-centre locations, not filled state-boundary polygons.
- The map consolidates variants such as `Delhi` and `delhi` into one marker.
- The database currently contains 1,003 unique patient records. KPI values update with the sidebar filters.
