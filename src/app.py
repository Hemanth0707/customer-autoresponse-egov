import streamlit as st
import os
import pandas as pd
import time
import asyncio
from typing import List, Dict, Any, Optional
from dotenv import load_dotenv

# Flexible imports to support running from root or src directory
try:
    from src.engine import analyze_complaint, generate_auto_response, batch_analyze_async
    from src.schemas import ComplaintAnalysis
except ImportError:
    from engine import analyze_complaint, generate_auto_response, batch_analyze_async
    from schemas import ComplaintAnalysis

# Load environment variables
load_dotenv()

# Page Configuration
st.set_page_config(
    page_title="Intelligent E-Governance Portal",
    page_icon="🏛️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for Premium Design
st.markdown("""
<style>
    /* Main Layout Styling */
    .main {
        background-color: #f8f9fa;
    }
    
    /* Header and Title Styles */
    .portal-header {
        background: linear-gradient(135deg, #1e3a8a 0%, #3b82f6 100%);
        color: white;
        padding: 2.5rem;
        border-radius: 12px;
        margin-bottom: 2rem;
        box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
    }
    .portal-header h1 {
        margin: 0;
        font-family: 'Inter', sans-serif;
        font-weight: 800;
        font-size: 2.25rem;
    }
    .portal-header p {
        margin-top: 0.5rem;
        font-size: 1.1rem;
        opacity: 0.9;
    }
    
    /* Card Styles */
    .dashboard-card {
        background-color: white;
        padding: 1.5rem;
        border-radius: 8px;
        box-shadow: 0 2px 4px rgba(0, 0, 0, 0.05);
        border-left: 5px solid #3b82f6;
        margin-bottom: 1.5rem;
    }
    .dashboard-card-title {
        font-size: 1.2rem;
        font-weight: 700;
        color: #1e293b;
        margin-bottom: 1rem;
    }
    
    /* Badge Styling */
    .badge {
        display: inline-block;
        padding: 0.35rem 0.75rem;
        font-size: 0.8rem;
        font-weight: 700;
        line-height: 1;
        text-align: center;
        white-space: nowrap;
        vertical-align: baseline;
        border-radius: 12px;
        margin: 2px;
        text-transform: uppercase;
    }
    .badge-critical {
        background-color: #ffebee;
        color: #c62828;
        border: 1px solid #ef5350;
    }
    .badge-high {
        background-color: #fff3e0;
        color: #ef6c00;
        border: 1px solid #ffb74d;
    }
    .badge-medium {
        background-color: #e3f2fd;
        color: #1565c0;
        border: 1px solid #64b5f6;
    }
    .badge-low {
        background-color: #e8f5e9;
        color: #2e7d32;
        border: 1px solid #81c784;
    }
    
    /* Keyword Badge */
    .badge-keyword {
        background-color: #eceff1;
        color: #37474f;
        border: 1px solid #b0bec5;
        border-radius: 4px;
        font-weight: 500;
        text-transform: none;
    }
</style>
""", unsafe_allow_html=True)

# Helper function to render CSS badges
def render_badge(text: str, level: str) -> str:
    level_lower = level.lower()
    if level_lower == "critical":
        badge_class = "badge-critical"
    elif level_lower == "high":
        badge_class = "badge-high"
    elif level_lower in ["medium", "neutral"]:
        badge_class = "badge-medium"
    elif level_lower in ["low", "positive"]:
        badge_class = "badge-low"
    else:
        badge_class = "badge-keyword"
    return f'<span class="badge {badge_class}">{text}</span>'

# Helper function to handle async loop execution safely
def run_async_loop(coro):
    try:
        return asyncio.run(coro)
    except RuntimeError:
        # Fallback if loop is already running in thread
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        return loop.run_until_complete(coro)

# Pre-loaded Demo Complaints
DEMO_COMPLAINTS = {
    "Select a Demo Complaint...": None,
    "Demo 1: Potholes & Infrastructure (HIGH)": {
        "citizen_name": "Ramesh Kumar",
        "complaint_id": "EGP-2024-001",
        "complaint_text": "The main road connecting Sector 12 to Sector 15 has developed massive potholes over the past two months following the monsoon season. Three motorcyclists have already been injured due to these potholes. Despite multiple complaints to the local ward office, no action has been taken. The road becomes extremely dangerous at night due to poor lighting combined with these deep potholes."
    },
    "Demo 2: Water Supply Interruption (CRITICAL)": {
        "citizen_name": "Priya Sharma",
        "complaint_id": "EGP-2024-002",
        "complaint_text": "Our entire colony (approximately 200 households) has not received water supply for the past 5 days. The situation is critical as elderly residents and children are suffering. People are forced to buy water at exorbitant prices. The water tankers promised by the municipal office have not arrived. Some residents have developed waterborne illness symptoms. This is a public health emergency that needs immediate resolution."
    },
    "Demo 3: Inflated Power Bills (MEDIUM)": {
        "citizen_name": "Suresh Patel",
        "complaint_id": "EGP-2024-003",
        "complaint_text": "I have been receiving inflated electricity bills for the past 3 months. My average monthly consumption is around 150 units, but the bill shows 890 units for this month. When I visited the electricity office, they told me to submit a written complaint. I have submitted 2 complaints already but received no response. Please look into this meter reading discrepancy and issue a corrected bill."
    },
    "Demo 4: Missing School Teacher (MEDIUM)": {
        "citizen_name": "Anita Devi",
        "complaint_id": "EGP-2024-004",
        "complaint_text": "The government school in our village (Village Rampur, District Meerut) has not had a mathematics teacher for the past 6 months. Classes 8, 9, and 10 students are severely affected. The headmaster has informed us that the position is vacant but the education department has not taken any steps. Board examinations are approaching and students are at risk of failing due to no instruction in mathematics."
    }
}

# Streamlit App Session States initialization
if "citizen_name_input" not in st.session_state:
    st.session_state.citizen_name_input = ""
if "complaint_id_input" not in st.session_state:
    st.session_state.complaint_id_input = ""
if "complaint_text_input" not in st.session_state:
    st.session_state.complaint_text_input = ""

if "single_analysis" not in st.session_state:
    st.session_state.single_analysis = None
if "single_response" not in st.session_state:
    st.session_state.single_response = None

# Callback for demo loading
def load_demo_callback():
    demo_key = st.session_state.demo_selection
    if demo_key and demo_key in DEMO_COMPLAINTS and DEMO_COMPLAINTS[demo_key]:
        demo = DEMO_COMPLAINTS[demo_key]
        st.session_state.citizen_name_input = demo["citizen_name"]
        st.session_state.complaint_id_input = demo["complaint_id"]
        st.session_state.complaint_text_input = demo["complaint_text"]
    else:
        st.session_state.citizen_name_input = ""
        st.session_state.complaint_id_input = ""
        st.session_state.complaint_text_input = ""

# Sidebar Configuration
st.sidebar.image("https://img.icons8.com/color/96/000000/government.png", width=70)
st.sidebar.title("System Settings")

# 1. API Key Override input
env_api_key = os.getenv("GROQ_API_KEY")
api_key_placeholder = "••••••••••••••••" if env_api_key else "Enter Groq API Key..."
api_key_input = st.sidebar.text_input(
    "Groq API Key Override",
    type="password",
    placeholder=api_key_placeholder,
    help="Default loads from your local .env file if it's set."
)
# Use input or fall back to env key
active_api_key = api_key_input if api_key_input else env_api_key

if active_api_key:
    st.sidebar.success("Groq API Key Active")
else:
    st.sidebar.warning("Groq API Key is missing. Provide key above or in .env.")

# 2. LLM Model Selection
llm_model = st.sidebar.selectbox(
    "Select LLM Model",
    options=["llama-3.1-8b-instant", "llama-3.3-70b-specdec", "llama3-70b-8192"],
    index=0,
    help="Fast or high-capacity Groq LLM model to run tasks."
)

st.sidebar.markdown("---")
st.sidebar.subheader("Demo Sandbox")

# 3. Load Demo presets dropdown
st.sidebar.selectbox(
    "Pre-loaded Complaints",
    options=list(DEMO_COMPLAINTS.keys()),
    key="demo_selection",
    on_change=load_demo_callback,
    help="Instantly load realistic citizen complaints of varying departments and severities."
)

st.sidebar.markdown("""
<div style="font-size: 0.8rem; color: #64748b; margin-top: 2rem;">
    <b>Intelligent E-Governance Portal</b><br/>
    Production-ready AI refactored implementation for ML Engineering portfolios.
</div>
""", unsafe_allow_html=True)

# Main Dashboard View Header
st.markdown("""
<div class="portal-header">
    <h1>🏛️ E-Governance Grievance Center</h1>
    <p>AI-Powered Ticket Ingestion, Smart Classification, Sentiment Analysis & Automated Acknowledgement System</p>
</div>
""", unsafe_allow_html=True)

# App Navigation Tabs
tab_single, tab_batch = st.tabs(["📥 Single Ticket Ingestion", "📦 Batch Ingestion & Benchmarking"])

# ==========================================
# TAB 1: SINGLE COMPLAINT PROCESSING
# ==========================================
with tab_single:
    st.subheader("Ingest Single Grievance")
    
    col_inputs, col_btn = st.columns([4, 1])
    
    with st.form("single_complaint_form"):
        col_form_left, col_form_right = st.columns(2)
        
        with col_form_left:
            citizen_name = st.text_input(
                "Citizen Name", 
                value=st.session_state.citizen_name_input,
                placeholder="Ramesh Kumar",
                key="name_val"
            )
        with col_form_right:
            complaint_id = st.text_input(
                "Complaint ID / Ref ID (Optional)", 
                value=st.session_state.complaint_id_input,
                placeholder="Auto-generated if empty",
                key="id_val"
            )
            
        complaint_text = st.text_area(
            "Complaint Text", 
            value=st.session_state.complaint_text_input,
            placeholder="Describe the issue in detail here (e.g. power outages, municipal garbage issues, sanitation problems, PWD road hazards)...",
            height=150,
            key="text_val"
        )
        
        submit_btn = st.form_submit_button("Submit & Analyze Complaint", type="primary")

    if submit_btn:
        if not active_api_key:
            st.error("Missing Groq API Key! Please enter it in the sidebar or configure `.env`.")
        elif not complaint_text.strip():
            st.warning("Please enter some complaint text to analyze.")
        else:
            with st.spinner("Analyzing complaint and generating response using Groq..."):
                try:
                    # Execute Single Prompt Pipeline: Classification + Sentiment
                    analysis = analyze_complaint(
                        complaint_text=complaint_text,
                        citizen_name=citizen_name or "Citizen",
                        complaint_id=complaint_id or None,
                        api_key=active_api_key,
                        model=llm_model
                    )
                    st.session_state.single_analysis = analysis
                    
                    # Generate Letter Response based on context
                    response_letter = generate_auto_response(
                        complaint_text=complaint_text,
                        citizen_name=citizen_name or "Citizen",
                        analysis=analysis,
                        complaint_id=complaint_id or None,
                        api_key=active_api_key,
                        model=llm_model
                    )
                    st.session_state.single_response = response_letter
                    
                except Exception as e:
                    st.error(f"An error occurred during API processing: {str(e)}")
                    st.exception(e)

    # Render results if they exist in Session State
    if st.session_state.single_analysis:
        analysis = st.session_state.single_analysis
        
        st.markdown("---")
        st.markdown("### 📊 Grievance Analysis Dashboard")
        
        col_dashboard_left, col_dashboard_right = st.columns(2)
        
        # 1. Classification and NLP Metrics
        with col_dashboard_left:
            st.markdown(f"""
            <div class="dashboard-card" style="border-left-color: #3b82f6;">
                <div class="dashboard-card-title">🔍 Classification & NLP Metrics</div>
            </div>
            """, unsafe_allow_html=True)
            
            # Sub-columns for neat metrics layout
            sub_col1, sub_col2 = st.columns(2)
            with sub_col1:
                st.metric("Priority Score", f"{analysis.priority_score}/10")
                st.write(f"**Department:** {analysis.department}")
                st.write(f"**Sub-Category:** {analysis.sub_category}")
            with sub_col2:
                st.metric("SLA Resolution", f"{analysis.sla_days} Days")
                
                # Dynamic severity color badge
                sev_html = render_badge(analysis.severity_level, analysis.severity_level)
                esc_html = render_badge(
                    "Requires Escalation" if analysis.needs_escalation else "SLA Standard",
                    "critical" if analysis.needs_escalation else "low"
                )
                st.write(f"**Severity Level:** {sev_html}", unsafe_allow_html=True)
                st.write(f"**SLA Routing:** {esc_html}", unsafe_allow_html=True)
            
            # Keywords
            st.write("---")
            st.write("**Extracted Keywords:**")
            kw_badges = " ".join([render_badge(kw, "keyword") for kw in analysis.keywords])
            st.markdown(kw_badges, unsafe_allow_html=True)
            
            # Summary
            st.write("---")
            st.info(f"**Summary Statement:** {analysis.summary}")

        # 2. Sentiment Metrics
        with col_dashboard_right:
            st.markdown(f"""
            <div class="dashboard-card" style="border-left-color: #ec4899;">
                <div class="dashboard-card-title">🧠 Citizen Sentiment & Emotional Analytics</div>
            </div>
            """, unsafe_allow_html=True)
            
            sub_col3, sub_col4 = st.columns(2)
            with sub_col3:
                st.metric("Frustration Score", f"{analysis.frustration_level}/10")
                st.write(f"**Overall Sentiment:** {render_badge(analysis.overall_sentiment, analysis.overall_sentiment)}", unsafe_allow_html=True)
                st.write(f"**Citizen Tone:** {analysis.citizen_tone}")
            with sub_col4:
                # Escalation risk mapping
                esc_risk_level = "critical" if analysis.escalation_risk == "HIGH" else ("high" if analysis.escalation_risk == "MEDIUM" else "low")
                st.write(f"**Legal/Media Risk:** {render_badge(analysis.escalation_risk, esc_risk_level)}", unsafe_allow_html=True)
            
            # Emotional & Urgency Signals
            st.write("---")
            st.write("**Emotional Indicators:**")
            emo_bullets = "".join([f"<li><i>'{ind}'</i></li>" for ind in analysis.emotional_indicators])
            st.markdown(f"<ul>{emo_bullets}</ul>" if emo_bullets else "None identified", unsafe_allow_html=True)
            
            st.write("**Urgency Signals:**")
            urg_bullets = "".join([f"<li><i>'{sig}'</i></li>" for sig in analysis.urgency_signals])
            st.markdown(f"<ul>{urg_bullets}</ul>" if urg_bullets else "None identified", unsafe_allow_html=True)

            # Empathy guidelines
            st.write("---")
            st.markdown(f"🤖 **Response Empathy Note:** *{analysis.empathy_note}*")

        # 3. Response Letter Text Area & Copy/Export
        st.markdown("---")
        st.subheader("✉️ Generated Response Acknowledgment Letter")
        
        response_letter = st.session_state.single_response
        
        st.text_area(
            label="Press Ctrl+A and Ctrl+C to copy this text directly.",
            value=response_letter,
            height=350,
            key="response_letter_box"
        )
        
        # Download Letter file trigger
        st.download_button(
            label="💾 Download Response Letter (.txt)",
            data=response_letter,
            file_name=f"acknowledgement_{complaint_id or 'ticket'}.txt",
            mime="text/plain"
        )

# ==========================================
# TAB 2: BATCH PROCESSING & PERFORMANCE BENCHMARKS
# ==========================================
with tab_batch:
    st.subheader("Batch Complaint Processing Dashboard")
    
    st.markdown("""
    Process multiple complaints concurrently using Python `asyncio` and `AsyncGroq` client runner. 
    Ideal for testing large backlogs while monitoring system throughput.
    """)
    
    # Template instruction
    col_desc, col_tmpl = st.columns([3, 1])
    with col_desc:
        st.info("""
        **CSV/JSON Structure requirements:**
        - Must contain `complaint_text` column/key.
        - Optionally include `citizen_name` and `complaint_id`.
        """)
    with col_tmpl:
        # Create CSV template download
        csv_template = "citizen_name,complaint_id,complaint_text\n" \
                       "Mohammed Iqbal,EGP-2024-101,Garbage has not been collected from our street for 10 days. The area is full of waste and there is a strong foul smell. Mosquitoes are breeding in the accumulated garbage.\n" \
                       "Kavita Singh,EGP-2024-102,My ration card application has been pending for 7 months. I am a widow with 3 children and urgently need the subsidized ration. The office keeps asking for documents that I have already submitted.\n" \
                       "Ravi Shankar,EGP-2024-103,An illegal construction is happening right next to my house without any municipal approval. The vibrations from the construction have caused cracks in my walls. Police are not responding to my complaints."
        st.download_button(
            label="⬇️ Download CSV Template",
            data=csv_template,
            file_name="egov_batch_template.csv",
            mime="text/csv"
        )
        
    uploaded_file = st.file_uploader(
        "Upload Batch File", 
        type=["csv", "json"],
        help="Upload a CSV or JSON file structured like the template above."
    )
    
    if uploaded_file is not None:
        try:
            # Read file based on type
            if uploaded_file.name.endswith(".csv"):
                df_batch = pd.read_csv(uploaded_file)
            else:
                df_batch = pd.read_json(uploaded_file)
                
            st.success(f"Successfully loaded batch file containing {len(df_batch)} records.")
            st.dataframe(df_batch.head(5), use_container_width=True)
            
            # Validate required column
            if "complaint_text" not in df_batch.columns:
                st.error("Uploaded file is missing the required column: `complaint_text`.")
            else:
                # API check
                if not active_api_key:
                    st.error("Missing Groq API Key! Please enter it in the sidebar to run batch processing.")
                else:
                    if st.button("🚀 Process Batch Asynchronously", type="primary"):
                        # Format complaints list
                        complaints_list = []
                        for idx, row in df_batch.iterrows():
                            complaints_list.append({
                                "complaint_text": str(row["complaint_text"]),
                                "citizen_name": str(row.get("citizen_name", f"Citizen {idx+1}")),
                                "complaint_id": str(row.get("complaint_id", f"EGP-BATCH-{idx+1}"))
                            })
                            
                        # Concurrently execute requests and track latency
                        with st.spinner("Processing batch concurrently via AsyncGroq runner..."):
                            start_time = time.perf_counter()
                            
                            # Run async batch analyze
                            batch_results = run_async_loop(
                                batch_analyze_async(
                                    complaints=complaints_list,
                                    api_key=active_api_key,
                                    model=llm_model
                                )
                            )
                            
                            end_time = time.perf_counter()
                            
                        # Calculate Metrics
                        total_time = end_time - start_time
                        total_count = len(batch_results)
                        successful_count = sum(1 for r in batch_results if r["success"])
                        avg_latency = total_time / total_count if total_count > 0 else 0
                        throughput = total_count / total_time if total_time > 0 else 0
                        
                        # System Latency Benchmark Cards
                        st.markdown("---")
                        st.subheader("⚡ Performance Benchmark Summary")
                        
                        m_col1, m_col2, m_col3, m_col4 = st.columns(4)
                        with m_col1:
                            st.metric("Total Processing Time", f"{total_time:.2f} s")
                        with m_col2:
                            st.metric("Avg Latency / Ticket", f"{avg_latency:.2f} s")
                        with m_col3:
                            st.metric("System Throughput", f"{throughput:.2f} req/s")
                        with m_col4:
                            st.metric("Processing Accuracy", f"{successful_count}/{total_count} OK")
                            
                        # Format parsed results into DataFrame
                        processed_rows = []
                        for idx, res in enumerate(batch_results):
                            row_data = {
                                "Complaint ID": res["complaint_id"],
                                "Citizen Name": res["citizen_name"],
                                "Complaint Text": res["complaint_text"][:100] + "..." if len(res["complaint_text"]) > 100 else res["complaint_text"]
                            }
                            
                            if res["success"]:
                                analysis: ComplaintAnalysis = res["analysis"]
                                row_data.update({
                                    "Department": analysis.department,
                                    "Sub-Category": analysis.sub_category,
                                    "Severity Level": analysis.severity_level,
                                    "Priority Score": analysis.priority_score,
                                    "Needs Escalation": "Yes" if analysis.needs_escalation else "No",
                                    "SLA (Days)": analysis.sla_days,
                                    "Overall Sentiment": analysis.overall_sentiment,
                                    "Frustration Level": analysis.frustration_level,
                                    "Tone": analysis.citizen_tone,
                                    "Escalation Risk": analysis.escalation_risk,
                                    "Summary": analysis.summary,
                                    "Status": "Success"
                                })
                            else:
                                row_data.update({
                                    "Department": "Failed",
                                    "Sub-Category": "Failed",
                                    "Severity Level": "Failed",
                                    "Priority Score": 0,
                                    "Needs Escalation": "Failed",
                                    "SLA (Days)": 0,
                                    "Overall Sentiment": "Failed",
                                    "Frustration Level": 0,
                                    "Tone": "Failed",
                                    "Escalation Risk": "Failed",
                                    "Summary": f"API Error: {res['error']}",
                                    "Status": "Failed"
                                })
                            processed_rows.append(row_data)
                            
                        df_processed = pd.DataFrame(processed_rows)
                        
                        # Display Analytics Charts (Exclude failures if any)
                        df_success = df_processed[df_processed["Status"] == "Success"]
                        
                        if not df_success.empty:
                            st.markdown("---")
                            st.subheader("📊 Analytics Visualizations")
                            
                            c1, c2 = st.columns(2)
                            
                            with c1:
                                st.write("**Complaints routed per Department**")
                                dept_counts = df_success["Department"].value_counts()
                                st.bar_chart(dept_counts)
                                
                            with c2:
                                st.write("**Severity Levels Distribution**")
                                sev_counts = df_success["Severity Level"].value_counts()
                                st.bar_chart(sev_counts)
                                
                        # Display Data Table
                        st.markdown("---")
                        st.subheader("📋 Aggregated Report Table")
                        st.dataframe(df_processed, use_container_width=True)
                        
                        # Processed CSV download button
                        csv_processed = df_processed.to_csv(index=False)
                        st.download_button(
                            label="📥 Download Complete CSV Report",
                            data=csv_processed,
                            file_name="egov_processed_report.csv",
                            mime="text/csv"
                        )
        except Exception as e:
            st.error(f"Could not load or parse the uploaded file: {str(e)}")
