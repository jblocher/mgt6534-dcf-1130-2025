# -*- coding: utf-8 -*-
"""
DCF Valuation Web App

A Streamlit application for DCF valuation with:
- WACC Calculator
- Historical Analysis
- DCF Model (coming soon)
"""

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import statsmodels.api as sm
import yfinance as yf
import streamlit as st

# Page configuration
st.set_page_config(page_title="DCF Valuation Model", page_icon="📊", layout="wide")

# -----------------------------------------------------------------------------
# Session State Initialization
# -----------------------------------------------------------------------------
if 'ticker_symbol' not in st.session_state:
    st.session_state.ticker_symbol = "MSFT"
if 'company_name' not in st.session_state:
    st.session_state.company_name = "Microsoft"
if 'wacc_results' not in st.session_state:
    st.session_state.wacc_results = None
if 'historical_results' not in st.session_state:
    st.session_state.historical_results = None

# -----------------------------------------------------------------------------
# Credit Spreads Lookup Table (from Damodaran, updated January 2025)
# -----------------------------------------------------------------------------
credit_spreads = [
    {"Rating": "D2/D", "Spread": 19.00},
    {"Rating": "C2/C", "Spread": 15.50},
    {"Rating": "Ca2/CC", "Spread": 10.10},
    {"Rating": "Caa/CCC", "Spread": 7.28},
    {"Rating": "B3/B-", "Spread": 4.42},
    {"Rating": "B2/B", "Spread": 3.00},
    {"Rating": "B1/B+", "Spread": 2.61},
    {"Rating": "Ba2/BB", "Spread": 1.83},
    {"Rating": "Ba1/BB+", "Spread": 1.55},
    {"Rating": "Baa2/BBB", "Spread": 1.20},
    {"Rating": "A3/A-", "Spread": 0.95},
    {"Rating": "A2/A", "Spread": 0.85},
    {"Rating": "A1/A+", "Spread": 0.77},
    {"Rating": "Aa2/AA", "Spread": 0.60},
    {"Rating": "Aaa/AAA", "Spread": 0.45},
]

rating_options = [entry["Rating"] for entry in credit_spreads]


def get_credit_spread(rating: str, spreads: list) -> float:
    """Lookup credit spread for a given rating."""
    for entry in spreads:
        if entry["Rating"].strip().lower() == rating.strip().lower():
            return float(entry["Spread"]) / 100
    return np.nan


# -----------------------------------------------------------------------------
# Sidebar - Common Inputs
# -----------------------------------------------------------------------------
st.sidebar.header("Company Selection")

ticker_symbol = st.sidebar.text_input("Ticker Symbol", value=st.session_state.ticker_symbol).upper()
company_name = st.sidebar.text_input("Company Name", value=st.session_state.company_name)

# Update session state
st.session_state.ticker_symbol = ticker_symbol
st.session_state.company_name = company_name

st.sidebar.markdown("---")

# -----------------------------------------------------------------------------
# Main Content with Tabs
# -----------------------------------------------------------------------------
st.title("DCF Valuation Model")

tab_home, tab_wacc, tab_historical, tab_dcf = st.tabs([
    "🏠 Home",
    "📈 WACC Calculator",
    "📊 Historical Analysis",
    "💰 DCF Model"
])

# =============================================================================
# HOME TAB
# =============================================================================
with tab_home:
    st.header("Welcome to the DCF Valuation Model")

    st.markdown(f"""
    This application helps you perform a comprehensive Discounted Cash Flow (DCF)
    valuation for **{company_name} ({ticker_symbol})**.

    ### Workflow

    1. **WACC Calculator** - Estimate the Weighted Average Cost of Capital
       - Fetches market data from Yahoo Finance
       - Estimates beta via OLS regression
       - Computes cost of equity (CAPM) and cost of debt
       - Provides WACC with uncertainty bounds

    2. **Historical Analysis** - Analyze historical financial performance
       - Revenue and EBIT growth rates
       - Gross margin and EBIT margin
       - Reinvestment rates
       - Tax rates

    3. **DCF Model** - Project future cash flows and estimate intrinsic value
       - *Coming soon*

    ### Getting Started

    Enter the **ticker symbol** and **company name** in the sidebar, then navigate
    through the tabs to complete your analysis.
    """)

    # Show summary if data is available
    if st.session_state.wacc_results:
        st.markdown("---")
        st.subheader("WACC Summary")
        wacc = st.session_state.wacc_results
        col1, col2, col3 = st.columns(3)
        col1.metric("WACC (Lower)", f"{wacc['wacc_lower']:.2%}")
        col2.metric("WACC (Estimate)", f"{wacc['wacc']:.2%}")
        col3.metric("WACC (Upper)", f"{wacc['wacc_upper']:.2%}")


