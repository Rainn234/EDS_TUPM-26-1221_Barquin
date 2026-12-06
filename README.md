# CO Variation with Meteorological Conditions at Shunyi, Beijing

**Topic ID:** ENV-01, Thermal Inversion and CO Trapping
**Course:** Computer Programming 1, Final Project (Engineering Data Analytics Web Application)
**Student:** Rain Danielle P. Barquin, TUPM-26-1221
**Instructor:** Engr. Gilfred Allen M. Madrigal
**Institution:** Technological University of the Philippines Manila, Electronics Engineering Department, AY 2026-2027

## 1. What this project does

A Flask web application with registered accounts and a protected research dashboard. After signing in, a user can view
statistics, three static graphs and two playable animations of hourly carbon monoxide (CO) measurements at the Shunyi
monitoring station in Beijing, compared under calm and windy conditions. A **Run Analysis** button regenerates every
result from the original dataset.

The dataset has surface measurements only, with no vertical temperature profile. The project therefore reports
**associations between CO and weather**. It does not confirm a thermal inversion.

## 2. Dataset

| Item | Detail |
|---|---|
| Name | Beijing Multi-Site Air Quality |
| Provider | UCI Machine Learning Repository (Chen, 2017) |
| Page | https://archive.ics.uci.edu/dataset/501 |
| DOI | https://doi.org/10.24432/C5RK5G |
| License | Creative Commons Attribution 4.0 (CC BY 4.0) |
| File used | `data/original/PRSA_Data_Shunyi_20130301-20170228.csv` (Shunyi station, hourly, 1 Mar 2013 to 28 Feb 2017, 35,064 rows) |

**Citation:** Chen, S. (2017). *Beijing Multi-Site Air Quality* [Dataset]. UCI Machine Learning Repository.
https://doi.org/10.24432/C5RK5G

### Variables and units

| Column | Meaning | Unit |
|---|---|---|
| `CO` | Carbon monoxide concentration | µg/m³ |
| `WSPM` | Wind speed | m/s |
| `TEMP` | Temperature | °C |
| `PRES` | Pressure | hPa |
| `DEWP` | Dew point temperature | °C |
| `RAIN` | Precipitation | mm |
| `year`, `month`, `day`, `hour` | Timestamp parts, combined into one `datetime` | n/a |
| `station` | Monitoring site | n/a |

### Unique filter and comparison groups

- **Approved subset:** station = Shunyi, months = November, December, January, February (all four winters).
- **Comparison groups:** calm hours (`WSPM` <= 1.0 m/s) versus windy hours (`WSPM` > 1.0 m/s). The cutoff is the median
  wind speed of the full station file.

## 3. Components retained from Laboratory Activity 10 and new features

**Retained:** Flask application structure (`app.py`, `models.py`, `forms.py`), Jinja2 templates with a shared
`base.html`, Flask-WTF validated forms with CSRF protection, Flask-SQLAlchemy with SQLite for user accounts,
Flask-Login sessions, password hashing, and the protected-page pattern.

**New in this project:** the research pipeline (`analysis/` package), the protected dashboard and dataset views,
the animated Sign Up, Sign In and Sign Out pages, password confirmation and strength rules, a POST-only Sign Out
with a confirmation page, protected serving of output files, and readable error handling for authentication and data
problems. The Activity 10 student list and profile-upload pages are not used.

## 4. Project structure

```
app.py                 Flask entry point and routes
models.py              User model (hashed passwords)
forms.py               Sign Up and Sign In forms with validation
analysis/              Pipeline modules: config, loader, filters, cleaner, stats, visuals, pipeline
templates/             base, home, about, register, login, signout, dashboard, dataset, error
static/                Public CSS and images only (css/style.css, images/)
data/original/         Original dataset (unchanged)
data/cleaned/          Cleaned, filtered data written by the pipeline
outputs/static/        Three static graphs (PNG), served only to signed-in users
outputs/animations/    Two playable Plotly animations (HTML), served only to signed-in users
outputs/tables/        Statistics, cleaning summary and run information (CSV)
requirements.txt       Tested dependencies with versions
.env.example           Placeholder for the secret key
```

## 5. Setup

Developed on Windows with Python 3.14 in VS Code. Commands below are for PowerShell.

1. **Clone the repository and open the folder**
   ```powershell
   git clone https://github.com/Rainn234/EDS_TUPM-26-1221_Barquin.git
   cd EDS_TUPM-26-1221_Barquin
   ```
