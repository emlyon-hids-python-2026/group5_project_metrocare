from dataclasses import dataclass
from io import BytesIO
from pathlib import Path
from zipfile import BadZipFile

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
    gender_counts: pd.Series
    department_counts: pd.Series
    graphs: dict[str, bytes]


def load_data(data_dir: Path) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Load both parts of the hospital visits and the gender mapping table."""
    part1 = pd.read_csv(data_dir / "HospitalER-Part1.csv", sep=";")
    part2 = pd.read_csv(data_dir / "HospitalER-Part2.csv", sep=";")
    hospital_mapping = pd.read_excel(data_dir / "Mapping_Table_Hospital.xlsx")
    return part1, part2, hospital_mapping


def load_uploaded_data(
    part1_content: bytes,
    part2_content: bytes,
    mapping_content: bytes,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Parse uploaded CSV files and Excel gender mapping."""
    part1 = pd.read_csv(BytesIO(part1_content), sep=";")
    part2 = pd.read_csv(BytesIO(part2_content), sep=";")
    hospital_mapping = pd.read_excel(BytesIO(mapping_content))
    return part1, part2, hospital_mapping


def _validate_columns(df: pd.DataFrame, required: set[str], label: str) -> None:
    missing = sorted(required.difference(df.columns))
    if missing:
        raise ValueError(f"{label} is missing required columns: {', '.join(missing)}")