# =============================================================================
# WACC CALCULATOR TAB
# =============================================================================
with tab_wacc:
    st.header("WACC Calculator")
    st.markdown("""
    Compute the Weighted Average Cost of Capital using:
    - **Cost of Equity**: CAPM with OLS-estimated beta
    - **Cost of Debt**: Risk-free rate + credit spread
    """)

    # WACC-specific inputs
    st.subheader("Market Parameters")

    col1, col2, col3, col4 = st.columns(4)

    with col1:
        rf = st.number_input(
            "Risk-Free Rate (%)",
            min_value=0.0,
            max_value=20.0,
            value=4.5,
            step=0.1,
            key="rf_input"
        ) / 100

    with col2:
        emrp = st.number_input(
            "Equity Market Risk Premium (%)",
            min_value=0.0,
            max_value=20.0,
            value=5.0,
            step=0.1,
            key="emrp_input"
        ) / 100

    with col3:
        marg_tax_rate = st.number_input(
            "Marginal Tax Rate (%)",
            min_value=0.0,
            max_value=50.0,
            value=25.0,
            step=1.0,
            key="marg_tax_input"
        ) / 100

    with col4:
        firm_rating = st.selectbox(
            "Credit Rating",
            options=rating_options,
            index=rating_options.index("Aaa/AAA"),
            key="rating_input"
        )

    run_wacc = st.button("Calculate WACC", type="primary", key="run_wacc")

    st.markdown("---")

    if run_wacc:
        with st.spinner("Fetching data and computing WACC..."):
            try:
                ticker = yf.Ticker(ticker_symbol)
                info = ticker.info
                market_cap = info.get('marketCap', 0)
                total_debt = info.get('totalDebt', 0)

                if market_cap == 0:
                    st.error(f"Could not retrieve market cap for {ticker_symbol}. Please check the ticker symbol.")
                    st.stop()

                w_E = market_cap / (market_cap + total_debt)
                w_D = total_debt / (market_cap + total_debt)

                st.subheader(f"{company_name} ({ticker_symbol})")

                col1, col2, col3, col4 = st.columns(4)
                col1.metric("Market Cap", f"${market_cap/1e9:,.2f}B")
                col2.metric("Total Debt", f"${total_debt/1e9:,.2f}B")
                col3.metric("Equity Weight", f"{w_E:.2%}")
                col4.metric("Debt Weight", f"{w_D:.2%}")

                st.markdown("---")

                # Beta Estimation
                st.subheader("Beta Estimation (OLS Regression)")

                index_symbol = "^GSPC"
                stock_data = yf.download(ticker_symbol, period='5y', interval='1mo', progress=False)
                index_data = yf.download(index_symbol, period='5y', interval='1mo', progress=False)

                if isinstance(stock_data.columns, pd.MultiIndex):
                    stock_close = stock_data["Close"][ticker_symbol]
                else:
                    stock_close = stock_data["Close"]

                if isinstance(index_data.columns, pd.MultiIndex):
                    index_close = index_data["Close"][index_symbol]
                else:
                    index_close = index_data["Close"]

                stock_returns = stock_close.pct_change().dropna() - rf / 12
                index_returns = index_close.pct_change().dropna() - rf / 12

                returns_df = pd.merge(
                    stock_returns.rename('Stock'),
                    index_returns.rename('Market'),
                    left_index=True,
                    right_index=True,
                    how='inner'
                ).dropna()

                X = sm.add_constant(returns_df['Market'])
                model = sm.OLS(returns_df['Stock'], X)
                results = model.fit()

                beta = results.params['Market']
                beta_ci = results.conf_int().loc['Market']
                beta_ci_lower = beta_ci[0]
                beta_ci_upper = beta_ci[1]

                col1, col2 = st.columns([1, 1])

                with col1:
                    st.markdown("**Regression Statistics**")
                    stats_df = pd.DataFrame({
                        'Metric': ['Beta', 'Alpha', 'R-squared', 'Beta 95% CI Lower', 'Beta 95% CI Upper'],
                        'Value': [
                            f"{beta:.4f}",
                            f"{results.params['const']:.4f}",
                            f"{results.rsquared:.4f}",
                            f"{beta_ci_lower:.4f}",
                            f"{beta_ci_upper:.4f}"
                        ]
                    })
                    st.dataframe(stats_df, hide_index=True, use_container_width=True)

                with col2:
                    fig, ax = plt.subplots(figsize=(8, 6))
                    ax.scatter(returns_df['Market'], returns_df['Stock'], alpha=0.6, label='Monthly Returns')
                    x_line = np.linspace(returns_df['Market'].min(), returns_df['Market'].max(), 100)
                    y_line = results.params['const'] + beta * x_line
                    ax.plot(x_line, y_line, color='red', linewidth=2, label=f'Best Fit (β={beta:.2f})')
                    ax.set_xlabel("S&P 500 Excess Returns", fontsize=12)
                    ax.set_ylabel(f"{ticker_symbol} Excess Returns", fontsize=12)
                    ax.set_title(f"Beta Regression: {ticker_symbol} vs S&P 500", fontsize=14)
                    ax.legend()
                    ax.grid(True, alpha=0.3)
                    ax.axhline(y=0, color='black', linewidth=0.5)
                    ax.axvline(x=0, color='black', linewidth=0.5)
                    st.pyplot(fig)

                st.markdown("---")

                # Cost of Capital
                st.subheader("Cost of Capital Components")

                cost_of_equity = rf + beta * emrp
                cost_of_equity_lower = rf + beta_ci_lower * emrp
                cost_of_equity_upper = rf + beta_ci_upper * emrp

                spread = get_credit_spread(firm_rating, credit_spreads)
                cost_of_debt = rf + spread

                col1, col2, col3 = st.columns(3)
                col1.metric("Cost of Equity", f"{cost_of_equity:.2%}")
                col2.metric("Credit Spread", f"{spread:.2%}")
                col3.metric("Cost of Debt (pre-tax)", f"{cost_of_debt:.2%}")

                st.markdown("---")

                # WACC
                st.subheader("Weighted Average Cost of Capital")

                wacc = (w_E * cost_of_equity) + (w_D * cost_of_debt * (1 - marg_tax_rate))
                wacc_lower = (w_E * cost_of_equity_lower) + (w_D * cost_of_debt * (1 - marg_tax_rate))
                wacc_upper = (w_E * cost_of_equity_upper) + (w_D * cost_of_debt * (1 - marg_tax_rate))

                st.latex(r"WACC = w_E \cdot k_E + w_D \cdot k_D \cdot (1 - t)")

                col1, col2, col3 = st.columns(3)
                col1.metric("WACC (Lower CI)", f"{wacc_lower:.2%}")
                col2.metric("WACC (Estimate)", f"{wacc:.2%}")
                col3.metric("WACC (Upper CI)", f"{wacc_upper:.2%}")

                st.markdown("**WACC Summary**")
                wacc_summary = pd.DataFrame({
                    'Scenario': ['Lower CI', 'Estimate', 'Upper CI'],
                    'Beta': [f"{beta_ci_lower:.4f}", f"{beta:.4f}", f"{beta_ci_upper:.4f}"],
                    'Cost of Equity': [f"{cost_of_equity_lower:.2%}", f"{cost_of_equity:.2%}", f"{cost_of_equity_upper:.2%}"],
                    'WACC': [f"{wacc_lower:.2%}", f"{wacc:.2%}", f"{wacc_upper:.2%}"]
                })
                st.dataframe(wacc_summary, hide_index=True, use_container_width=True)

                # Store results in session state
                st.session_state.wacc_results = {
                    'wacc': wacc,
                    'wacc_lower': wacc_lower,
                    'wacc_upper': wacc_upper,
                    'beta': beta,
                    'beta_lower': beta_ci_lower,
                    'beta_upper': beta_ci_upper,
                    'cost_of_equity': cost_of_equity,
                    'cost_of_debt': cost_of_debt,
                    'marg_tax_rate': marg_tax_rate
                }

                st.success("WACC results saved! You can now proceed to Historical Analysis.")

            except Exception as e:
                st.error(f"An error occurred: {str(e)}")
                st.exception(e)
    else:
        if st.session_state.wacc_results:
            st.info("WACC has been calculated. Click 'Calculate WACC' to recalculate with new parameters.")
            wacc = st.session_state.wacc_results
            col1, col2, col3 = st.columns(3)
            col1.metric("WACC (Lower CI)", f"{wacc['wacc_lower']:.2%}")
            col2.metric("WACC (Estimate)", f"{wacc['wacc']:.2%}")
            col3.metric("WACC (Upper CI)", f"{wacc['wacc_upper']:.2%}")
        else:
            st.info("👆 Enter market parameters above and click **Calculate WACC** to begin.")


