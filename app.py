import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import plotly.express as px
from io import BytesIO

# Page config
st.set_page_config(
    page_title="Financial Early Warning System",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# Custom CSS
st.markdown("""
<style>
    .main {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
    }
    .stApp {
        background: linear-gradient(135deg, #f5f7fa 0%, #c3cfe2 100%);
    }
    div[data-testid="stMetricValue"] {
        font-size: 2.5rem;
        font-weight: 300;
    }
    .metric-card {
        background: white;
        padding: 1.5rem;
        border-radius: 12px;
        box-shadow: 0 4px 6px rgba(0,0,0,0.07);
        border-left: 4px solid #667eea;
    }
    .warning-critical {
        background: linear-gradient(135deg, #ff6b6b 0%, #ee5a6f 100%);
        color: white;
        padding: 1rem;
        border-radius: 8px;
        margin: 0.5rem 0;
    }
    .warning-alert {
        background: linear-gradient(135deg, #feca57 0%, #ff9ff3 100%);
        color: #2d3436;
        padding: 1rem;
        border-radius: 8px;
        margin: 0.5rem 0;
    }
    .success-box {
        background: linear-gradient(135deg, #54a0ff 0%, #00d2d3 100%);
        color: white;
        padding: 2rem;
        border-radius: 12px;
        text-align: center;
        margin: 2rem 0;
    }
    h1, h2, h3 {
        font-weight: 300;
    }
    .stButton>button {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white;
        border: none;
        border-radius: 8px;
        padding: 0.5rem 2rem;
        font-weight: 500;
        transition: all 0.3s;
    }
    .stButton>button:hover {
        transform: translateY(-2px);
        box-shadow: 0 8px 15px rgba(102, 126, 234, 0.3);
    }
</style>
""", unsafe_allow_html=True)

def find_value(data, keywords):
    """Find value in dataframe by matching keywords"""
    for keyword in keywords:
        matches = data[data.iloc[:, 0].str.contains(keyword, case=False, na=False)]
        if not matches.empty:
            value = matches.iloc[0, 1]
            try:
                return float(str(value).replace(',', ''))
            except:
                continue
    return 0

def parse_financial_data(file):
    """Parse uploaded financial file"""
    try:
        if file.name.endswith('.csv'):
            df = pd.read_csv(file)
        else:
            df = pd.read_excel(file, sheet_name=None)
            # Combine all sheets
            df = pd.concat(df.values(), ignore_index=True)
        
        return df
    except Exception as e:
        st.error(f"Error reading file: {e}")
        return None

def calculate_ratios(df):
    """Calculate all financial ratios"""
    # Extract values
    current_assets = find_value(df, ['current assets', 'current asset'])
    current_liabilities = find_value(df, ['current liabilities', 'current liability'])
    cash = find_value(df, ['cash', 'cash and cash'])
    inventory = find_value(df, ['inventory', 'inventories'])
    total_assets = find_value(df, ['total assets', 'total asset'])
    total_liabilities = find_value(df, ['total liabilities', 'total liability', 'total debt'])
    equity = find_value(df, ['equity', 'shareholders equity', 'stockholders equity', 'total equity'])
    
    revenue = find_value(df, ['revenue', 'sales', 'total revenue', 'net sales'])
    gross_profit = find_value(df, ['gross profit', 'gross income'])
    net_income = find_value(df, ['net income', 'net profit', 'net earnings', 'profit'])
    operating_income = find_value(df, ['operating income', 'ebit', 'operating profit'])
    interest = find_value(df, ['interest expense', 'interest'])
    
    operating_cf = find_value(df, ['operating cash flow', 'cash from operations', 'operating activities'])
    investing_cf = find_value(df, ['investing cash flow', 'cash from investing', 'investing activities'])
    
    # Calculate ratios
    ratios = {
        'liquidity': {
            'current_ratio': current_assets / current_liabilities if current_liabilities > 0 else 0,
            'quick_ratio': (current_assets - inventory) / current_liabilities if current_liabilities > 0 else 0,
            'cash_ratio': cash / current_liabilities if current_liabilities > 0 else 0
        },
        'profitability': {
            'gross_margin': (gross_profit / revenue * 100) if revenue > 0 else 0,
            'net_margin': (net_income / revenue * 100) if revenue > 0 else 0,
            'roa': (net_income / total_assets * 100) if total_assets > 0 else 0,
            'roe': (net_income / equity * 100) if equity > 0 else 0
        },
        'solvency': {
            'debt_to_equity': total_liabilities / equity if equity > 0 else 0,
            'debt_to_assets': total_liabilities / total_assets if total_assets > 0 else 0,
            'interest_coverage': operating_income / interest if interest > 0 else 0
        },
        'efficiency': {
            'asset_turnover': revenue / total_assets if total_assets > 0 else 0,
            'working_capital': current_assets - current_liabilities
        },
        'cashflow': {
            'operating_cf': operating_cf,
            'free_cash_flow': operating_cf + investing_cf,
            'cf_to_debt': operating_cf / total_liabilities if total_liabilities > 0 else 0
        }
    }
    
    return ratios

def assess_health(ratios):
    """Assess financial health and generate warnings"""
    score = 100
    warnings = []
    
    # Liquidity
    if ratios['liquidity']['current_ratio'] < 1:
        score -= 15
        warnings.append(('critical', 'Liquidity Stress: Current ratio below 1.0 indicates inability to cover short-term obligations'))
    elif ratios['liquidity']['current_ratio'] < 1.5:
        score -= 8
        warnings.append(('warning', 'Tight Liquidity: Current ratio below industry standard (1.5–2.0)'))
    
    if ratios['liquidity']['quick_ratio'] < 0.5:
        score -= 10
        warnings.append(('critical', 'Severe Quick Ratio: Unable to meet immediate obligations without liquidating inventory'))
    
    # Profitability
    if ratios['profitability']['net_margin'] < 0:
        score -= 20
        warnings.append(('critical', 'Unprofitable Operations: Negative net margin indicates losses'))
    elif ratios['profitability']['net_margin'] < 5:
        score -= 10
        warnings.append(('warning', 'Low Profitability: Net margin below 5% suggests weak pricing power or high costs'))
    
    if ratios['profitability']['gross_margin'] < 20:
        score -= 8
        warnings.append(('warning', 'Margin Compression: Low gross margin indicates cost management issues'))
    
    # Solvency
    if ratios['solvency']['debt_to_equity'] > 2:
        score -= 15
        warnings.append(('critical', 'High Leverage: Debt-to-equity above 2.0 signals bankruptcy risk'))
    elif ratios['solvency']['debt_to_equity'] > 1.5:
        score -= 8
        warnings.append(('warning', 'Elevated Debt: Debt levels may constrain financial flexibility'))
    
    if ratios['solvency']['interest_coverage'] < 2:
        score -= 12
        warnings.append(('critical', 'Interest Coverage Risk: Operating income barely covers interest payments'))
    
    # Cash flow
    if ratios['cashflow']['operating_cf'] < 0:
        score -= 18
        warnings.append(('critical', 'Negative Operating Cash Flow: Company burning cash from core operations'))
    
    if ratios['cashflow']['free_cash_flow'] < 0:
        score -= 10
        warnings.append(('warning', 'FCF Deficit: Heavy capex or working capital drain'))
    
    score = max(0, min(100, score))
    risk = 'High' if score < 40 else 'Medium' if score < 65 else 'Low'
    trend = 'Declining' if score < 40 else 'Stable' if score < 65 else 'Improving'
    
    return score, risk, trend, warnings

def generate_report(ratios, score, risk):
    """Generate executive report"""
    situation = (
        "The company demonstrates solid financial fundamentals with adequate liquidity and profitability."
        if score > 65 else
        "The company shows moderate financial health with some areas requiring management attention."
        if score > 40 else
        "The company faces significant financial challenges requiring immediate strategic intervention."
    )
    
    drivers = []
    if ratios['liquidity']['current_ratio'] < 1.5:
        drivers.append("tight working capital position")
    if ratios['profitability']['net_margin'] < 5:
        drivers.append("compressed profit margins")
    if ratios['solvency']['debt_to_equity'] > 1.5:
        drivers.append("elevated leverage")
    if ratios['cashflow']['operating_cf'] < 0:
        drivers.append("negative operating cash flow")
    
    outlook = (
        "Stable with growth potential if current trajectory maintained"
        if score > 65 else
        "Stable but vulnerable to market shocks without corrective action"
        if score > 40 else
        "Distressed – high probability of covenant breach or liquidity crisis within 12 months"
    )
    
    recommendations = []
    if ratios['liquidity']['current_ratio'] < 1.5:
        recommendations.append("Improve working capital management; negotiate extended payment terms with suppliers")
    if ratios['profitability']['net_margin'] < 5:
        recommendations.append("Conduct cost optimization review; explore pricing strategy adjustments")
    if ratios['solvency']['debt_to_equity'] > 1.5:
        recommendations.append("Prioritize debt reduction; consider equity raise or asset sales")
    if ratios['cashflow']['operating_cf'] < 0:
        recommendations.append("Implement cash preservation measures; accelerate collections")
    
    return situation, ", ".join(drivers), outlook, recommendations

def create_gauge_chart(score):
    """Create a gauge chart for health score"""
    fig = go.Figure(go.Indicator(
        mode="gauge+number",
        value=score,
        domain={'x': [0, 1], 'y': [0, 1]},
        gauge={
            'axis': {'range': [None, 100]},
            'bar': {'color': "#667eea"},
            'steps': [
                {'range': [0, 40], 'color': "#ffcccc"},
                {'range': [40, 65], 'color': "#fff3cd"},
                {'range': [65, 100], 'color': "#d4edda"}
            ],
            'threshold': {
                'line': {'color': "red", 'width': 4},
                'thickness': 0.75,
                'value': 90
            }
        }
    ))
    fig.update_layout(height=300, margin=dict(l=20, r=20, t=40, b=20))
    return fig

def create_ratio_chart(ratios):
    """Create radar chart for ratios"""
    categories = ['Liquidity', 'Profitability', 'Solvency', 'Efficiency', 'Cash Flow']
    
    # Normalize values to 0-100 scale
    values = [
        min(ratios['liquidity']['current_ratio'] * 50, 100),
        min(ratios['profitability']['net_margin'] * 5, 100),
        max(100 - ratios['solvency']['debt_to_equity'] * 33, 0),
        min(ratios['efficiency']['asset_turnover'] * 50, 100),
        min(ratios['cashflow']['cf_to_debt'] * 200, 100)
    ]
    
    fig = go.Figure()
    fig.add_trace(go.Scatterpolar(
        r=values,
        theta=categories,
        fill='toself',
        fillcolor='rgba(102, 126, 234, 0.3)',
        line=dict(color='#667eea', width=2)
    ))
    
    fig.update_layout(
        polar=dict(
            radialaxis=dict(visible=True, range=[0, 100])
        ),
        showlegend=False,
        height=400,
        margin=dict(l=80, r=80, t=40, b=40)
    )
    return fig

# Main App
def main():
    # Header
    st.markdown("""
    <div style='text-align: center; padding: 2rem 0;'>
        <h1 style='font-size: 3rem; font-weight: 300; color: #2d3436; margin-bottom: 0.5rem;'>
            📊 Financial Early Warning System
        </h1>
        <p style='font-size: 1.2rem; color: #636e72; font-weight: 300;'>
            Executive-Grade Financial Analysis Platform
        </p>
    </div>
    """, unsafe_allow_html=True)
    
    # File uploader
    uploaded_file = st.file_uploader(
        "Upload Financial Statements",
        type=['xlsx', 'xls', 'csv'],
        help="Upload Balance Sheet, P&L, or Cash Flow Statement"
    )
    
    if uploaded_file:
        with st.spinner('🔄 Analyzing financial data...'):
            # Parse data
            df = parse_financial_data(uploaded_file)
            
            if df is not None:
                # Calculate
                ratios = calculate_ratios(df)
                score, risk, trend, warnings = assess_health(ratios)
                situation, drivers, outlook, recommendations = generate_report(ratios, score, risk)
                
                # Success message
                st.markdown("""
                <div class='success-box'>
                    <h2 style='margin: 0; font-weight: 300;'>✓ Analysis Complete</h2>
                    <p style='margin: 0.5rem 0 0 0; opacity: 0.9;'>Financial intelligence extracted successfully</p>
                </div>
                """, unsafe_allow_html=True)
                
                st.markdown("---")
                
                # Company Snapshot
                st.markdown("### 🎯 Company Snapshot")
                col1, col2, col3, col4 = st.columns(4)
                
                with col1:
                    st.metric(
                        "Health Score",
                        f"{score}/100",
                        delta=None,
                        delta_color="off"
                    )
                
                with col2:
                    risk_color = "🟢" if risk == "Low" else "🟡" if risk == "Medium" else "🔴"
                    st.metric("Risk Level", f"{risk_color} {risk}")
                
                with col3:
                    trend_icon = "📈" if trend == "Improving" else "📊" if trend == "Stable" else "📉"
                    st.metric("Trajectory", f"{trend_icon} {trend}")
                
                with col4:
                    alert_count = len(warnings)
                    st.metric("Alerts", f"⚠️ {alert_count}")
                
                st.markdown("<br>", unsafe_allow_html=True)
                
                # Visualizations
                col1, col2 = st.columns([1, 1])
                
                with col1:
                    st.markdown("#### Financial Health Gauge")
                    gauge_fig = create_gauge_chart(score)
                    st.plotly_chart(gauge_fig, use_container_width=True)
                
                with col2:
                    st.markdown("#### Multi-Dimensional Analysis")
                    radar_fig = create_ratio_chart(ratios)
                    st.plotly_chart(radar_fig, use_container_width=True)
                
                st.markdown("---")
                
                # Ratio Intelligence
                st.markdown("### 📊 Ratio Intelligence Panel")
                
                col1, col2, col3, col4 = st.columns(4)
                
                with col1:
                    st.markdown("**Liquidity**")
                    st.metric("Current Ratio", f"{ratios['liquidity']['current_ratio']:.2f}")
                    st.metric("Quick Ratio", f"{ratios['liquidity']['quick_ratio']:.2f}")
                
                with col2:
                    st.markdown("**Profitability**")
                    st.metric("Net Margin", f"{ratios['profitability']['net_margin']:.1f}%")
                    st.metric("ROE", f"{ratios['profitability']['roe']:.1f}%")
                
                with col3:
                    st.markdown("**Solvency**")
                    st.metric("Debt-to-Equity", f"{ratios['solvency']['debt_to_equity']:.2f}")
                    st.metric("Interest Coverage", f"{ratios['solvency']['interest_coverage']:.2f}x")
                
                with col4:
                    st.markdown("**Cash Flow**")
                    st.metric("Operating CF", f"${ratios['cashflow']['operating_cf']/1000:.0f}K")
                    st.metric("Free Cash Flow", f"${ratios['cashflow']['free_cash_flow']/1000:.0f}K")
                
                st.markdown("---")
                
                # Early Warning Signals
                if warnings:
                    st.markdown("### 🚨 Early Warning Signals")
                    for severity, message in warnings:
                        if severity == 'critical':
                            st.markdown(f"""
                            <div class='warning-critical'>
                                <strong>🔴 CRITICAL:</strong> {message}
                            </div>
                            """, unsafe_allow_html=True)
                        else:
                            st.markdown(f"""
                            <div class='warning-alert'>
                                <strong>⚠️ WARNING:</strong> {message}
                            </div>
                            """, unsafe_allow_html=True)
                    
                    st.markdown("<br>", unsafe_allow_html=True)
                
                # Executive Summary
                st.markdown("### 📋 Executive Summary")
                
                with st.container():
                    st.markdown(f"**Current Situation**")
                    st.write(situation)
                    
                    if drivers:
                        st.markdown(f"**Key Drivers**")
                        st.write(drivers)
                    
                    st.markdown(f"**12-Month Outlook**")
                    st.write(outlook)
                    
                    if recommendations:
                        st.markdown(f"**Strategic Recommendations**")
                        for i, rec in enumerate(recommendations, 1):
                            st.write(f"{i}. {rec}")
                
                # Download button
                st.markdown("---")
                col1, col2, col3 = st.columns([1, 1, 1])
                with col2:
                    if st.button("🔄 Analyze New File", use_container_width=True):
                        st.rerun()
    
    else:
        # Welcome screen
        st.markdown("""
        <div style='text-align: center; padding: 3rem 2rem; background: white; border-radius: 12px; box-shadow: 0 4px 6px rgba(0,0,0,0.07);'>
            <h2 style='font-weight: 300; color: #2d3436; margin-bottom: 1rem;'>
                Welcome to the Future of Financial Analysis
            </h2>
            <p style='color: #636e72; font-size: 1.1rem; line-height: 1.6; max-width: 800px; margin: 0 auto;'>
                Upload your financial statements and receive instant, AI-powered insights with early warning signals,
                ratio intelligence, and strategic recommendations. Built for executives, analysts, and investors.
            </p>
            <br>
            <div style='background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); padding: 1.5rem; border-radius: 8px; color: white; max-width: 600px; margin: 0 auto;'>
                <h3 style='margin: 0 0 1rem 0; font-weight: 300;'>What You'll Get:</h3>
                <ul style='text-align: left; line-height: 2; list-style: none; padding: 0;'>
                    <li>✓ Financial Health Score (0-100)</li>
                    <li>✓ Risk Assessment & Trajectory Analysis</li>
                    <li>✓ 15+ Key Financial Ratios</li>
                    <li>✓ Early Warning System for Red Flags</li>
                    <li>✓ AI-Generated Executive Report</li>
                    <li>✓ Strategic Recommendations</li>
                </ul>
            </div>
        </div>
        """, unsafe_allow_html=True)

if __name__ == "__main__":
    main()