# Weather & Temperature Trends Analysis

A beginner-friendly Django web application for storing and analyzing historical temperature and rainfall records.

## Features
- Dashboard with average temperature, total rainfall, hottest/coldest month, and highest-rainfall month
- Monthly temperature and rainfall charts
- Yearly temperature and rainfall comparisons
- Add, edit, delete, search, and filter weather records
- CSV import and export
- SQLite database (created automatically by Django migrations)

## Requirements
- Python 3.10 or newer
- Internet connection for Bootstrap and Chart.js CDN assets when viewing the dashboard

## Run in Visual Studio Code (Windows)
1. Extract the ZIP file.
2. Open the extracted `weather_temperature_trends` folder in VS Code.
3. Open Terminal > New Terminal.
4. Create a virtual environment:
   ```bash
   py -m venv venv
   ```
5. Activate it:
   ```bash
   venv\Scripts\activate
   ```
6. Install Django:
   ```bash
   pip install -r requirements.txt
   ```
7. Create the database tables:
   ```bash
   py manage.py migrate
   ```
8. (Optional) Create an admin account:
   ```bash
   py manage.py createsuperuser
   ```
9. Start the website:
   ```bash
   py manage.py runserver
   ```
10. Open `http://127.0.0.1:8000/` in your browser.

## Add sample data
Open **Import CSV** in the website and upload `weather/static/sample_weather_data.csv`. The sample values are fictional demonstration data, not official observations.

## CSV format
The first row must contain exactly:
`location,date,temperature,rainfall`

Example:
`Siay,2025-01-01,25.4,2.0`

- date: YYYY-MM-DD
- temperature: degrees Celsius (°C)
- rainfall: millimeters (mm)
- One record per location per date

## Important notes
- The system analyzes historical records entered or imported by the user. It does not automatically obtain historical observations from a weather service.
- The sample CSV is only for testing the application.
- Forecasting and automatic weather API integration are not included in this starter version. They can be added after choosing a data provider and API key.
- Before public deployment, set `DEBUG = False`, use a secure secret key, configure `ALLOWED_HOSTS`, and use a production database/server.
