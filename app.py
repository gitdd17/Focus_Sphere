import streamlit as st
import pandas as pd
import requests
from config import FIREBASE_API_KEY, REALTIME_DB_URL # Import your keys/URL

# --- CONFIGURATION ---
# Define the URL path to fetch all metrics data
FIREBASE_URL = f"{REALTIME_DB_URL}/metrics.json?auth={FIREBASE_API_KEY}" 

# Inject custom CSS for a cleaner, modern look, stylish KPI cards, and animations
st.markdown(
    """
    <style>
    /* Global Streamlit Overrides - Use White Background and Black Text */
    .stApp {
        background-color: #ffffff; /* Pure White background */
        color: #333333; /* Default text color set to dark gray/near black */
    }
    .stBlock {
        border-radius: 10px;
    }
    
    /* Target Streamlit Headers/Titles for Blue Color */
    h1, h2, h3 {
        color: #007bff; /* Primary Blue for headings (Kept for blue/white theme accent) */
    }
    
    /* Animation Keyframes */
    @keyframes pulse-shadow {
        0% { box-shadow: 0 4px 12px rgba(0, 0, 0, 0.08); }
        50% { box-shadow: 0 6px 16px rgba(0, 0, 0, 0.12); }
        100% { box-shadow: 0 4px 12px rgba(0, 0, 0, 0.08); }
    }

    /* Custom Card Styling for KPIs */
    .metric-card {
        padding: 20px;
        border-radius: 12px;
        box-shadow: 0 4px 12px rgba(0, 0, 0, 0.08);
        text-align: center;
        margin-bottom: 20px;
        transition: transform 0.2s;
        height: 150px;
        display: flex;
        flex-direction: column;
        justify-content: center;
        animation: pulse-shadow 4s infinite ease-in-out; /* Subtle animation added */
    }
    .metric-card:hover {
        transform: translateY(-5px);
    }
    .metric-title {
        font-size: 16px;
        color: #333333; /* Changed to dark gray for clear, near-black text */
        margin-bottom: 5px;
        font-weight: 600;
    }
    .metric-value {
        font-size: 40px;
        font-weight: 700;
        line-height: 1.1;
    }
    
    /* Specific Card Background/Border Colors (light and complementary) */
    .focus-card { background-color: #e6f7ff; border-left: 5px solid #007bff; }
    .switch-card { background-color: #f0f8ff; border-left: 5px solid #007bff; }
    .burnout-card { background-color: #f0f8ff; border-left: 5px solid #007bff; }
    
    /* Specific Value Text Colors (used in create_kpi_card - kept for signaling risk) */
    .burnout-low { color: #28a745; } /* Green */
    .burnout-medium { color: #ff9900; } /* Orange */
    .burnout-high { color: #dc3545; } /* Red */

    /* Privacy Alert Styling - Used primary green for trust */
    .privacy-box {
        padding: 20px;
        border-radius: 12px;
        background-color: #e9f7e9;
        border: 2px solid #28a745;
        margin-top: 20px;
    }
    .privacy-box h4 {
        color: #155724;
    }
    .privacy-box ul {
        margin-left: -15px;
    }
    
    </style>
    """, unsafe_allow_html=True
)

st.set_page_config(layout="wide", page_title="FocusSphere: Privacy-First Productivity")

# --- DATA FETCHING FUNCTION ---
@st.cache_data(ttl=60) # Caches data for 60 seconds to save on API calls
def fetch_metrics():
    """Fetches all records from the Firebase Realtime Database."""
    try:
        response = requests.get(FIREBASE_URL)
        response.raise_for_status() # Check for HTTP errors

        data = response.json()
        
        if data:
            # Realtime DB returns a dict with auto-generated keys; convert to a list of records
            records = [item for item in data.values()]
            df = pd.DataFrame(records)
            
            # Data Cleaning and Type Conversion
            df['timestamp'] = pd.to_datetime(df['timestamp'])
            for col in ['focus_minutes', 'context_switch_count', 'burnout_score']:
                # Ensure all key metrics are treated as numbers
                df[col] = pd.to_numeric(df[col], errors='coerce').fillna(0)
            
            return df
        return pd.DataFrame()
        
    except requests.exceptions.RequestException as e:
        st.error(f"❌ DASHBOARD ERROR: Failed to fetch data. Check your REALTIME_DB_URL and API Key in config.py. Error: {e}")
        return pd.DataFrame()


# --- Custom KPI Card Function ---
def create_kpi_card(title, value, unit, css_class, value_class=""):
    """
    Generates a styled KPI card using custom HTML/CSS.
    value_class is used to apply a specific color class to the metric value text.
    """
    # value_class is used here for color (e.g., 'burnout-high')
    value_html = f'<div class="metric-value {value_class}">{value}{unit}</div>'
        
    html = f"""
    <div class="metric-card {css_class}">
        <div class="metric-title">{title}</div>
        {value_html}
    </div>
    """
    st.markdown(html, unsafe_allow_html=True)


