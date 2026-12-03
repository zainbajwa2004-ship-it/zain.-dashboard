
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(
    page_title="Fat Mass Index (FMI) Calculator",
    page_icon="📊",
    layout="wide",
)

st.title("Fat Mass Index (FMI) Calculator")
st.caption(
    "Calculate Fat Mass Index (Fat Mass in kg / Height in m²), "
    "track entries, and compare against general reference ranges."
)

# Initialize session history for dashboard tracking
if "fmi_history" not in st.session_state:
    st.session_state.fmi_history = []


def classify_fmi(fmi: float, sex: str) -> tuple[str, str]:
    """Return a general classification label and guidance note based on FMI."""
    if sex == "Male":
        if fmi < 3.0:
            return "Low / Essential", "Below typical male reference range; check with a clinician if unintended."
        elif fmi <= 6.0:
            return "Normal", "Within typical healthy male FMI range."
        elif fmi <= 9.0:
            return "Excess Fat", "Moderately elevated fat mass relative to height."
        else:
            return "High Fat Mass", "Significantly elevated fat mass; consider structured lifestyle or medical guidance."
    else:
        if fmi < 5.0:
            return "Low / Essential", "Below typical female reference range; check with a clinician if unintended."
        elif fmi <= 9.0:
            return "Normal", "Within typical healthy female FMI range."
        elif fmi <= 13.0:
            return "Excess Fat", "Moderately elevated fat mass relative to height."
        else:
            return "High Fat Mass", "Significantly elevated fat mass; consider structured lifestyle or medical guidance."


with st.sidebar:
    st.header("Inputs")
    unit_system = st.radio("Units", ["Metric (kg, cm)", "Imperial (lb, in)"], horizontal=True)
    sex = st.selectbox("Sex (for reference ranges)", ["Male", "Female"])

    if unit_system == "Metric (kg, cm)":
        weight_kg = st.number_input("Weight (kg)", min_value=20.0, max_value=350.0, value=75.0, step=0.5)
        height_cm = st.number_input("Height (cm)", min_value=100.0, max_value=250.0, value=175.0, step=0.5)
        height_m = height_cm / 100.0
    else:
        weight_lb = st.number_input("Weight (lb)", min_value=45.0, max_value=770.0, value=165.0, step=1.0)
        height_in = st.number_input("Height (in)", min_value=39.0, max_value=98.0, value=69.0, step=0.5)
        weight_kg = weight_lb * 0.45359237
        height_m = height_in * 0.0254

    input_method = st.radio(
        "Body Fat Source",
        ["Known Body Fat % (DEXA / Bioimpedance)", "Estimate Body Fat % (Deurenberg / BMI formula)"],
    )

    age = st.number_input("Age (years)", min_value=18, max_value=100, value=25, step=1)

    bmi = weight_kg / (height_m ** 2)
    sex_flag = 1 if sex == "Male" else 0

    if input_method.startswith("Known"):
        body_fat_pct = st.slider("Body Fat Percentage (%)", min_value=3.0, max_value=60.0, value=20.0, step=0.5)
    else:
        # Adult Deurenberg estimation formula: BF% = (1.20 * BMI) + (0.23 * Age) - (10.8 * sex_flag) - 5.4
        estimated_bf = (1.20 * bmi) + (0.23 * age) - (10.8 * sex_flag) - 5.4
        body_fat_pct = max(3.0, min(60.0, round(estimated_bf, 1)))
        st.info(f"Estimated Body Fat %: **{body_fat_pct:.1f}%** (from BMI & age)")

# Core calculations
fat_mass_kg = weight_kg * (body_fat_pct / 100.0)
lean_mass_kg = weight_kg - fat_mass_kg
fmi = fat_mass_kg / (height_m ** 2)
ffmi = lean_mass_kg / (height_m ** 2)  # Fat-Free Mass Index for context

category, note = classify_fmi(fmi, sex)

