import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go

# ---------------------------------------------------------
# PAGE CONFIGURATION
# ---------------------------------------------------------
st.set_page_config(
    page_title="Apollo Hospital Analytics",
    page_icon="🏥",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ---------------------------------------------------------
# CUSTOM CSS
# ---------------------------------------------------------
st.markdown("""
<style>
    .main { background-color: #f7f9fc; }

    /* KPI metric cards */
    [data-testid="stMetric"] {
        background-color: #17324d;
        border: 1px solid #294b6b;
        padding: 18px;
        border-radius: 12px;
        box-shadow: 0 2px 8px rgba(0, 0, 0, 0.08);
    }

    /* KPI labels, values and delta text */
    [data-testid="stMetricLabel"],
    [data-testid="stMetricLabel"] p,
    [data-testid="stMetricValue"],
    [data-testid="stMetricDelta"] {
        color: #ffffff !important;
    }

    h1, h2, h3 { color: #17324d; }
</style>
""", unsafe_allow_html=True)

st.title("🏥 Apollo Hospital Analytics Dashboard")
st.caption("Interactive analysis of appointments, patients, doctors, revenue and no-shows.")

# ---------------------------------------------------------
# DATA LOADING
# Put both CSV files in the same folder as app.py.
# You can also upload the files from the sidebar.
# ---------------------------------------------------------
@st.cache_data
def load_csv(file):
    return pd.read_csv(file)

def get_data():
    st.sidebar.header("📂 Data Sources")
    appointments_upload = st.sidebar.file_uploader(
        "Upload cleaned appointments CSV", type=["csv"], key="appointments"
    )
    doctors_upload = st.sidebar.file_uploader(
        "Upload cleaned doctors CSV", type=["csv"], key="doctors"
    )

    try:
        if appointments_upload is not None:
            appointments_df = load_csv(appointments_upload)
        else:
            appointments_df = load_csv("cleaned_apollo_appointments.csv")

        if doctors_upload is not None:
            doctors_df = load_csv(doctors_upload)
        else:
            doctors_df = load_csv("cleaned_apollo_doctors.csv")

        return appointments_df.copy(), doctors_df.copy()

    except FileNotFoundError:
        st.error(
            "CSV file not found. Put cleaned_apollo_appointments.csv and "
            "cleaned_apollo_doctors.csv in the same folder as app.py, "
            "or upload both files using the sidebar."
        )
        st.stop()
    except Exception as error:
        st.error(f"Could not load the CSV files: {error}")
        st.stop()

appointments, doctors = get_data()

# ---------------------------------------------------------
# DATA PREPARATION
# ---------------------------------------------------------
required_appointment_columns = [
    "appointment_id", "patient_id", "doctor_id", "appointment_date",
    "appointment_status", "booking_channel", "appointment_type",
    "specialty", "city", "patient_age", "age_group", "patient_gender",
    "revenue_realized", "payment_mode", "no_show_flag", "time_of_day",
    "patient_satisfaction_score", "wait_time_minutes"
]
required_doctor_columns = [
    "doctor_id", "doctor_name", "specialty", "rating", "experience_years"
]

missing_appointments = [
    col for col in required_appointment_columns if col not in appointments.columns
]
missing_doctors = [
    col for col in required_doctor_columns if col not in doctors.columns
]

if missing_appointments or missing_doctors:
    if missing_appointments:
        st.error(f"Missing columns in appointments CSV: {missing_appointments}")
    if missing_doctors:
        st.error(f"Missing columns in doctors CSV: {missing_doctors}")
    st.stop()

appointments["appointment_date"] = pd.to_datetime(
    appointments["appointment_date"], errors="coerce"
)
if "booking_date" in appointments.columns:
    appointments["booking_date"] = pd.to_datetime(
        appointments["booking_date"], errors="coerce"
    )

numeric_appointment_columns = [
    "patient_age", "revenue_realized", "no_show_flag",
    "patient_satisfaction_score", "wait_time_minutes"
]
for col in numeric_appointment_columns:
    appointments[col] = pd.to_numeric(appointments[col], errors="coerce")

if "rating" in doctors.columns:
    doctors["rating"] = pd.to_numeric(doctors["rating"], errors="coerce")
if "experience_years" in doctors.columns:
    doctors["experience_years"] = pd.to_numeric(
        doctors["experience_years"], errors="coerce"
    )

# Use a clean 0/1 no-show flag for calculations.
appointments["no_show_flag"] = appointments["no_show_flag"].fillna(0)

# ---------------------------------------------------------
# SIDEBAR FILTERS
# ---------------------------------------------------------
st.sidebar.divider()
st.sidebar.header("🔎 Dashboard Filters")

filtered = appointments.copy()

valid_dates = filtered["appointment_date"].dropna()
if not valid_dates.empty:
    min_date = valid_dates.min().date()
    max_date = valid_dates.max().date()
    selected_dates = st.sidebar.date_input(
        "Appointment date range",
        value=(min_date, max_date),
        min_value=min_date,
        max_value=max_date
    )
    if isinstance(selected_dates, (tuple, list)) and len(selected_dates) == 2:
        start_date, end_date = selected_dates
        filtered = filtered[
            filtered["appointment_date"].dt.date.between(start_date, end_date)
        ]

def add_multiselect_filter(data, column, label):
    if column in data.columns:
        options = sorted(data[column].dropna().astype(str).unique().tolist())
        selected = st.sidebar.multiselect(
            label, options, default=options, key=f"filter_{column}"
        )
        if selected:
            data = data[data[column].astype(str).isin(selected)]
        else:
            data = data.iloc[0:0]
    return data

filtered = add_multiselect_filter(filtered, "city", "City")
filtered = add_multiselect_filter(filtered, "specialty", "Specialty")
filtered = add_multiselect_filter(filtered, "appointment_status", "Appointment status")
filtered = add_multiselect_filter(filtered, "booking_channel", "Booking channel")

filtered_doctors = doctors[
    doctors["doctor_id"].isin(filtered["doctor_id"].dropna().unique())
].copy()

# ---------------------------------------------------------
# HELPER FUNCTIONS
# ---------------------------------------------------------
def show_empty_message(data):
    if data.empty:
        st.info("No records match the selected filters. Change the sidebar filters.")
        return True
    return False

def money(value):
    if pd.isna(value):
        return "₹0"
    return f"₹{value:,.0f}"

def plot_bar(data, x, y, title, x_title=None, y_title=None, horizontal=False):
    if data.empty:
        st.info("No data available for this chart.")
        return
    if horizontal:
        fig = px.bar(data, x=y, y=x, orientation="h", title=title, text=y)
    else:
        fig = px.bar(data, x=x, y=y, title=title, text=y)
    fig.update_traces(textposition="outside")
    fig.update_layout(
        xaxis_title=x_title or x,
        yaxis_title=y_title or y,
        title_x=0.02,
        height=420,
        margin=dict(l=20, r=20, t=65, b=30)
    )
    st.plotly_chart(fig, use_container_width=True)

# ---------------------------------------------------------
# KPI CALCULATIONS
# ---------------------------------------------------------
total_appointments = len(filtered)
total_doctors = filtered["doctor_id"].nunique()
unique_patients = filtered["patient_id"].nunique()
total_revenue = filtered["revenue_realized"].sum()
average_age = filtered["patient_age"].mean()
no_show_rate = filtered["no_show_flag"].mean() * 100 if total_appointments else 0
average_satisfaction = filtered["patient_satisfaction_score"].mean()
average_wait = filtered["wait_time_minutes"].mean()

# ---------------------------------------------------------
# DASHBOARD TABS
# ---------------------------------------------------------
tabs = st.tabs([
    "📊 Overview",
    "📅 Appointments",
    "🧑 Patients",
    "👨‍⚕️ Doctors",
    "💰 Revenue",
    "⚠️ No-Show Analysis",
    "📁 Data Explorer"
])

# =========================================================
# TAB 1: OVERVIEW
# =========================================================
with tabs[0]:
    st.subheader("Hospital Performance Overview")

    if show_empty_message(filtered):
        pass
    else:
        k1, k2, k3, k4 = st.columns(4)
        k1.metric("Total Appointments", f"{total_appointments:,}")
        k2.metric("Total Doctors", f"{total_doctors:,}")
        k3.metric("Unique Patients", f"{unique_patients:,}")
        k4.metric("Total Revenue", money(total_revenue))

        k5, k6, k7, k8 = st.columns(4)
        k5.metric("Average Patient Age", f"{average_age:.1f}" if pd.notna(average_age) else "N/A")
        k6.metric("No-Show Rate", f"{no_show_rate:.2f}%")
        k7.metric("Avg. Satisfaction", f"{average_satisfaction:.2f}" if pd.notna(average_satisfaction) else "N/A")
        k8.metric("Avg. Waiting Time", f"{average_wait:.1f} min" if pd.notna(average_wait) else "N/A")

        left, right = st.columns(2)

        with left:
            status_data = filtered["appointment_status"].value_counts().rename_axis(
                "Appointment Status"
            ).reset_index(name="Appointments")
            fig = px.pie(
                status_data, names="Appointment Status", values="Appointments",
                title="Appointment Status Distribution", hole=0.4
            )
            st.plotly_chart(fig, use_container_width=True)

        with right:
            channel_data = filtered["booking_channel"].value_counts().rename_axis(
                "Booking Channel"
            ).reset_index(name="Appointments")
            fig = px.bar(
                channel_data, x="Booking Channel", y="Appointments",
                title="Appointments by Booking Channel", text="Appointments"
            )
            fig.update_traces(textposition="outside")
            st.plotly_chart(fig, use_container_width=True)

        monthly = (
            filtered.dropna(subset=["appointment_date"])
            .set_index("appointment_date")
            .resample("ME")
            .size()
            .reset_index(name="Appointments")
        )
        if not monthly.empty:
            fig = px.line(
                monthly, x="appointment_date", y="Appointments",
                markers=True, title="Monthly Appointment Trend"
            )
            st.plotly_chart(fig, use_container_width=True)

# =========================================================
# TAB 2: APPOINTMENT ANALYSIS
# =========================================================
with tabs[1]:
    st.subheader("Appointment Analysis")
    if not show_empty_message(filtered):
        c1, c2 = st.columns(2)

        with c1:
            type_data = filtered["appointment_type"].value_counts().rename_axis(
                "Appointment Type"
            ).reset_index(name="Appointments")
            fig = px.pie(
                type_data, names="Appointment Type", values="Appointments",
                title="Appointment Type Distribution"
            )
            st.plotly_chart(fig, use_container_width=True)

        with c2:
            yearly = (
                filtered.dropna(subset=["appointment_date"])
                .groupby(filtered["appointment_date"].dt.year)
                .size()
                .reset_index(name="Appointments")
                .rename(columns={"appointment_date": "Year"})
            )
            if not yearly.empty:
                yearly["Year"] = yearly["Year"].astype(str)
                plot_bar(yearly, "Year", "Appointments", "Year-wise Appointments")

        day_col, hour_col = st.columns(2)
        with day_col:
            if "appointment_day_of_week" in filtered.columns:
                day_data = filtered["appointment_day_of_week"].value_counts().reset_index()
                day_data.columns = ["Day", "Appointments"]
                plot_bar(day_data, "Day", "Appointments", "Appointments by Day")
        with hour_col:
            if "time_of_day" in filtered.columns:
                time_data = filtered["time_of_day"].value_counts().reset_index()
                time_data.columns = ["Time of Day", "Appointments"]
                plot_bar(time_data, "Time of Day", "Appointments", "Appointments by Time of Day")

# =========================================================
# TAB 3: PATIENT ANALYSIS
# =========================================================
with tabs[2]:
    st.subheader("Patient Demographics")
    if not show_empty_message(filtered):
        c1, c2 = st.columns(2)

        with c1:
            age_data = filtered.dropna(subset=["patient_age"])
            fig = px.histogram(
                age_data, x="patient_age", nbins=20, marginal="box",
                title="Patient Age Distribution"
            )
            st.plotly_chart(fig, use_container_width=True)

        with c2:
            gender_data = filtered["patient_gender"].value_counts().reset_index()
            gender_data.columns = ["Gender", "Appointments"]
            fig = px.pie(
                gender_data, names="Gender", values="Appointments",
                title="Patient Gender Distribution"
            )
            st.plotly_chart(fig, use_container_width=True)

        c3, c4 = st.columns(2)
        with c3:
            age_group_data = filtered["age_group"].value_counts().reset_index()
            age_group_data.columns = ["Age Group", "Appointments"]
            plot_bar(age_group_data, "Age Group", "Appointments", "Appointments by Age Group")

        with c4:
            specialty_data = (
                filtered["specialty"].value_counts().head(10).reset_index()
            )
            specialty_data.columns = ["Specialty", "Appointments"]
            plot_bar(
                specialty_data, "Specialty", "Appointments",
                "Top 10 Specialties by Appointments", horizontal=True
            )

# =========================================================
# TAB 4: DOCTOR ANALYSIS
# =========================================================
with tabs[3]:
    st.subheader("Doctor Performance")
    if not show_empty_message(filtered):
        c1, c2 = st.columns(2)

        with c1:
            rating_data = doctors.dropna(subset=["rating"])
            if not rating_data.empty:
                fig = px.histogram(
                    rating_data, x="rating", nbins=15,
                    title="Doctor Rating Distribution"
                )
                st.plotly_chart(fig, use_container_width=True)

        with c2:
            doctor_counts = (
                filtered.groupby("doctor_id")["appointment_id"]
                .count().sort_values(ascending=False).head(10)
                .reset_index(name="Appointments")
            )
            doctor_counts["doctor_id"] = doctor_counts["doctor_id"].astype(str)
            doctor_counts = doctor_counts.merge(
                doctors[["doctor_id", "doctor_name"]].drop_duplicates("doctor_id"),
                on="doctor_id", how="left"
            )
            doctor_counts["Doctor"] = doctor_counts["doctor_name"].fillna(
                doctor_counts["doctor_id"]
            )
            plot_bar(
                doctor_counts, "Doctor", "Appointments",
                "Top 10 Doctors by Appointment Count", horizontal=True
            )

        st.markdown("#### Doctor Details")
        doctor_display_columns = [
            c for c in [
                "doctor_id", "doctor_name", "specialty", "qualification",
                "experience_years", "city", "rating", "total_reviews"
            ] if c in filtered_doctors.columns
        ]
        st.dataframe(
            filtered_doctors[doctor_display_columns],
            use_container_width=True,
            hide_index=True
        )

# =========================================================
# TAB 5: REVENUE ANALYSIS
# =========================================================
with tabs[4]:
    st.subheader("Revenue Analysis")
    if not show_empty_message(filtered):
        st.metric("Total Revenue (filtered)", money(total_revenue))

        c1, c2 = st.columns(2)
        with c1:
            specialty_revenue = (
                filtered.groupby("specialty")["revenue_realized"]
                .sum().sort_values(ascending=False).head(10)
                .reset_index()
            )
            plot_bar(
                specialty_revenue, "specialty", "revenue_realized",
                "Top 10 Specialties by Revenue",
                x_title="Specialty", y_title="Revenue", horizontal=True
            )

        with c2:
            payment_revenue = (
                filtered.groupby("payment_mode")["revenue_realized"]
                .sum().sort_values(ascending=False).reset_index()
            )
            plot_bar(
                payment_revenue, "payment_mode", "revenue_realized",
                "Revenue by Payment Mode",
                x_title="Payment Mode", y_title="Revenue"
            )

        city_revenue = (
            filtered.groupby("city")["revenue_realized"]
            .sum().sort_values(ascending=False).head(10).reset_index()
        )
        plot_bar(
            city_revenue, "city", "revenue_realized",
            "Top 10 Cities by Revenue",
            x_title="City", y_title="Revenue"
        )

# =========================================================
# TAB 6: NO-SHOW ANALYSIS
# =========================================================
with tabs[5]:
    st.subheader("No-Show Analysis")
    if not show_empty_message(filtered):
        no_show_count = int(filtered["no_show_flag"].sum())
        show_count = total_appointments - no_show_count
        n1, n2, n3 = st.columns(3)
        n1.metric("Total Appointments", f"{total_appointments:,}")
        n2.metric("No-Show Appointments", f"{no_show_count:,}")
        n3.metric("No-Show Rate", f"{no_show_rate:.2f}%")

        def no_show_by(column, label):
            result = (
                filtered.groupby(column, dropna=False)["no_show_flag"]
                .mean().mul(100).reset_index(name="No-Show Rate (%)")
                .sort_values("No-Show Rate (%)", ascending=False)
            )
            result[column] = result[column].fillna("Unknown").astype(str)
            fig = px.bar(
                result, x=column, y="No-Show Rate (%)",
                title=f"No-Show Rate by {label}", text_auto=".2f"
            )
            fig.update_layout(height=400)
            st.plotly_chart(fig, use_container_width=True)
            st.dataframe(result, use_container_width=True, hide_index=True)

        c1, c2 = st.columns(2)
        with c1:
            no_show_by("booking_channel", "Booking Channel")
        with c2:
            no_show_by("appointment_type", "Appointment Type")

        if "time_of_day" in filtered.columns:
            no_show_by("time_of_day", "Time of Day")

# =========================================================
# TAB 7: DATA EXPLORER
# =========================================================
with tabs[6]:
    st.subheader("Explore Filtered Data")
    st.write(f"Appointments matching filters: **{len(filtered):,}**")
    st.dataframe(filtered, use_container_width=True, hide_index=True)

    csv_data = filtered.to_csv(index=False).encode("utf-8")
    st.download_button(
        "⬇️ Download filtered appointments CSV",
        data=csv_data,
        file_name="filtered_apollo_appointments.csv",
        mime="text/csv"
    )

    st.divider()
    st.subheader("Doctors Dataset")
    st.dataframe(doctors, use_container_width=True, hide_index=True)

    doctors_csv = doctors.to_csv(index=False).encode("utf-8")
    st.download_button(
        "⬇️ Download doctors CSV",
        data=doctors_csv,
        file_name="apollo_doctors.csv",
        mime="text/csv"
    )

# ---------------------------------------------------------
# FOOTER
# ---------------------------------------------------------
st.divider()
st.caption(
    "Apollo Hospital Analytics | Built with Streamlit, Pandas and Plotly. "
    "All metrics and charts respond to the sidebar filters."
)
