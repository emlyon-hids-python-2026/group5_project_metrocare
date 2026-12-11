# %% [markdown]
# METROCARE HOSPITAL DATA ANALYSIS
# Final exam
# %%  Imports
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
from openpyxl.drawing.image import Image

# %% Paths
# Works from the project root (uv run) and from scripts/ or notebooks/ (Interactive Window)
ROOT = Path.cwd() if (Path.cwd() / "data").is_dir() else Path.cwd().parent
DATA_DIR = ROOT / "data"
OUTPUT_DIR = DATA_DIR / "output_v1"
OUTPUT_DIR.mkdir(exist_ok=True)

# %% Load the data
# Load the data
part1 = pd.read_csv(DATA_DIR / "HospitalER-Part1.csv", sep=";")
part2 = pd.read_csv(DATA_DIR / "HospitalER-Part2.csv", sep=";")
patient_mapping = pd.read_excel(DATA_DIR / "Mapping_Table_Hospital.xlsx")

# %% # Concatenation: stack part1 and part2 vertically
patients = pd.concat([part1, part2], ignore_index=True)
print(f"part1: {len(part1)} + part2: {len(part2)} = patients: {len(patients)}")

# %% Merge: add the gender column from the mapping plt.table
df_final = patients.merge(patient_mapping, on="patient_gender", how="left")

# Sanity checks: no line lost, no unknown gender code
assert len(df_final) == len(patients), "The merge changed the number of lines"
assert df_final["patient_gender_description"].notna().all(), (
    "Some gender codes are not in the mapping table"
)
df_final.head()

# %% Export the final dataset to Excel
df_final.to_excel(OUTPUT_DIR / "hospital_final.xlsx", index=False)

# %% Technical questions from the Data Team
# Q1. Number of lines and columns
shapes = {
    "dataset": [
        "HospitalER-Part1.csv",
        "HospitalER-Part2.csv",
        "Mapping_Table_Hospital.xlsx",
        "final dataset",
    ],
    "nb_lines": [
        part1.shape[0],
        part2.shape[0],
        patient_mapping.shape[0],
        df_final.shape[0],
    ],
    "nb_columns": [
        part1.shape[1],
        part2.shape[1],
        patient_mapping.shape[1],
        df_final.shape[1],
    ],
}
df_shapes = pd.DataFrame(shapes)
df_shapes

# %% Q2. Column names
columns = df_final.columns
columns

# %% Q3. Top 5 lines
head = df_final.head(5)
head

# %% Q4. Last 5 lines
tail = df_final.tail(5)
tail

# %% Q5.  statistical description of all the datasets
describe_final = df_final.describe(include="all")
describe_part1 = part1.describe(include="all")
describe_part2 = part2.describe(include="all")
describe_mapping = patient_mapping.describe(include="all")

describe_part1, describe_part2, describe_mapping, describe_final

# %% Q1. Number of visits
nb_visits = len(df_final)
nb_visits

# %% Q2. Number of visits per gender
visits_per_gender = df_final.groupby("patient_gender_description").size()
visits_per_gender


# %% Q3. Top 3 departments with the most visits
top_departments = df_final.groupby("department_referral").size().nlargest(3)
top_departments

# %% Q4. Patient average satisfaction score
sat_score = df_final["patient_sat_score_on_20"].mean()
sat_score

# %% Q5.Patient average waiting time (in minutes)
waiting_time = df_final["patient_waittime"].mean()
waiting_time

# %% Q1. Number of visits per gender
fig, ax = plt.subplots()
df_final["patient_gender_description"].value_counts().plot.bar(
    ax=ax, title="Number of visits per gender", rot=0
)
fig.savefig(OUTPUT_DIR / "visits_per_gender.png", bbox_inches="tight")

# %% Q2. Number of visits per department
fig, ax = plt.subplots()
df_final["department_referral"].value_counts().plot.bar(
    ax=ax, title="Number of visits per department", rot=0
)
ax.tick_params(axis="x", labelsize=7)
fig.savefig(OUTPUT_DIR / "visits_per_department.png", bbox_inches="tight")

# %% Store the answers in a dictionary, then a DataFrame
dict_analysis = {
    "TECHNICAL QUESTIONS FROM THE DATA TEAM": "",
    "1. What is the number of lines and columns in our original datasets and in our final dataset ": df_shapes,
    "2. What are the column names in the final dataset": columns,
    "3. What are the top 5 lines of our dataset": head,
    "4. What are the last 5 lines of our dataset": tail,
    "5. Make a general statistical description of all the datasets": "",
    " Statistical description of the first part of the dataset": describe_part1,
    " Statistical description of the second part of the dataset": describe_part2,
    " Statistical description of the patient mapping": describe_mapping,
    " Statistical description of the final dataset": describe_final,
    "BUSINESS QUESTIONS FROM THE OPERATIONAL TEAM": "",
    "1. How many visits were made to the hospital": nb_visits,
    "2. How many visits were made per gender": visits_per_gender,
    "3. What are the top 3 departments with the most visits": top_departments,
    "4. What is the average patient satisfaction score": sat_score,
    "5. What is the average patient waiting time (in minutes)": waiting_time,
}
df_analysis = pd.DataFrame(list(dict_analysis.items()), columns=["Question", "Answer"])
df_analysis


# %% Export the tables and the graphs into one Excel file, one sheet each
graphs = [
    "visits_per_gender",
    "visits_per_department",
]

with pd.ExcelWriter(OUTPUT_DIR / "hospital_analysis.xlsx") as writer:
    df_shapes.to_excel(writer, sheet_name="technical_q1_shapes", index=False)
    describe_part1.to_excel(
        writer, sheet_name="technical_q5_describe_part1", index=True
    )
    describe_part2.to_excel(
        writer, sheet_name="technical_q5_describe_part2", index=True
    )
    describe_mapping.to_excel(
        writer, sheet_name="technical_q5_describe_mapping", index=True
    )
    describe_final.to_excel(
        writer, sheet_name="technical_q5_describe_final", index=True
    )
    df_analysis.to_excel(writer, sheet_name="tech&bus_questions", index=False)

    sheet = writer.book.create_sheet("graphs")
    for i, name in enumerate(graphs):
        sheet.add_image(Image(OUTPUT_DIR / f"{name}.png"), f"A{1 + 25 * i}")

print(f"Analysis exported to {OUTPUT_DIR}")

# %%