# Top KPI metrics
col1, col2, col3, col4 = st.columns(4)
col1.metric("Fat Mass Index (FMI)", f"{fmi:.2f} kg/m²", category)
col2.metric("Fat Mass", f"{fat_mass_kg:.1f} kg", f"{body_fat_pct:.1f}% body fat")
col3.metric("Fat-Free Mass Index", f"{ffmi:.2f} kg/m²", f"{lean_mass_kg:.1f} kg lean")
col4.metric("BMI", f"{bmi:.1f} kg/m²")

st.write(f"**Interpretation:** {note}")

if st.button("Save Reading to Session Log", type="primary"):
    st.session_state.fmi_history.append(
        {
            "Sex": sex,
            "Age": age,
            "Weight (kg)": round(weight_kg, 1),
            "Height (m)": round(height_m, 2),
            "BF (%)": round(body_fat_pct, 1),
            "Fat Mass (kg)": round(fat_mass_kg, 2),
            "FMI": round(fmi, 2),
            "FFMI": round(ffmi, 2),
            "Category": category,
        }
    )
    st.success("Reading saved to session log.")

st.divider()

# Visual gauge & reference comparison
left_col, right_col = st.columns([1, 1])

with left_col:
    st.subheader("FMI Gauge")
    max_gauge = 18.0 if sex == "Male" else 22.0
    gauge = go.Figure(
        go.Indicator(
            mode="gauge+number",
            value=fmi,
            number={"suffix": " kg/m²", "valueformat": ".2f"},
            title={"text": f"{sex} FMI"},
            gauge={
                "axis": {"range": [0, max_gauge]},
                "bar": {"color": "#1f77b4"},
                "steps": (
                    [
                        {"range": [0, 3.0], "color": "#dbeafe"},
                        {"range": [3.0, 6.0], "color": "#dcfce7"},
                        {"range": [6.0, 9.0], "color": "#fef9c3"},
                        {"range": [9.0, max_gauge], "color": "#fee2e2"},
                    ]
                    if sex == "Male"
                    else [
                        {"range": [0, 5.0], "color": "#dbeafe"},
                        {"range": [5.0, 9.0], "color": "#dcfce7"},
                        {"range": [9.0, 13.0], "color": "#fef9c3"},
                        {"range": [13.0, max_gauge], "color": "#fee2e2"},
                    ]
                ),
            },
        )
    )
    gauge.update_layout(height=300, margin=dict(l=20, r=20, t=40, b=20))
    st.plotly_chart(gauge, use_container_width=True)

with right_col:
    st.subheader("General FMI Reference Guide")
    if sex == "Male":
        ref_df = pd.DataFrame(
            {
                "Range (kg/m²)": ["< 3.0", "3.0 – 6.0", "6.1 – 9.0", "> 9.0"],
                "Classification": ["Low / Essential", "Normal", "Excess Fat", "High Fat Mass"],
            }
        )
    else:
        ref_df = pd.DataFrame(
            {
                "Range (kg/m²)": ["< 5.0", "5.0 – 9.0", "9.1 – 13.0", "> 13.0"],
                "Classification": ["Low / Essential", "Normal", "Excess Fat", "High Fat Mass"],
            }
        )
    st.dataframe(ref_df, use_container_width=True, hide_index=True)
    st.caption(
        "Reference bands are general wellness guides and vary by age, ethnicity, and measurement method."
    )

# Session history table and CSV export
if st.session_state.fmi_history:
    st.divider()
    st.subheader("Session Log")
    history_df = pd.DataFrame(st.session_state.fmi_history)
    st.dataframe(history_df, use_container_width=True, hide_index=True)

    csv_data = history_df.to_csv(index=False).encode("utf-8")
    st.download_button(
        label="Download Session Log (CSV)",
        data=csv_data,
        file_name="fmi_session_log.csv",
        mime="text/csv",
    )