# --- STREAMLIT DASHBOARD LAYOUT ---
st.title("FocusSphere Analytics")
st.markdown("### Team Productivity Overview (Privacy-Aware)")

# Fetch and process data
df = fetch_metrics()

if not df.empty:
    
    st.markdown("---")
    
    # Get the latest metric for each employee ID
    latest_metrics = df.groupby('employee_id').agg({
        'focus_minutes': 'last', 
        'context_switch_count': 'last',
        'burnout_score': 'last'
    }).reset_index()

    # Calculate overall team averages
    avg_focus = latest_metrics['focus_minutes'].mean()
    avg_burnout = latest_metrics['burnout_score'].mean()
    total_switches = latest_metrics['context_switch_count'].sum()

    # Determine Burnout Color Class (used in create_kpi_card)
    if avg_burnout >= 0.5:
        burnout_color_class = "burnout-high"
    elif avg_burnout >= 0.2:
        burnout_color_class = "burnout-medium"
    else:
        burnout_color_class = "burnout-low"


    # --- 4.3 Visualize Key Performance Indicators (KPIs) with custom cards ---
    st.header("Key Team Metrics")
    col1, col2, col3 = st.columns(3)
    
    with col1:
        create_kpi_card(
            title="Avg. Employee Focus Time", 
            value=f"{avg_focus:.0f}", 
            unit=" min", 
            css_class="focus-card"
        )
    
    with col2:
        create_kpi_card(
            title="Total Team Context Switches", 
            value=f"{total_switches:.0f}", 
            unit="", 
            css_class="switch-card"
        )

    with col3:
        # Pass the specific color class for the value text (using green/orange/red for risk)
        create_kpi_card(
            title="Avg. Team Burnout Risk Score", 
            value=f"{avg_burnout:.2f}", 
            unit="", 
            css_class="burnout-card",
            value_class=burnout_color_class
        )
        
    st.markdown("---")
    
    # --- Focus Time and Burnout Trend Chart ---
    st.header("Focus & Burnout Trend (Last 10 Measurements)")
    st.caption("Tracking the team's combined performance over recent activity.")
    
    # Group data by time (e.g., last 10 submissions) for the line chart
    # We take the last N points to show the trend during the demo
    time_series_data = df.sort_values(by='timestamp').tail(10) 
    
    # Create a simplified 'Time' column for the X-axis
    time_series_data['Time'] = time_series_data['timestamp'].dt.strftime('%H:%M:%S')

    # Create a trend line chart
    st.line_chart(
        time_series_data, 
        x='Time', 
        y=['focus_minutes', 'burnout_score'], 
        height=350,
        color=['#007bff', '#dc3545'] # Focus (Blue), Burnout (Red)
    )

    # --- Employee-Level Data Table ---
    st.header("Individual Employee Metrics (Anonymized View)")
    st.caption("Identify potential issues early by sorting by Burnout Score.")
    
    # Sort by highest burnout risk for easy analysis
    latest_metrics = latest_metrics.sort_values(by='burnout_score', ascending=False)
    
    # Display the table with formatting
    st.dataframe(
        latest_metrics, 
        use_container_width=True, 
        column_config={
            "employee_id": st.column_config.TextColumn("Employee ID (Anonymous)"),
            "focus_minutes": st.column_config.ProgressColumn(
                "Focus Minutes (Last Metric)", 
                help="Minutes of uninterrupted work reported in the last cycle.", 
                format="%f min", 
                min_value=0, 
                max_value=max(latest_metrics['focus_minutes'].max(), 60) # Max 60 for better visualization
            ),
            "context_switch_count": st.column_config.NumberColumn(
                "Context Switches (Last Metric)", 
                format="%d switches"
            ),
            "burnout_score": st.column_config.NumberColumn(
                "Burnout Risk Score (Last Metric)", 
                format="%.2f",
                help="A higher score (closer to 1.0) indicates higher risk."
            )
        }
    )

else:
    st.warning("⏳ Waiting for data. Please run the Python agent (`python agent.py`) to start collecting anonymous metrics.")


# --- CRUCIAL PRIVACY PITCH SECTION (Refined Styling) ---
st.markdown("---")
st.header("🔒 Privacy-First Compliance")
st.markdown("""
<div class="privacy-box">
    <h4>CODEZAP 2025 Requirement: AI Behavioral Analytics without Surveillance</h4>
    <ul>
        <li><b>No Surveillance:</b> The local agent does NOT take screenshots, record keystrokes, or transmit private application names.</li>
        <li><b>Anonymization:</b> ONLY the calculated, high-level metrics (Focus Minutes, Context Switch Count, Burnout Score) are sent to this cloud dashboard. The Employee ID is a non-personal hash.</li>
        <li><b>Ethical Goal Met:</b> FocusSphere provides management with actionable insights while guaranteeing that individual employee screen activity remains <b>private and secure</b>.</li>
    </ul>
</div>
""", unsafe_allow_html=True)
