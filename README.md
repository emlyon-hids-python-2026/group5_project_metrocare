# Metrocare Hospital Data Analysis

This project combines the Metrocare hospital visit data, maps patient gender
codes to readable descriptions, answers the technical and business questions,
and exports the analysis to Excel and PNG files.

## Project structure

```text
data/
  HospitalER-Part1.csv
  HospitalER-Part2.csv
  Mapping_Table_Hospital.xlsx
  output_v1/
notebooks/
  Metrocare.ipynb
scripts/
  Metrocare_cell.py
  download_data.py
```

The two CSV files are semicolon-delimited. The Excel mapping table provides the
`patient_gender_description` values joined on `patient_gender`.

## Requirements

- Python 3.14 or newer
- [uv](https://docs.astral.sh/uv/)
- Internet access if the sample data needs to be downloaded

The project dependencies are declared in `pyproject.toml`.

## Setup

From the project root:

```powershell
uv sync
```

To download the data files from the course repository, run:

```powershell
uv run python scripts/download_data.py
```

The download script saves files to `data/` and overwrites files with the same
names.

## Run the analysis

Run the main Python script from the project root:

```powershell
uv run python scripts/Metrocare_cell.py
```

The script:

1. Loads both hospital CSV files and the gender mapping workbook.
2. Concatenates the visit records.
3. Merges the gender description into the combined dataset.
4. Checks that no rows or gender mappings were lost.
5. Calculates technical and business metrics.
6. Exports charts and analysis tables.

The script can also be run from VS Code's Interactive Window or from
`scripts/` or `notebooks/`, because it locates the project root automatically.

## Notebook

Open [notebooks/Metrocare.ipynb](notebooks/Metrocare.ipynb) in VS Code or Jupyter
and run all cells. Select the project's `.venv` as the Python and notebook
kernel environment.

```powershell
code .
```

## Generated outputs

The analysis script writes the following files to `data/output_v1/`:

| File | Contents |
| --- | --- |
| `hospital_final.xlsx` | Combined visit data with gender descriptions |
| `hospital_analysis.xlsx` | Dataset shapes, descriptions, technical/business answers, and embedded charts |
| `visits_per_gender.png` | Visits grouped by gender |
| `visits_per_department.png` | Visits grouped by department |

The existing `data/output_v2/` and `data/output_v3/` directories are
additional historical output locations; the current script uses
`data/output_v1/`.

## Analysis questions

The script answers data-team questions about dataset dimensions, column names,
the first and last rows, and statistical descriptions. It also answers
operational questions about total visits, visits per gender, the top three
departments, average satisfaction score, and average waiting time.
