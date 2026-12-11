"""MetroCare - Virtual Hospital.

Function-based analysis pipeline adapted from the VitaCheck diabetes script
to the Metrocare hospital datasets.

Run from the project root:

    uv run scripts/Metrocare_final.py
"""

from dataclasses import dataclass
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from openpyxl.drawing.image import Image


DATA_DIR = Path(__file__).resolve().parent.parent / "data"
OUTPUT_DIR = DATA_DIR / "output_v3"

VISIT_COLUMNS = {
    "date",
    "patient_id",
    "patient_gender",
    "patient_birthday_year",
    "date_year_admission",
    "date_year_birthday",
    "patient_sat_score_on_20",
    "patient_first_inital",
    "patient_last_name",
    "patient_race",
    "patient_admin_flag",
    "patient_waittime",
    "department_referral",
}
MAPPING_COLUMNS = {"patient_gender", "patient_gender_description"}


@dataclass
class AnalysisResult:
    final_dataset: pd.DataFrame
    dataset_shapes: pd.DataFrame
    final_columns: pd.DataFrame
    first_5_rows: pd.DataFrame
    last_5_rows: pd.DataFrame
    statistical_description: pd.DataFrame
    business_answers: pd.DataFrame
    graphs: list[Path]


def load_data(data_dir: Path) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Load the two hospital visit CSV parts and the gender mapping workbook."""
    part1 = pd.read_csv(data_dir / "HospitalER-Part1.csv", sep=";")
    part2 = pd.read_csv(data_dir / "HospitalER-Part2.csv", sep=";")
    gender_mapping = pd.read_excel(data_dir / "Mapping_Table_Hospital.xlsx")
    return part1, part2, gender_mapping


def _validate_columns(
    df: pd.DataFrame, required: set[str], label: str
) -> None:
    missing = sorted(required.difference(df.columns))
    if missing:
        raise ValueError(f"{label} is missing required columns: {', '.join(missing)}")


def consolidate(
    part1: pd.DataFrame,
    part2: pd.DataFrame,
    gender_mapping: pd.DataFrame,
) -> pd.DataFrame:
    """Concatenate both visit files and merge readable gender descriptions."""
    _validate_columns(part1, VISIT_COLUMNS, "HospitalER-Part1")
    _validate_columns(part2, VISIT_COLUMNS, "HospitalER-Part2")
    _validate_columns(gender_mapping, MAPPING_COLUMNS, "Gender mapping")

    patients = pd.concat([part1, part2], ignore_index=True)
    patients["patient_gender"] = (
        patients["patient_gender"]
        .astype("string")
        .str.strip()
        .str.upper()
        .replace({"MALE": "M", "FEMALE": "F"})
    )

    mapping = gender_mapping.copy()
    mapping["patient_gender"] = (
        mapping["patient_gender"].astype("string").str.strip().str.upper()
    )

    df_final = patients.merge(
        mapping,
        on="patient_gender",
        how="left",
        validate="many_to_one",
    )

    if len(df_final) != len(patients):
        raise ValueError("The gender mapping changed the number of visit rows.")
    if df_final["patient_gender_description"].isna().any():
        raise ValueError("Some patient_gender codes are missing from the mapping.")
    return df_final


def compute_shapes(datasets: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Return the number of rows and columns for each dataset."""
    return pd.DataFrame(
        {
            "dataset": list(datasets),
            "nb_lines": [df.shape[0] for df in datasets.values()],
            "nb_columns": [df.shape[1] for df in datasets.values()],
        }
    )


def visits_by_gender(df: pd.DataFrame) -> pd.Series:
    """Count visits by gender, including zero-count known categories."""
    return df["patient_gender_description"].value_counts()


def visits_by_department(df: pd.DataFrame) -> pd.Series:
    """Count visits by department referral."""
    return df["department_referral"].fillna("No referral").value_counts()


def answer_business_questions(df: pd.DataFrame) -> dict[str, object]:
    """Answer the five Metrocare operational-team questions."""
    department_counts = visits_by_department(df).head(3)

    return {
        "How many visits were there at the hospital": len(df),
        "How many visits per gender (M / F)": visits_by_gender(df).to_dict(),
        "What are the top 3 departments with the most number of visits": (
            department_counts.to_dict()
        ),
        "What is the average patient satisfaction (score out of 20)": (
            df["patient_sat_score_on_20"].mean()
        ),
        "What is the average patient waiting time": df["patient_waittime"].mean(),
    }


