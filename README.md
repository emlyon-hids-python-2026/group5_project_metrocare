# Metrocare hospital visit analysis

The analysis script consolidates the two hospital visit CSV files with the
gender mapping workbook, answers the technical and business questions, and
exports charts and tables.

## Run locally

Start the Streamlit upload interface:

```powershell
uv run streamlit run scripts/03_Metrocare_functions.py
```

Upload both semicolon-delimited visit CSV files and the gender mapping `.xlsx`
file. The interface displays the analysis and provides downloads for the final
dataset, Excel workbook, and both PNG charts.

To run the analysis on the files in `data/` and save outputs under
`data/output_v3/`:

```powershell
uv run python scripts/03_Metrocare_functions.py --batch
```

## Deploy on Streamlit Community Cloud

Push this repository to GitHub, then create a Streamlit app and select the
repository and branch. Set the main file path to
`scripts/03_Metrocare_functions.py`. The project dependencies are declared in
`pyproject.toml`. After deployment, users can upload their own input files;
the app processes them in memory and offers the generated files as downloads.