def consolidate(
    part1: pd.DataFrame, part2: pd.DataFrame, hospital_mapping: pd.DataFrame
) -> pd.DataFrame:
    """Combine the visits and add readable gender labels."""
    _validate_columns(part1, VISIT_COLUMNS, "Hospital visit part 1")
    _validate_columns(part2, VISIT_COLUMNS, "Hospital visit part 2")
    _validate_columns(hospital_mapping, MAPPING_COLUMNS, "Gender mapping")

    gender_alias = {"MALE": "M", "FEMALE": "F"}

    patients = pd.concat([part1, part2], ignore_index=True)
    patients["patient_gender"] = (
        patients["patient_gender"]
        .astype("string")
        .str.strip()
        .str.upper()
        .replace(gender_alias)
    )

    mapping_normalized = hospital_mapping.copy()
    mapping_normalized["patient_gender"] = (
        mapping_normalized["patient_gender"].astype("string").str.strip().str.upper()
    )

    df_final = patients.merge(
        mapping_normalized,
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
    """Return row and column counts for the source and final datasets."""
    return pd.DataFrame(
        {
            "dataset": list(datasets),
            "nb_lines": [df.shape[0] for df in datasets.values()],
            "nb_columns": [df.shape[1] for df in datasets.values()],
        }
    )


def visits_by_gender(df: pd.DataFrame) -> pd.Series:
    return df["patient_gender"].value_counts().reindex(["M", "F", "NC"], fill_value=0)


def visits_by_department(df: pd.DataFrame) -> pd.Series:
    return df["department_referral"].fillna("No referral").value_counts()


def answer_business_questions(df: pd.DataFrame) -> dict[str, object]:
    """Answer the operational team's questions about hospital visits."""
    department_counts = df["department_referral"].dropna().value_counts().head(3)

    return {
        "How many visits were there at the hospital": len(df),
        "How many visits per gender (M / F)": visits_by_gender(df).to_dict(),
        "What are the top 3 departments by number of visits": (
            department_counts.to_dict()
        ),
        "What is the average patient satisfaction (score out of 20)": (
            df["patient_sat_score_on_20"].mean()
        ),
        "What is the average patient waiting time": df["patient_waittime"].mean(),
    }


def _bar_chart_png(series: pd.Series, title: str, x_label: str) -> bytes:
    fig, ax = plt.subplots(figsize=(9, 5))
    series.plot.bar(ax=ax, rot=30)
    ax.set_title(title)
    ax.set_xlabel(x_label)
    ax.set_ylabel("Number of visits")
    fig.tight_layout()

    image = BytesIO()
    fig.savefig(image, format="png", dpi=150, bbox_inches="tight")
    plt.close(fig)
    return image.getvalue()


def make_graphs(df: pd.DataFrame) -> dict[str, bytes]:
    """Create reusable PNG charts for gender and department visit counts."""
    return {
        "visits_per_gender.png": _bar_chart_png(
            visits_by_gender(df), "Number of visits per gender", "Gender"
        ),
        "visits_per_department.png": _bar_chart_png(
            visits_by_department(df),
            "Number of visits per department",
            "Department",
        ),
    }


def build_analysis(
    part1: pd.DataFrame,
    part2: pd.DataFrame,
    hospital_mapping: pd.DataFrame,
    dataset_names: tuple[str, str, str] = (
        "HospitalER-Part1.csv",
        "HospitalER-Part2.csv",
        "Mapping_Table_Hospital.xlsx",
    ),
) -> AnalysisResult:
    """Build the tables and graphs shared by batch and Streamlit workflows."""
    df_final = consolidate(part1, part2, hospital_mapping)
    df_shapes = compute_shapes(
        {
            dataset_names[0]: part1,
            dataset_names[1]: part2,
            dataset_names[2]: hospital_mapping,
            "final dataset": df_final,
        }
    )

    return AnalysisResult(
        final_dataset=df_final,
        dataset_shapes=df_shapes,
        final_columns=pd.DataFrame({"column_name": df_final.columns}),
        first_5_rows=df_final.head(5),
        last_5_rows=df_final.tail(5),
        statistical_description=df_final.describe(include="all"),
        business_answers=pd.DataFrame(
            list(answer_business_questions(df_final).items()),
            columns=["Question", "Answer"],
        ),
        gender_counts=visits_by_gender(df_final).rename_axis("gender"),
        department_counts=visits_by_department(df_final).rename_axis("department"),
        graphs=make_graphs(df_final),
    )


def export_analysis(path: Path | BytesIO, result: AnalysisResult) -> None:
    """Export analysis tables and both PNG charts into an Excel workbook."""
    gender_table = result.gender_counts.rename("visits").reset_index()
    department_table = result.department_counts.rename("visits").reset_index()

    with pd.ExcelWriter(path) as writer:
        result.dataset_shapes.to_excel(writer, sheet_name="dataset_shapes", index=False)
        result.final_columns.to_excel(writer, sheet_name="final_columns", index=False)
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
        for index, (filename, image_data) in enumerate(result.graphs.items()):
            row = 1 + index * 28
            graph_sheet.cell(row=row, column=1, value=filename)
            graph_sheet.add_image(Image(BytesIO(image_data)), f"A{row + 1}")


def _excel_bytes(df: pd.DataFrame) -> bytes:
    output = BytesIO()
    df.to_excel(output, index=False)
    return output.getvalue()


def main() -> None:
    """Run the analysis locally and write Excel and PNG deliverables."""
    part1, part2, hospital_mapping = load_data(DATA_DIR)
    result = build_analysis(part1, part2, hospital_mapping)

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    result.final_dataset.to_excel(OUTPUT_DIR / "hospital_final.xlsx", index=False)
    export_analysis(OUTPUT_DIR / "hospital_analysis.xlsx", result)
    for filename, image_data in result.graphs.items():
        (OUTPUT_DIR / filename).write_bytes(image_data)

    print(result.dataset_shapes.to_string(index=False))
    print("\nBusiness questions")
    print(result.business_answers.to_string(index=False))
    print(f"\nAnalysis exported to {OUTPUT_DIR}")


def streamlit_app() -> None:
    """Render the upload-and-analyze prototype for Streamlit."""
    import streamlit as st

    st.set_page_config(page_title="Metrocare Visit Analysis", layout="wide")
    st.title("Metrocare hospital visit analysis")
    st.write(
        "Upload both semicolon-delimited visit CSV files and the gender mapping "
        "Excel workbook to generate the analysis."
    )

    part1_file = st.file_uploader("Hospital visit part 1 (CSV)", type=["csv"])
    part2_file = st.file_uploader("Hospital visit part 2 (CSV)", type=["csv"])
    mapping_file = st.file_uploader("Gender mapping (Excel)", type=["xlsx"])

    uploads_ready = all((part1_file, part2_file, mapping_file))
    if (
        st.button("Analyze uploaded data", disabled=not uploads_ready)
        and part1_file is not None
        and part2_file is not None
        and mapping_file is not None
    ):
        st.session_state.pop("analysis_result", None)
        try:
            part1, part2, hospital_mapping = load_uploaded_data(
                part1_file.getvalue(),
                part2_file.getvalue(),
                mapping_file.getvalue(),
            )
            result = build_analysis(
                part1,
                part2,
                hospital_mapping,
                (
                    part1_file.name,
                    part2_file.name,
                    mapping_file.name,
                ),
            )
        except (
            BadZipFile,
            ImportError,
            KeyError,
            OSError,
            UnicodeError,
            ValueError,
            pd.errors.ParserError,
        ) as error:
            st.error(f"Could not analyze these files: {error}")
        else:
            st.session_state["analysis_result"] = result

    result = st.session_state.get("analysis_result")
    if result is None:
        st.info("Upload all three files, then select Analyze uploaded data.")
        return

    st.subheader("Business questions")
    st.dataframe(result.business_answers, use_container_width=True, hide_index=True)

    st.subheader("Visit count graphs")
    gender_column, department_column = st.columns(2)
    with gender_column:
        st.image(result.graphs["visits_per_gender.png"], use_container_width=True)
    with department_column:
        st.image(
            result.graphs["visits_per_department.png"],
            use_container_width=True,
        )

    st.subheader("Technical analysis")
    st.dataframe(result.dataset_shapes, use_container_width=True, hide_index=True)
    st.dataframe(
        result.statistical_description,
        use_container_width=True,
    )
    with st.expander("Final dataset preview"):
        st.write("First five rows")
        st.dataframe(result.first_5_rows, use_container_width=True, hide_index=True)
        st.write("Last five rows")
        st.dataframe(result.last_5_rows, use_container_width=True, hide_index=True)

    workbook = BytesIO()
    export_analysis(workbook, result)
    st.download_button(
        "Download analysis workbook",
        data=workbook.getvalue(),
        file_name="hospital_analysis.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
    st.download_button(
        "Download final dataset",
        data=_excel_bytes(result.final_dataset),
        file_name="hospital_final.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
    for filename, image_data in result.graphs.items():
        st.download_button(
            f"Download {filename}",
            data=image_data,
            file_name=filename,
            mime="image/png",
        )


if __name__ == "__main__":
    import sys

    if "--batch" in sys.argv:
        main()
    elif "streamlit" not in sys.modules:
        main()
    else:
        streamlit_app()