# =============================================================================
# HISTORICAL ANALYSIS TAB
# =============================================================================
with tab_historical:
    st.header("Historical Analysis")
    st.markdown("""
    Analyze historical financial performance to inform future projections:
    - **Growth Rates**: Revenue and EBIT growth
    - **Margins**: Gross margin and EBIT margin
    - **Reinvestment**: CapEx, D&A, and reinvestment rates
    """)

    # Historical Analysis inputs
    col1, col2 = st.columns(2)
    with col1:
        eff_tax_rate = st.number_input(
            "Effective Tax Rate (%)",
            min_value=0.0,
            max_value=50.0,
            value=19.0,
            step=1.0,
            key="eff_tax_input"
        ) / 100

    with col2:
        scale_option = st.selectbox(
            "Display Scale",
            options=["Millions ($M)", "Billions ($B)", "Thousands ($K)"],
            index=0,
            key="scale_input"
        )

    scale_map = {
        "Millions ($M)": (1_000_000, "M"),
        "Billions ($B)": (1_000_000_000, "B"),
        "Thousands ($K)": (1_000, "K")
    }
    scale_factor, scale_name = scale_map[scale_option]

    run_historical = st.button("Run Historical Analysis", type="primary", key="run_historical")

    st.markdown("---")

    if run_historical:
        with st.spinner("Fetching financial data..."):
            try:
                ticker = yf.Ticker(ticker_symbol)

                # -----------------------------------------------------------------
                # Income Statement
                # -----------------------------------------------------------------
                st.subheader("Income Statement Analysis")

                income_statement = ticker.income_stmt.T.sort_index()

                # Calculate margins
                income_statement['Gross Margin'] = income_statement['Gross Profit'] / income_statement['Total Revenue']
                income_statement['EBIT Margin'] = income_statement['EBIT'] / income_statement['Total Revenue']

                # Calculate growth rates
                income_statement['Revenue Growth'] = income_statement['Total Revenue'].pct_change()
                income_statement['EBIT Growth'] = income_statement['EBIT'].pct_change()

                # Display key income statement data
                is_display = income_statement[['Total Revenue', 'Gross Profit', 'EBIT']].copy()
                is_display = is_display / scale_factor
                is_display.index = is_display.index.strftime('%Y-%m-%d')

                st.markdown(f"**Key Income Statement Items (${scale_name})**")
                st.dataframe(is_display.style.format("{:,.2f}"), use_container_width=True)

                # -----------------------------------------------------------------
                # Balance Sheet - NWC
                # -----------------------------------------------------------------
                st.subheader("Working Capital Analysis")

                balance_sheet = ticker.balance_sheet.T.sort_index()

                # Calculate adjusted current assets and liabilities
                balance_sheet['Adj Current Assets'] = (
                    balance_sheet['Current Assets'] -
                    balance_sheet.get('Cash Cash Equivalents And Short Term Investments', 0)
                )
                balance_sheet['Adj Current Liabilities'] = (
                    balance_sheet['Current Liabilities'] -
                    balance_sheet.get('Current Debt And Capital Lease Obligation', 0)
                )

                # Calculate NWC and change
                balance_sheet['NWC'] = balance_sheet['Adj Current Assets'] - balance_sheet['Adj Current Liabilities']
                balance_sheet['Change in NWC'] = balance_sheet['NWC'].diff()

                nwc_display = balance_sheet[['NWC', 'Change in NWC']].copy() / scale_factor
                nwc_display.index = nwc_display.index.strftime('%Y-%m-%d')

                st.markdown(f"**Net Working Capital (${scale_name})**")
                st.dataframe(nwc_display.style.format("{:,.2f}"), use_container_width=True)

                # -----------------------------------------------------------------
                # Cash Flow Statement - CapEx and D&A
                # -----------------------------------------------------------------
                st.subheader("Cash Flow Analysis")

                cash_flows = ticker.cashflow.T.sort_index()

                # Make CapEx positive
                cash_flows['Capital Expenditure'] = -cash_flows['Capital Expenditure']

                # Merge with NWC data
                merged_cf = cash_flows.join(balance_sheet[['Change in NWC']])

                # Calculate Reinvestment
                merged_cf['Reinvestment'] = (
                    merged_cf['Capital Expenditure'] -
                    merged_cf['Depreciation And Amortization'] +
                    merged_cf['Change in NWC'].fillna(0)
                )

                cf_display = merged_cf[['Capital Expenditure', 'Depreciation And Amortization', 'Change in NWC', 'Reinvestment']].copy()
                cf_display = cf_display / scale_factor
                cf_display.index = cf_display.index.strftime('%Y-%m-%d')
                cf_display.columns = ['CapEx', 'D&A', 'Chg in NWC', 'Reinvestment']

                st.markdown(f"**Cash Flow Components (${scale_name})**")
                st.dataframe(cf_display.style.format("{:,.2f}"), use_container_width=True)

                # -----------------------------------------------------------------
                # NOPAT and Reinvestment Rate
                # -----------------------------------------------------------------
                st.subheader("NOPAT and Reinvestment Rate")

                # Calculate NOPAT
                income_statement['NOPAT'] = income_statement['EBIT'] * (1 - eff_tax_rate)

                # Merge NOPAT with reinvestment
                nopat_df = income_statement[['NOPAT']].copy()
                nopat_df = nopat_df.join(merged_cf[['Reinvestment']])
                nopat_df['Reinvestment Rate'] = nopat_df['Reinvestment'] / nopat_df['NOPAT']

                nopat_display = nopat_df.copy()
                nopat_display[['NOPAT', 'Reinvestment']] = nopat_display[['NOPAT', 'Reinvestment']] / scale_factor
                nopat_display.index = nopat_display.index.strftime('%Y-%m-%d')

                st.markdown(f"**NOPAT and Reinvestment (${scale_name})**")
                st.dataframe(
                    nopat_display.style.format({
                        'NOPAT': '{:,.2f}',
                        'Reinvestment': '{:,.2f}',
                        'Reinvestment Rate': '{:.2%}'
                    }),
                    use_container_width=True
                )

                # -----------------------------------------------------------------
                # Summary Statistics Table
                # -----------------------------------------------------------------
                st.markdown("---")
                st.subheader("Summary Statistics")

                df_stats = income_statement[['Revenue Growth', 'EBIT Growth', 'Gross Margin', 'EBIT Margin']].copy()
                df_stats = df_stats.join(nopat_df[['Reinvestment Rate']])
                df_stats['Tax Rate'] = eff_tax_rate
                df_stats.index = df_stats.index.strftime('%Y-%m-%d')

                st.dataframe(
                    df_stats.style.format({
                        'Revenue Growth': '{:.2%}',
                        'EBIT Growth': '{:.2%}',
                        'Gross Margin': '{:.2%}',
                        'EBIT Margin': '{:.2%}',
                        'Reinvestment Rate': '{:.2%}',
                        'Tax Rate': '{:.2%}'
                    }),
                    use_container_width=True
                )

                # Calculate averages (excluding first row which has NaN for growth)
                st.markdown("**Averages (excluding first year)**")
                avg_stats = df_stats.iloc[1:].mean()

                col1, col2, col3 = st.columns(3)
                col1.metric("Avg Revenue Growth", f"{avg_stats['Revenue Growth']:.2%}")
                col2.metric("Avg EBIT Growth", f"{avg_stats['EBIT Growth']:.2%}")
                col3.metric("Avg EBIT Margin", f"{avg_stats['EBIT Margin']:.2%}")

                col1, col2, col3 = st.columns(3)
                col1.metric("Avg Gross Margin", f"{avg_stats['Gross Margin']:.2%}")
                col2.metric("Avg Reinvestment Rate", f"{avg_stats['Reinvestment Rate']:.2%}")
                col3.metric("Effective Tax Rate", f"{eff_tax_rate:.2%}")

                # -----------------------------------------------------------------
                # Visualization
                # -----------------------------------------------------------------
                st.markdown("---")
                st.subheader("Historical Trends")

                col1, col2 = st.columns(2)

                with col1:
                    fig, ax = plt.subplots(figsize=(8, 5))
                    years = df_stats.index.tolist()
                    ax.bar(years, df_stats['Revenue Growth'].fillna(0) * 100, alpha=0.7, label='Revenue Growth')
                    ax.bar(years, df_stats['EBIT Growth'].fillna(0) * 100, alpha=0.7, label='EBIT Growth')
                    ax.set_ylabel("Growth Rate (%)")
                    ax.set_title("Revenue and EBIT Growth")
                    ax.legend()
                    ax.grid(True, alpha=0.3)
                    plt.xticks(rotation=45)
                    plt.tight_layout()
                    st.pyplot(fig)

                with col2:
                    fig, ax = plt.subplots(figsize=(8, 5))
                    ax.plot(years, df_stats['Gross Margin'] * 100, marker='o', label='Gross Margin')
                    ax.plot(years, df_stats['EBIT Margin'] * 100, marker='s', label='EBIT Margin')
                    ax.set_ylabel("Margin (%)")
                    ax.set_title("Gross and EBIT Margins")
                    ax.legend()
                    ax.grid(True, alpha=0.3)
                    plt.xticks(rotation=45)
                    plt.tight_layout()
                    st.pyplot(fig)

                # Store results in session state
                st.session_state.historical_results = {
                    'df_stats': df_stats,
                    'avg_revenue_growth': avg_stats['Revenue Growth'],
                    'avg_ebit_growth': avg_stats['EBIT Growth'],
                    'avg_ebit_margin': avg_stats['EBIT Margin'],
                    'avg_gross_margin': avg_stats['Gross Margin'],
                    'avg_reinvestment_rate': avg_stats['Reinvestment Rate'],
                    'eff_tax_rate': eff_tax_rate,
                    'ltm_revenue': income_statement['Total Revenue'].iloc[-1]
                }

                st.success("Historical analysis complete! Results saved for DCF model.")

            except Exception as e:
                st.error(f"An error occurred: {str(e)}")
                st.exception(e)
    else:
        if st.session_state.historical_results:
            st.info("Historical analysis has been run. Click 'Run Historical Analysis' to refresh.")
            hist = st.session_state.historical_results
            col1, col2, col3 = st.columns(3)
            col1.metric("Avg Revenue Growth", f"{hist['avg_revenue_growth']:.2%}")
            col2.metric("Avg EBIT Margin", f"{hist['avg_ebit_margin']:.2%}")
            col3.metric("Avg Reinvestment Rate", f"{hist['avg_reinvestment_rate']:.2%}")
        else:
            st.info("👆 Click **Run Historical Analysis** to fetch and analyze financial data.")


