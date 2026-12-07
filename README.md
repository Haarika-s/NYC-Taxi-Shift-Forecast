# NYC Taxi Shift Forecast — Python Dashboard

Interactive Streamlit dashboard using the team's Monte Carlo simulation outputs, waiting-time sensitivity results, and paired historical trip sample.

## Run on your computer

1. Install Python 3.10 or newer.
2. Open a terminal in this folder.
3. Install packages: `python -m pip install -r requirements.txt`
4. Start the app: `python -m streamlit run app.py`
5. Open the local URL printed in the terminal (usually http://localhost:8501).

You can send the entire ZIP to teammates. They will need Python and the packages installed to run it. For a public browser link, a hosting service is required; this ZIP does not create a hosted URL.

## Important modeling notes

- The uploaded data contains 5,000 simulation results for each of three shifts.
- Alternative waiting times use interpolated sensitivity means to scale the actual baseline outcome distribution; this is an approximation rather than a new simulation run.
- The sample ride table resamples complete historical (duration, fare-plus-tip) pairs and separately generates waiting times.
- The sensitivity file contains values over 1 in its `probability_below_200` column at 15 minutes. Those invalid probability entries are not used.
- No hourly demand file was provided, so hourly demand is not invented.
- The provided Excel workbook is not required to run the dashboard; its paired sample is provided as CSV.
