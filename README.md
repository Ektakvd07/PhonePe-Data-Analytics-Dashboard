# PhonePe Data Analytics Dashboard

Interactive Streamlit dashboard built from six cleaned PhonePe CSV datasets.

## Features
- Executive KPIs for registered users, transaction count, transaction value and average transaction value
- Global filters for year, quarter and state
- User analytics: user trends, district/state rankings and mobile brand adoption
- Transaction analytics: category, district, state and quarterly trends
- Geographic/category comparisons with heatmaps
- Dataset explorer, data-quality checks and filtered CSV downloads
- Optional CSV upload controls to replace bundled datasets

## Project structure

```text
phonepe_streamlit_app/
├── app.py
├── requirements.txt
├── README.md
└── data/
    ├── top_user_cleaned.csv
    ├── top_transaction_cleaned.csv
    ├── map_user_cleaned.csv
    ├── map_transaction_cleaned.csv
    ├── aggregated_user_cleaned.csv
    └── aggregated_transaction_cleaned.csv
```

## Run locally

1. Install Python 3.9 or newer.
2. Open a terminal in this project folder.
3. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

4. Start the app:

   ```bash
   streamlit run app.py
   ```

5. Open the local URL shown in the terminal (usually `http://localhost:8501`).

## Deploy on Streamlit Community Cloud

1. Upload this project folder to a GitHub repository.
2. In Streamlit Community Cloud, select **New app** and choose the repository.
3. Set the main file path to `app.py`.
4. Deploy.

Keep the `data` folder and all six CSV files in the same repository as `app.py`.

## KPI and data interpretation notes

- Executive user totals are calculated from `map_user_cleaned.csv`.
- Executive transaction totals and average transaction value are calculated from `map_transaction_cleaned.csv`.
- Aggregated datasets power brand and transaction-category charts.
- Top, Map and Aggregated datasets are distinct reporting views. Their totals are not added together, because doing so could double-count overlapping reporting levels.
- The supplied files contain state and district labels but no coordinates; geographic views are ranked charts and heatmaps, not an invented map.
