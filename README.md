# Fadack | Apartment Price Prediction

A machine learning project for estimating apartment prices in Shahrak-e Moftah, Shiraz, Iran, using real estate listing data and a Ridge Regression model.

## Overview

Fadack is an end-to-end machine learning project that covers data collection, data cleaning, exploratory analysis, model training, evaluation, and deployment through an interactive web application.

Users can enter apartment specifications and receive an estimated price based on the trained model.

## Features

- Real estate listing collection using Selenium
- Data cleaning and preprocessing with Pandas
- Data quality auditing and validation
- Training and comparison of baseline regression models
- Apartment price prediction using Ridge Regression
- Interactive web interface built with Streamlit
- Price estimates displayed in billion Iranian Tomans

## Tech Stack

- Python
- Pandas
- NumPy
- Scikit-learn
- Selenium
- Streamlit
- Joblib

## Model Performance

**Selected Model:** Ridge Regression

Evaluation results on the test set:

| Metric | Result |
|---|---:|
| Dataset size | 188 listings |
| Test samples | 38 |
| MAE | 1.117 billion Tomans |
| RMSE | 1.397 billion Tomans |
| R² Score | 0.8272 |

These results reflect performance on the collected dataset and should not be interpreted as a guarantee of accuracy across other locations or market conditions.

## Project Structure

```text
Fadack/
├── app.py
├── requirements.txt
├── README.md
│
├── .streamlit/
│   └── config.toml
│
├── data/
│   └── processed/
│       └── divar_clean_public.csv
│
├── models/
│   ├── best_baseline_model.joblib
│   ├── baseline_metrics.json
│   └── model_comparison.csv
│
├── scraper/
│   ├── divar.py
│   └── divar_details.py
│
├── src/
│   ├── build_clean_dataset.py
│   ├── data_audit.py
│   └── train_baseline.py
│
└── static/
    └── ascii-garden/
```

## Installation

### 1. Clone the repository

```bash
git clone https://github.com/USERNAME/Fadack.git
cd Fadack
```

### 2. Create a virtual environment

On Windows:

```bash
python -m venv .venv
.venv\Scripts\activate
```

### 3. Install dependencies

```bash
python -m pip install -r requirements.txt
```

### 4. Run the application

```bash
python -m streamlit run app.py
```

Streamlit will provide a local URL in the terminal.

## Dataset

The dataset consists of apartment listings collected from the Shahrak-e Moftah area in Shiraz, Iran.

The public dataset has been cleaned to exclude original listing titles and listing identifiers.

Application dataset:

`data/processed/divar_clean_public.csv`

## Limitations

- The dataset is limited to a specific geographic area.
- The sample size is relatively small and may not represent the wider housing market.
- Important property characteristics may not be available in the collected data.
- Model performance depends on data quality and market conditions.
- Predictions are statistical estimates, not guaranteed transaction prices.

## Project Status

Developed as an educational and practical machine learning project, demonstrating an end-to-end regression workflow and deployment with Streamlit.