def save_bar_chart(
    series: pd.Series,
    title: str,
    x_label: str,
    path: Path,
) -> Path:
    """Save one bar chart as a PNG file."""
    fig, ax = plt.subplots(figsize=(9, 5))
    series.plot.bar(ax=ax, rot=30)
    ax.set_title(title)
    ax.set_xlabel(x_label)
    ax.set_ylabel("Number of visits")
    fig.tight_layout()
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    return path


def make_graphs(df: pd.DataFrame, output_dir: Path) -> list[Path]:
    """Create gender and department visit-count graphs."""
    return [
        save_bar_chart(
            visits_by_gender(df),
            "Number of visits per gender",
            "Gender",
            output_dir / "visits_per_gender.png",
        ),
        save_bar_chart(
            visits_by_department(df),
            "Number of visits per department",
            "Department",
            output_dir / "visits_per_department.png",
        ),
    ]


def build_analysis(
    part1: pd.DataFrame,
    part2: pd.DataFrame,
    gender_mapping: pd.DataFrame,
    output_dir: Path,
) -> AnalysisResult:
    """Build all datasets, tables, answers, and graphs."""
    df_final = consolidate(part1, part2, gender_mapping)
    dataset_shapes = compute_shapes(
        {
            "HospitalER-Part1.csv": part1,
            "HospitalER-Part2.csv": part2,
            "Mapping_Table_Hospital.xlsx": gender_mapping,
            "final dataset": df_final,
        }
    )

    dict_analysis = {
        "How many lines are in HospitalER-Part1.csv": len(part1),
        "How many lines are in HospitalER-Part2.csv": len(part2),
        "How many lines are in Mapping_Table_Hospital.xlsx": len(gender_mapping),
        "How many lines are exact duplicates": df_final.duplicated().sum(),
        **answer_business_questions(df_final),
    }

    return AnalysisResult(
        final_dataset=df_final,
        dataset_shapes=dataset_shapes,
        final_columns=pd.DataFrame({"column_name": df_final.columns}),
        first_5_rows=df_final.head(5),
        last_5_rows=df_final.tail(5),
        statistical_description=df_final.describe(include="all"),
        business_answers=pd.DataFrame(
            list(dict_analysis.items()),
            columns=["Question", "Answer"],
        ),
        graphs=make_graphs(df_final, output_dir),
    )


def export_analysis(path: Path, result: AnalysisResult) -> None:
    """Export every analysis table and graph into one Excel workbook."""
    gender_table = visits_by_gender(result.final_dataset).rename(
        "visits"
    ).reset_index()
    department_table = visits_by_department(result.final_dataset).rename(
        "visits"
    ).reset_index()

    with pd.ExcelWriter(path, engine="openpyxl") as writer:
        result.dataset_shapes.to_excel(
            writer, sheet_name="dataset_shapes", index=False
        )
        result.final_columns.to_excel(
            writer, sheet_name="final_columns", index=False
        )
        result.first_5_rows.to_excel(writer, sheet_name="first_5_rows", index=False)
        result.last_5_rows.to_excel(writer, sheet_name="last_5_rows", index=False)
        result.statistical_description.to_excel(
            writer, sheet_name="statistical_description"
        )
        result.business_answers.to_excel(
            writer, sheet_name="business_questions", index=False
        )
        gender_table.to_excel(writer, sheet_name="visits_by_gender", index=False)
        department_table.to_excel(
            writer, sheet_name="visits_by_department", index=False
        )

        graph_sheet = writer.book.create_sheet("graphs")
        for index, graph in enumerate(result.graphs):
            row = 1 + index * 28
            graph_sheet.cell(row=row, column=1, value=graph.name)
            graph_sheet.add_image(Image(graph), f"A{row + 1}")


def main() -> None:
    """Run the complete local Metrocare analysis pipeline."""
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    part1, part2, gender_mapping = load_data(DATA_DIR)
    result = build_analysis(part1, part2, gender_mapping, OUTPUT_DIR)

    result.final_dataset.to_excel(
        OUTPUT_DIR / "hospital_final.xlsx", index=False
    )
    export_analysis(OUTPUT_DIR / "hospital_analysis.xlsx", result)

    print(result.dataset_shapes.to_string(index=False))
    print("\nTechnical and business analysis")
    print(result.business_answers.to_string(index=False))
    print(f"\nAnalysis exported to {OUTPUT_DIR}")


if __name__ == "__main__":
    main()