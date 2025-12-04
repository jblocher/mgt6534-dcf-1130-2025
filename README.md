# DCF Valuation Model

A Streamlit web application for Discounted Cash Flow (DCF) valuation analysis. Built for MGT6534.

## Features

### 1. WACC Calculator
- Fetches market data from Yahoo Finance (market cap, debt)
- Estimates beta via OLS regression on 5 years of monthly returns
- Computes cost of equity using CAPM
- Looks up credit spreads from Damodaran's January 2025 table
- Calculates WACC with 95% confidence interval bounds

### 2. Historical Analysis
- Income statement analysis (Revenue, EBIT, Gross Profit)
- Balance sheet analysis (Net Working Capital)
- Cash flow analysis (CapEx, D&A, Reinvestment)
- Computes growth rates, margins, and reinvestment rates
- Visualizes historical trends

### 3. DCF Model
- Customizable projection assumptions (5-15 year horizon)
- Constant or linear fade patterns for growth, margins, reinvestment
- Projects Revenue → EBIT → NOPAT → FCF
- Terminal value using Gordon Growth Model
- Share price estimates with uncertainty range
- Compares DCF valuation to historical stock price

## Installation

```bash
pip install -r requirements.txt
```

## Usage

```bash
streamlit run app.py
```

The app will open at http://localhost:8501

## Workflow

1. Enter ticker symbol and company name in the sidebar
2. **WACC Calculator**: Set market parameters and calculate WACC
3. **Historical Analysis**: Review historical financials and metrics
4. **DCF Model**: Adjust projection assumptions and run valuation

## Dependencies

- streamlit
- yfinance
- pandas
- numpy
- matplotlib
- statsmodels

## Project Structure

```
├── app.py                                  # Main Streamlit application
├── requirements.txt                        # Python dependencies
├── README.md                               # This file
├── CLAUDE.md                               # Development documentation
├── dcf1_wacc_inclass_1130.py              # Original WACC notebook
├── dcf2_historical_analysis_inclass_1130.py  # Original historical analysis notebook
├── dcf3_dcf_model_inclass_1130.py         # Original DCF model notebook
```

## Technical Notes

- Handles yfinance MultiIndex column format for compatibility
- Uses session state to pass data between tabs
- Credit spreads from Damodaran (January 2025)
- Beta estimated with 95% confidence intervals via OLS regression

## License

For educational use - MGT6534.
