# 🏥 Apollo Hospital Analytics

An end-to-end data analysis project on hospital appointment data: cleaning and exploratory analysis in Jupyter, plus an interactive Streamlit dashboard.

🔗 **Live Dashboard:** [apollo-hospital-dashboard.streamlit.app](https://apollo-hospital-dashboard.streamlit.app/)

## 📌 Objective

To explore appointment patterns, patient demographics, doctor workload, revenue and no-shows.

## 📊 Dataset

| File | Rows | Description |
|---|---|---|
| `cleaned_apollo_appointments.csv` | 75,000 | Appointment, patient, billing and visit details (52 columns) |
| `cleaned_apollo_doctors.csv` | 320 | Doctor profiles (15 columns) |
| `invalid_doctor_references.csv` | 0 | Appointments with an unknown `doctor_id` (none found) |

The appointments cover January 2022 to December 2024, across 15 cities and 14 specialties.

## 🔑 Key Figures

| Metric | Value |
|---|---|
| Total appointments | 75,000 |
| Unique patients | 32,705 |
| Total revenue realized | ₹7.39 crore |
| No-show rate | 15.45% |

## 🧹 Data Cleaning

- Removed duplicate rows and duplicate IDs
- Standardized column names and Yes/No values
- Converted date columns to datetime
- Filled missing cancellation reasons for cancelled appointments with "Not Specified"
- Set out-of-range age, satisfaction score and discount values to missing
- Checked that every appointment links to a known doctor

## 🖥️ Dashboard Features

Filter by date range, city, specialty, appointment status and booking channel.

| Tab | What it shows |
|---|---|
| Overview | KPIs, status split, booking channels, monthly trend |
| Appointments | Appointment type, year, day and time of day |
| Patients | Age, gender, age group, top specialties |
| Doctors | Ratings, busiest doctors, doctor details |
| Revenue | Revenue by specialty, payment mode and city |
| No-Show Analysis | No-show rate by channel, type and time of day |

## 🛠️ Tech Stack

Python, Pandas, NumPy, Streamlit, Plotly, Matplotlib, Seaborn, Jupyter

## 📁 Project Structure

```
Apollo-Hospital-Analytics/
├── Apollo_EDA.ipynb                  # Data cleaning and EDA
├── app.py                            # Streamlit dashboard
├── cleaned_apollo_appointments.csv
├── cleaned_apollo_doctors.csv
├── invalid_doctor_references.csv
├── requirements.txt
└── README.md
```

> **Note:** The notebook's cleaning section reads the raw files `apollo_appointments_fact.csv` and `apollo_doctors_dim.csv`, which are not listed above. The EDA section and the dashboard use the cleaned files.

## 👤 Author

**Aditya Jhanwar** · [jhanwaraditya266-ui](https://github.com/jhanwaraditya266-ui)
# Apollo-Hospital-Analytics