2. **Create and activate a virtual environment**
   ```powershell
   py -m venv .venv
   .venv\Scripts\Activate.ps1
   ```
   If PowerShell blocks the script, run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once.
3. **Install dependencies**
   ```powershell
   pip install -r requirements.txt
   ```
4. **Set the secret key.** Copy the example file and put your own random key in it:
   ```powershell
   Copy-Item .env.example .env
   python -c "import secrets; print(secrets.token_hex(32))"
   ```
   Open `.env` and replace the placeholder after `SECRET_KEY=` with the printed value. The `.env` file is excluded from
   Git. If `SECRET_KEY` is missing, the app prints a warning and uses a temporary random key, so sessions reset
   whenever it restarts.
5. **Database initialization.** Nothing to do. The empty account database (`instance/accounts.db`) is created
   automatically the first time the app starts. No accounts are included.

## 6. Run the application

```powershell
python app.py
```

Open http://127.0.0.1:5000 in a browser. Leave the terminal open while you use the app. Press Ctrl+C to stop it.

## 7. Create an account and use the dashboard

1. Click **Sign Up**. Enter an email, a password of at least 8 characters containing a letter and a number, and
   the same password again. Duplicate emails and mismatched passwords show readable messages.
2. Click **Sign In** with the same email and password. You are taken to the research dashboard.
3. Opening `/dashboard`, `/dataset` or any `/outputs/...` address while signed out redirects to Sign In.
4. **Sign Out** (in the navigation bar) ends the session and shows an animated confirmation page with a link back to
   Sign In.

## 8. Regenerate the analysis

- **In the app:** press **Run Analysis** on the dashboard. It re-reads the original CSV and rebuilds the cleaned data,
  statistics, graphs and animations, then shows the number of rows and the processing time.
- **From the terminal:**
  ```powershell
  python -m analysis.pipeline
  ```

Processing stages: load, standardize, filter, clean, analyze, visualize, export. Each stage is a function in
`analysis/`, separate from the Flask routes. Cleaning decisions and row counts are saved in
`outputs/tables/cleaning_summary.csv` and shown on the dashboard and dataset pages.

## 9. Visualizations

Static graphs (PNG, in `outputs/static/`):

1. Histogram of hourly CO with mean and median marked.
2. Boxplot of CO for calm versus windy hours.
3. Scatter plot of CO versus wind speed.

Animations (self-contained HTML, in `outputs/animations/`):

1. Daily mean CO revealed day by day for each winter. Frame variable: days since 1 November.
2. CO distribution for calm and windy hours, one frame per winter month. Frame variable: month.

Both animations play on the dashboard with **Play**, **Pause** and a slider, and keep a fixed vertical scale.
To play one outside the app, open the file in a browser; no internet connection is needed.

## 10. Statistical conventions

- Variance and standard deviation are **sample** statistics (NumPy `ddof = 1`). Variance is in squared units.
- Skewness is the moment coefficient g1 = m3 / m2^1.5, computed with NumPy.
- Outliers use the IQR rule (below Q1 - 1.5 IQR or above Q3 + 1.5 IQR). They are flagged and counted, not removed.
- Correlation: Spearman's rho is the main measure because CO is right-skewed. Pearson's r is shown for comparison.
- Missing values are not imputed. Rows missing CO or wind speed are dropped and counted. Exact duplicate rows are
  removed. Impossible values (CO <= 0, wind speed < 0, rain < 0) are excluded and counted.

## 11. Known limitations

- Surface data from one station only. There is no vertical temperature profile, so a thermal inversion cannot be
  confirmed, and findings describe association, not cause.
- Results apply to Shunyi in the four winters analyzed. They do not generalize to other sites or seasons.
- CO values look coarsely recorded (many are multiples of 100 µg/m³) and the maximum of 10,000 µg/m³ may be an
  instrument ceiling. These values are flagged but kept.
- The calm/windy cutoff (1.0 m/s) is data-driven, not a regulatory threshold.
- Run Analysis runs in the web request, so the page waits a few seconds while it finishes.
- The built-in Flask development server is for local demonstration only.

## 12. Acknowledgments and sources

- Application foundation: Laboratory Activity 10 manual and code (Flask, Flask-WTF, Flask-SQLAlchemy, Flask-Login).
- Dataset: Chen, S. (2017), UCI Machine Learning Repository, CC BY 4.0.
- Libraries: Flask, Flask-WTF, Flask-SQLAlchemy, Flask-Login, python-dotenv, NumPy, pandas, Matplotlib, Plotly.
  Exact versions are in `requirements.txt`.
- Interface: custom CSS written for this project.