# =============================================================================
# DCF MODEL TAB
# =============================================================================
with tab_dcf:
    st.header("DCF Model")
    st.markdown("""
    Project future cash flows and estimate intrinsic share value:
    - **Projections**: Revenue growth, EBIT margin, reinvestment rate
    - **Terminal Value**: Gordon Growth Model
    - **Valuation**: Share price with uncertainty range
    """)

    # Check prerequisites
    if not st.session_state.wacc_results or not st.session_state.historical_results:
        st.warning("Please complete WACC Calculator and Historical Analysis first.")

        col1, col2 = st.columns(2)
        with col1:
            if st.session_state.wacc_results:
                st.success(f"✅ WACC: {st.session_state.wacc_results['wacc']:.2%}")
            else:
                st.error("❌ WACC not calculated")
        with col2:
            if st.session_state.historical_results:
                st.success("✅ Historical Analysis complete")
            else:
                st.error("❌ Historical Analysis not run")
    else:
        # Get data from session state
        wacc_data = st.session_state.wacc_results
        hist_data = st.session_state.historical_results

        st.markdown("---")
        st.subheader("Projection Assumptions")

        # Default values from historical analysis
        default_growth = hist_data.get('avg_revenue_growth', 0.10)
        default_margin = hist_data.get('avg_ebit_margin', 0.30)
        default_reinv = hist_data.get('avg_reinvestment_rate', 0.25)
        default_tax = hist_data.get('eff_tax_rate', 0.19)

        col1, col2 = st.columns(2)

        with col1:
            projection_years = st.slider(
                "Projection Period (years)",
                min_value=5,
                max_value=15,
                value=10,
                key="proj_years"
            )

            ss_growth = st.number_input(
                "Steady-State Growth Rate (%)",
                min_value=0.0,
                max_value=10.0,
                value=3.0,
                step=0.5,
                key="ss_growth"
            ) / 100

            eff_tax_rate_dcf = st.number_input(
                "Effective Tax Rate (%)",
                min_value=0.0,
                max_value=50.0,
                value=default_tax * 100,
                step=1.0,
                key="eff_tax_dcf"
            ) / 100

        with col2:
            st.markdown("**Pattern Type**")
            pattern_type = st.radio(
                "How should assumptions change over time?",
                ["Constant", "Linear Fade to Steady-State"],
                key="pattern_type",
                horizontal=True
            )

        st.markdown("---")

        # Growth rate assumptions
        st.markdown("**Revenue Growth Assumptions**")

        if pattern_type == "Constant":
            const_growth = st.slider(
                "Constant Revenue Growth (%)",
                min_value=0.0,
                max_value=30.0,
                value=min(default_growth * 100, 30.0),
                step=1.0,
                key="const_growth"
            ) / 100
            growth_pattern = [const_growth] * projection_years
        else:
            col1, col2 = st.columns(2)
            with col1:
                initial_growth = st.slider(
                    "Initial Growth Rate (%)",
                    min_value=0.0,
                    max_value=40.0,
                    value=min(default_growth * 100 * 1.5, 40.0),
                    step=1.0,
                    key="init_growth"
                ) / 100
            with col2:
                final_growth = st.slider(
                    "Final Growth Rate (%)",
                    min_value=0.0,
                    max_value=20.0,
                    value=max(ss_growth * 100 + 2, 5.0),
                    step=1.0,
                    key="final_growth"
                ) / 100
            # Linear interpolation
            growth_pattern = [
                initial_growth - (initial_growth - final_growth) * i / (projection_years - 1)
                for i in range(projection_years)
            ]

        # EBIT Margin assumptions
        st.markdown("**EBIT Margin Assumptions**")

        if pattern_type == "Constant":
            const_margin = st.slider(
                "Constant EBIT Margin (%)",
                min_value=0.0,
                max_value=60.0,
                value=min(default_margin * 100, 60.0),
                step=1.0,
                key="const_margin"
            ) / 100
            margin_pattern = [const_margin] * projection_years
        else:
            col1, col2 = st.columns(2)
            with col1:
                initial_margin = st.slider(
                    "Initial EBIT Margin (%)",
                    min_value=0.0,
                    max_value=60.0,
                    value=min(default_margin * 100, 60.0),
                    step=1.0,
                    key="init_margin"
                ) / 100
            with col2:
                final_margin = st.slider(
                    "Final EBIT Margin (%)",
                    min_value=0.0,
                    max_value=60.0,
                    value=min(default_margin * 100, 60.0),
                    step=1.0,
                    key="final_margin"
                ) / 100
            margin_pattern = [
                initial_margin - (initial_margin - final_margin) * i / (projection_years - 1)
                for i in range(projection_years)
            ]

        # Reinvestment Rate assumptions
        st.markdown("**Reinvestment Rate Assumptions**")

        if pattern_type == "Constant":
            const_reinv = st.slider(
                "Constant Reinvestment Rate (%)",
                min_value=0.0,
                max_value=80.0,
                value=min(max(default_reinv * 100, 10.0), 80.0),
                step=5.0,
                key="const_reinv"
            ) / 100
            reinv_pattern = [const_reinv] * projection_years
        else:
            col1, col2 = st.columns(2)
            with col1:
                initial_reinv = st.slider(
                    "Initial Reinvestment Rate (%)",
                    min_value=0.0,
                    max_value=80.0,
                    value=min(max(default_reinv * 100 * 1.5, 20.0), 80.0),
                    step=5.0,
                    key="init_reinv"
                ) / 100
            with col2:
                final_reinv = st.slider(
                    "Final Reinvestment Rate (%)",
                    min_value=0.0,
                    max_value=60.0,
                    value=min(max(default_reinv * 100 * 0.5, 10.0), 60.0),
                    step=5.0,
                    key="final_reinv"
                ) / 100
            reinv_pattern = [
                initial_reinv - (initial_reinv - final_reinv) * i / (projection_years - 1)
                for i in range(projection_years)
            ]

        # Display assumption patterns
        st.markdown("---")
        st.subheader("Assumption Preview")

        assumptions_df = pd.DataFrame({
            'Year': range(1, projection_years + 1),
            'Revenue Growth': growth_pattern,
            'EBIT Margin': margin_pattern,
            'Reinvestment Rate': reinv_pattern
        })
        assumptions_df = assumptions_df.set_index('Year')

        st.dataframe(
            assumptions_df.style.format({
                'Revenue Growth': '{:.1%}',
                'EBIT Margin': '{:.1%}',
                'Reinvestment Rate': '{:.1%}'
            }),
            use_container_width=True
        )

        run_dcf = st.button("Run DCF Valuation", type="primary", key="run_dcf")

        st.markdown("---")

        if run_dcf:
            with st.spinner("Running DCF valuation..."):
                try:
                    ticker = yf.Ticker(ticker_symbol)
                    info = ticker.info

                    # Get company data
                    shares_outstanding = info.get('sharesOutstanding', 0)
                    total_debt = info.get('totalDebt', 0)
                    total_cash = info.get('totalCash', 0)

                    if shares_outstanding == 0:
                        st.error("Could not retrieve shares outstanding.")
                        st.stop()

                    # Get LTM Revenue
                    quarterly_is = ticker.quarterly_income_stmt.T.sort_index()
                    ltm_data = quarterly_is.iloc[-4:]
                    ltm_revenue = ltm_data['Total Revenue'].sum()
                    most_recent_date = ltm_data.index[-1]

                    st.subheader(f"Starting Data for {company_name}")

                    scale_factor = 1_000_000
                    scale_name = "M"

                    col1, col2, col3, col4 = st.columns(4)
                    col1.metric("LTM Revenue", f"${ltm_revenue/scale_factor:,.0f}{scale_name}")
                    col2.metric("Shares Outstanding", f"{shares_outstanding/scale_factor:,.1f}{scale_name}")
                    col3.metric("Total Debt", f"${total_debt/scale_factor:,.0f}{scale_name}")
                    col4.metric("Total Cash", f"${total_cash/scale_factor:,.0f}{scale_name}")

                    # Create projection dates
                    freq_dict = {
                        1: 'YE-JAN', 2: 'YE-FEB', 3: 'YE-MAR', 4: 'YE-APR',
                        5: 'YE-MAY', 6: 'YE-JUN', 7: 'YE-JUL', 8: 'YE-AUG',
                        9: 'YE-SEP', 10: 'YE-OCT', 11: 'YE-NOV', 12: 'YE-DEC'
                    }
                    freq = freq_dict[most_recent_date.month]
                    new_dates = pd.date_range(start=most_recent_date, periods=projection_years + 1, freq=freq)

                    # Build projections dataframe
                    projections = pd.DataFrame(index=new_dates[1:])
                    projections['Year'] = range(1, projection_years + 1)
                    projections['Revenue Growth'] = growth_pattern
                    projections['EBIT Margin'] = margin_pattern
                    projections['Reinvestment Rate'] = reinv_pattern

                    # Calculate projected values
                    projections['Revenue'] = ltm_revenue * (1 + projections['Revenue Growth']).cumprod()
                    projections['EBIT'] = projections['Revenue'] * projections['EBIT Margin']
                    projections['NOPAT'] = projections['EBIT'] * (1 - eff_tax_rate_dcf)
                    projections['FCF'] = projections['NOPAT'] * (1 - projections['Reinvestment Rate'])

                    # Display projections
                    st.markdown("---")
                    st.subheader("Projected Financials")

                    proj_display = projections[['Revenue', 'EBIT', 'NOPAT', 'FCF']].copy() / scale_factor
                    proj_display.index = proj_display.index.strftime('%Y-%m-%d')

                    st.dataframe(
                        proj_display.style.format("{:,.0f}"),
                        use_container_width=True
                    )

                    # Calculate valuation for all three WACC scenarios
                    st.markdown("---")
                    st.subheader("Valuation Results")

                    wacc_scenarios = [
                        ('Lower CI', wacc_data['wacc_lower']),
                        ('Estimate', wacc_data['wacc']),
                        ('Upper CI', wacc_data['wacc_upper'])
                    ]

                    valuation_results = []

                    for scenario_name, wacc in wacc_scenarios:
                        # Discount FCF
                        pv_fcf = (projections['FCF'] / ((1 + wacc) ** projections['Year'])).sum()

                        # Terminal value (Gordon Growth Model)
                        terminal_fcf = projections['FCF'].iloc[-1] * (1 + ss_growth)
                        terminal_value = terminal_fcf / (wacc - ss_growth)
                        pv_terminal = terminal_value / ((1 + wacc) ** projection_years)

                        # Firm value and share price
                        firm_value = pv_fcf + pv_terminal
                        equity_value = firm_value - total_debt + total_cash
                        share_price = equity_value / shares_outstanding

                        valuation_results.append({
                            'Scenario': scenario_name,
                            'WACC': wacc,
                            'PV of FCF': pv_fcf,
                            'Terminal Value': terminal_value,
                            'PV of Terminal': pv_terminal,
                            'Firm Value': firm_value,
                            'Equity Value': equity_value,
                            'Share Price': share_price
                        })

                    val_df = pd.DataFrame(valuation_results)

                    # Display share price estimates
                    col1, col2, col3 = st.columns(3)
                    col1.metric(
                        "Share Price (Upper)",
                        f"${val_df[val_df['Scenario']=='Lower CI']['Share Price'].values[0]:,.2f}",
                        help="Using lower WACC = higher valuation"
                    )
                    col2.metric(
                        "Share Price (Base)",
                        f"${val_df[val_df['Scenario']=='Estimate']['Share Price'].values[0]:,.2f}"
                    )
                    col3.metric(
                        "Share Price (Lower)",
                        f"${val_df[val_df['Scenario']=='Upper CI']['Share Price'].values[0]:,.2f}",
                        help="Using higher WACC = lower valuation"
                    )

                    # Detailed valuation table
                    st.markdown("**Valuation Details**")

                    val_display = val_df.copy()
                    val_display['WACC'] = val_display['WACC'].apply(lambda x: f"{x:.2%}")
                    val_display['PV of FCF'] = val_display['PV of FCF'].apply(lambda x: f"${x/scale_factor:,.0f}{scale_name}")
                    val_display['Terminal Value'] = val_display['Terminal Value'].apply(lambda x: f"${x/scale_factor:,.0f}{scale_name}")
                    val_display['PV of Terminal'] = val_display['PV of Terminal'].apply(lambda x: f"${x/scale_factor:,.0f}{scale_name}")
                    val_display['Firm Value'] = val_display['Firm Value'].apply(lambda x: f"${x/scale_factor:,.0f}{scale_name}")
                    val_display['Equity Value'] = val_display['Equity Value'].apply(lambda x: f"${x/scale_factor:,.0f}{scale_name}")
                    val_display['Share Price'] = val_display['Share Price'].apply(lambda x: f"${x:,.2f}")

                    st.dataframe(val_display, hide_index=True, use_container_width=True)

                    # Visualization
                    st.markdown("---")
                    st.subheader("Valuation vs Historical Stock Price")

                    # Get historical price
                    hist_prices = ticker.history(period="1y")

                    # Extract share prices for plotting
                    upper_price = val_df[val_df['Scenario'] == 'Lower CI']['Share Price'].values[0]
                    base_price = val_df[val_df['Scenario'] == 'Estimate']['Share Price'].values[0]
                    lower_price = val_df[val_df['Scenario'] == 'Upper CI']['Share Price'].values[0]

                    fig, ax = plt.subplots(figsize=(12, 6))

                    # Plot historical price
                    ax.plot(hist_prices.index, hist_prices['Close'], linewidth=2, label='Historical Stock Price', color='blue')

                    # Plot DCF estimates
                    ax.axhline(y=upper_price, color='green', linestyle='--', linewidth=1.5, label=f'DCF Upper: ${upper_price:,.2f}')
                    ax.axhline(y=base_price, color='orange', linestyle='--', linewidth=2, label=f'DCF Base: ${base_price:,.2f}')
                    ax.axhline(y=lower_price, color='red', linestyle='--', linewidth=1.5, label=f'DCF Lower: ${lower_price:,.2f}')

                    # Shade valuation range
                    ax.fill_between(hist_prices.index, lower_price, upper_price, alpha=0.2, color='gray', label='Valuation Range')

                    ax.set_xlabel("Date", fontsize=12)
                    ax.set_ylabel("Stock Price (USD)", fontsize=12)
                    ax.set_title(f"{company_name} ({ticker_symbol}): Historical Price vs DCF Valuation", fontsize=14)
                    ax.legend(loc='upper left')
                    ax.grid(True, alpha=0.3)

                    plt.tight_layout()
                    st.pyplot(fig)

                    # Current price comparison
                    current_price = hist_prices['Close'].iloc[-1]
                    base_upside = (base_price - current_price) / current_price * 100

                    st.markdown("---")
                    st.subheader("Investment Implications")

                    col1, col2, col3 = st.columns(3)
                    col1.metric("Current Price", f"${current_price:,.2f}")
                    col2.metric("DCF Base Estimate", f"${base_price:,.2f}")
                    col3.metric("Implied Upside/Downside", f"{base_upside:+.1f}%")

                    if base_upside > 15:
                        st.success(f"The DCF model suggests {ticker_symbol} may be undervalued by {base_upside:.1f}%.")
                    elif base_upside < -15:
                        st.warning(f"The DCF model suggests {ticker_symbol} may be overvalued by {-base_upside:.1f}%.")
                    else:
                        st.info(f"The DCF model suggests {ticker_symbol} is trading close to fair value.")

                    st.success("DCF valuation complete!")

                except Exception as e:
                    st.error(f"An error occurred: {str(e)}")
                    st.exception(e)
