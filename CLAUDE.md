# DCF Valuation Website - Development Documentation

## Overview
This project converts three Google Colab notebooks (DCF valuation model) into a Streamlit web application for MGT6534.

## Current Status
**All Phases Complete**: Full DCF valuation model with WACC, Historical Analysis, and DCF Model tabs.

## Project Structure
```
website1130/
├── app.py                                  # Main Streamlit application (all tabs)
├── requirements.txt                        # Python dependencies
├── README.md                               # User-facing documentation
├── CLAUDE.md                               # This file (development docs)
├── .gitignore                              # Git ignore file
├── dcf1_wacc_inclass_1130.py              # Original: WACC calculation notebook
├── dcf2_historical_analysis_inclass_1130.py  # Original: Historical analysis notebook
├── dcf3_dcf_model_inclass_1130.py         # Original: DCF model notebook
```

## Running the App
```bash
pip install -r requirements.txt
streamlit run app.py
```
App runs at: http://localhost:8501

## Application Structure

### Tab 1: Home
- Welcome page with workflow overview
- Shows WACC summary when calculated
- Guides user through the 3-step process

### Tab 2: WACC Calculator
**Inputs:**
- Ticker symbol and company name (sidebar)
- Risk-free rate (%)
- Equity Market Risk Premium (%)
- Marginal tax rate (%)
- Credit rating (dropdown)

**Calculations:**
- Fetches market cap and total debt from Yahoo Finance
- Computes equity/debt weights
- Downloads 5 years of monthly price data for stock and S&P 500
- Runs OLS regression to estimate beta with 95% CI
- Computes cost of equity (CAPM) and cost of debt
- Calculates WACC with lower/middle/upper bounds

**Output:**
- Company metrics (market cap, debt, weights)
- Regression statistics table and scatter plot
- Cost of capital components
- WACC summary with uncertainty range

### Tab 3: Historical Analysis
**Inputs:**
- Effective tax rate (%)
- Display scale (M/B/K)

**Calculations:**
- Income statement: Revenue, Gross Profit, EBIT
- Balance sheet: NWC, Change in NWC
- Cash flows: CapEx, D&A, Reinvestment
- Metrics: Growth rates, margins, reinvestment rate

**Output:**
- Financial tables with historical data
- Summary statistics with averages
- Growth and margin trend charts

### Tab 4: DCF Model
**Inputs:**
- Projection period (5-15 years)
- Steady-state growth rate
- Effective tax rate
- Pattern type (Constant or Linear Fade)
- Revenue growth assumptions
- EBIT margin assumptions
- Reinvestment rate assumptions

**Calculations:**
- LTM Revenue from quarterly data
- Projected Revenue, EBIT, NOPAT, FCF
- Terminal value (Gordon Growth Model)
- PV of FCF and Terminal Value
- Share price for all 3 WACC scenarios

**Output:**
- Assumption preview table
- Projected financials table
- Valuation results (3 scenarios)
- Historical price vs DCF chart
- Investment implication summary

## Technical Notes

### Session State
Data flows between tabs via `st.session_state`:
- `ticker_symbol`, `company_name`: User inputs
- `wacc_results`: WACC calculations (wacc, wacc_lower, wacc_upper, beta, etc.)
- `historical_results`: Historical metrics (avg_revenue_growth, avg_ebit_margin, etc.)

### yfinance MultiIndex Fix
```python
if isinstance(stock_data.columns, pd.MultiIndex):
    stock_close = stock_data["Close"][ticker_symbol]
else:
    stock_close = stock_data["Close"]
```

### Credit Spreads
Damodaran's January 2025 credit spreads table (15 ratings from Aaa/AAA to D2/D).

### Projection Dates
Uses fiscal year-end dates based on most recent quarterly data:
```python
freq_dict = {1:'YE-JAN', 2:'YE-FEB', ...}
```

## Dependencies
- streamlit
- yfinance
- pandas
- numpy
- matplotlib
- statsmodels

## Deployment

### GitHub Repository
- **URL**: https://github.com/jblocher/mgt6534-dcf-1130-2025
- **Visibility**: Public
- **Branch**: main

### Streamlit Cloud
- **App URL**: https://mgt6534-dcf-1130-2025.streamlit.app
- **Auto-deploys**: On push to main branch

#### To Deploy on Streamlit Cloud:
1. Go to https://share.streamlit.io
2. Sign in with GitHub account
3. Click "New app"
4. Configure:
   - Repository: `jblocher/mgt6534-dcf-1130-2025`
   - Branch: `main`
   - Main file path: `app.py`
5. Click "Deploy!"

### Local Development
```bash
cd /Users/blocheja/Library/CloudStorage/OneDrive-Vanderbilt/projects/mgt6534/website1130
pip install -r requirements.txt
streamlit run app.py
```
App runs at: http://localhost:8501

## Version History
- **2024-12-04**: Initial release with all phases complete (WACC, Historical Analysis, DCF Model)
