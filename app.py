import streamlit as st
import boto3
import json
import os
import io
import re
import zipfile
import pandas as pd

# --- IMPORT EXTERNAL AGENTS ---
from locators_agent import get_dom_and_generate_locators 
from transformer_agent import transform_selenium_to_playwright, generate_framework_config
from healer_agent import run_healing_agent, apply_fix_to_file
from testplanner_agent import call_bedrock_model, create_word_doc
from functional_agent import generate_functional_cases, convert_to_excel

# --- UI CONFIG & SETTINGS ---
st.set_page_config(page_title="AAQUA | Command Center", layout="wide", page_icon="🛡️")

# --- CUSTOM CSS (The "Previous UI" Look) ---
st.markdown("""
    <style>
    [data-testid="stSidebar"] { background-color: #1E3A8A !important; }
    [data-testid="stSidebar"] .stText, [data-testid="stSidebar"] .stMarkdown, 
    [data-testid="stSidebar"] p, [data-testid="stSidebar"] span, 
    [data-testid="stSidebar"] label, [data-testid="stSidebar"] .stCaption {
        color: white !important;
    }
    .stApp { background-color: #F8FAFC; }
    .main-header {
        background: white; padding: 1.2rem; border-radius: 12px;
        box-shadow: 0 2px 10px rgba(0,0,0,0.05); margin-bottom: 1.5rem;
        border-left: 6px solid #1E3A8A;
    }
    .stat-card {
        background: white; padding: 1.2rem; border-radius: 10px;
        box-shadow: 0 2px 8px rgba(0,0,0,0.05); border: 1px solid #E2E8F0;
        height: 180px; display: flex; flex-direction: column; justify-content: space-between;
    }
    .stat-card h3 { font-size: 1.1rem; color: #1E3A8A; margin-bottom: 5px; }
    .badge { padding: 2px 10px; border-radius: 15px; font-size: 0.75rem; font-weight: 600; display: inline-block; margin-bottom: 8px; }
    .badge-ready { background: #DCFCE7; color: #166534; }
    </style>
    """, unsafe_allow_html=True)

# ==========================================
# 1. AGENT UI FUNCTIONS (Logical Sections)
# ==========================================

st.set_page_config(page_title="AAQUA", layout="wide")

def render_home_dashboard():
    # 1. Enhanced CSS for uniform layout
    st.markdown("""
        <style>
        /* Reclaims top space */
        .block-container {
            padding-top: 1rem;
            margin-top: -60px;
        }
        
        /* Sidebar/Header Styling */
        .main-header {
            background-color: #ffffff;
            padding: 20px;
            color: #1f4287;
            text-align: left;
            border-left: 5px solid #1f4287;
            border-bottom: 1px solid #e0e0e0;
            margin-bottom: 30px;
        }

        /* Card Container - Consistent sizing */
        .stat-card {
            background-color: #ffffff;
            border: 1px solid #e0e0e0;
            padding: 24px;
            border-radius: 12px;
            box-shadow: 0 4px 10px rgba(0,0,0,0.03);
            height: 260px; /* Adjusted to fit 3-sentence descriptions */
            display: flex;
            flex-direction: column;
            transition: all 0.3s ease;
        }
        
        .stat-card:hover {
            transform: translateY(-5px);
            box-shadow: 0 8px 15px rgba(0,0,0,0.1);
            border-color: #1f4287;
        }

        /* Text Styling inside cards */
        .stat-card h3 { color: #1f4287; margin: 15px 0 10px 0; font-size: 1.25rem; }
        .stat-card p { color: #555; font-size: 0.95rem; line-height: 1.6; }
        
        /* Badges */
        .badge {
            padding: 4px 12px;
            border-radius: 20px;
            font-size: 0.7rem;
            font-weight: bold;
            text-transform: uppercase;
            width: fit-content;
        }
        .badge-ready { background-color: #dcfce7; color: #166534; }
        .badge-progress { background-color: #fef9c3; color: #854d0e; }
        </style>
    """, unsafe_allow_html=True)

    # 2. Header
    st.markdown('<div class="main-header"><h1>AAQUA (Aaseya AI Quality Assurance)</h1><p>Intelligent Quality Engineering Suite</p></div>', unsafe_allow_html=True)

    # 3. Grid Logic
    # Row 1
    c1, c2, c3 = st.columns(3)
    with c1:
        st.markdown('<div class="stat-card"><span class="badge badge-ready">Completed</span><h3>Smart Healer</h3><p>AI-driven engine that automatically detects and repairs broken test scripts caused by UI changes.</p></div>', unsafe_allow_html=True)
    with c2:
        st.markdown('<div class="stat-card"><span class="badge badge-ready">Completed</span><h3>Auto TestPlan</h3><p>Converts high-level project requirements into structured, industry-standard test plan documents.</p></div>', unsafe_allow_html=True)
    with c3:
        st.markdown('<div class="stat-card"><span class="badge badge-progress">In-Progress</span><h3>Framework Transformer</h3><p>AI utility that automatically converts legacy Selenium test scripts into modern Playwright code.</p></div>', unsafe_allow_html=True)

    # Row 2
    c4, c5, c6 = st.columns(3)
    with c4:
        st.markdown('<div class="stat-card"><span class="badge badge-ready">Completed</span><h3>Smart Locator Loader</h3><p>Automated tool that extracts UI element properties (IDs, XPaths, CSS) directly from application code.</p></div>', unsafe_allow_html=True)
    with c5:
        st.markdown('<div class="stat-card"><span class="badge badge-ready">Completed</span><h3>Functional Test Agent</h3><p>AI-powered system that transforms business requirements into detailed, actionable test suites.</p></div>', unsafe_allow_html=True)
    with c6:
        st.markdown('<div class="stat-card" style="border: 1px dashed #ccc; background: transparent; justify-content: center; align-items: center;"><h3 style="color: #999;">More Agents Coming Soon...</h3></div>', unsafe_allow_html=True)

def render_transformer_agent():
    st.markdown('<div class="main-header"><h1>🤖 Project Transformer</h1><p>Bulk Migration: Selenium Folder → Playwright Project</p></div>', unsafe_allow_html=True)
    
    col_lang, col_upload = st.columns([1, 2])
    with col_lang:
        target_lang = st.selectbox("Target Language", ["TypeScript", "JavaScript", "Python", "Java", "C#"])
        st.info(f"Converting to {target_lang}...")

    with col_upload:
        uploaded_zip = st.file_uploader("Upload Selenium Project (ZIP)", type="zip")

    if st.button("🚀 Transform Entire Project", type="primary", use_container_width=True):
        if uploaded_zip:
            transformed_zip_buffer = io.BytesIO()
            with zipfile.ZipFile(uploaded_zip, 'r') as z_in:
                with zipfile.ZipFile(transformed_zip_buffer, 'w') as z_out:
                    exclude_dirs = ('target/', '.git/', '.idea/', 'bin/', 'node_modules/')
                    file_list = [f for f in z_in.namelist() if not f.endswith('/') and not f.startswith(exclude_dirs)]
                    
                    progress_bar = st.progress(0)
                    for i, file_path in enumerate(file_list):
                        is_code = any(file_path.endswith(ext) for ext in ['.java', '.py', '.js', '.ts', '.cs'])
                        with z_in.open(file_path) as f:
                            content = f.read()
                            if is_code:
                                try:
                                    text = content.decode("utf-8")
                                    new_code = transform_selenium_to_playwright(text, target_lang)
                                    ext_map = {"TypeScript": ".ts", "Python": ".py", "JavaScript": ".js", "Java": ".java", "C#": ".cs"}
                                    new_path = os.path.splitext(file_path)[0] + ext_map.get(target_lang, ".ts")
                                    z_out.writestr(new_path, new_code)
                                except: z_out.writestr(file_path, content)
                            else:
                                z_out.writestr(file_path, content)
                        progress_bar.progress((i + 1) / len(file_list))
                    
                    # Add Config
                    conf_name, conf_content = generate_framework_config(target_lang)
                    z_out.writestr(conf_name, conf_content)
            
            transformed_zip_buffer.seek(0)
            st.session_state['project_zip'] = transformed_zip_buffer
            st.success("✅ Transformation Complete!")

    if 'project_zip' in st.session_state:
        st.download_button("📥 Download Project (.zip)", data=st.session_state['project_zip'], file_name="AAQUA_Playwright_Project.zip", use_container_width=True)

def render_locator_agent():
    st.markdown('<div class="main-header"><h1>🔍 Smart Locator Loader</h1><p>Generate Locators from a Live Website</p></div>', unsafe_allow_html=True)
    
    # TWEAK 1: Layout for URL and Tool selection
    col1, col2 = st.columns([3, 1])
    with col1:
        url_input = st.text_input("Enter Website URL:", placeholder="https://example.com")
    with col2:
        # User can choose any tool now
        selected_tool = st.selectbox("Target Tool", ["Playwright", "Selenium", "Cypress", "Appium"])
    
    if st.button("🚀 Load & Generate Locators", type="primary", use_container_width=True):
        if url_input:
            if not url_input.startswith("http"):
                st.error("Please enter a valid URL starting with http:// or https://")
            else:
                with st.spinner(f"Scraping {url_input} for {selected_tool}..."):
                    try:
                        # TWEAK 2 & 3: Unpack the tuple and pass the selected_tool
                        # Matches: get_dom_and_generate_locators(input_data, tool, is_url=False)
                        ai_table, raw_debug = get_dom_and_generate_locators(
                            url_input, 
                            selected_tool, 
                            is_url=True
                        )
                        
                        if ai_table:
                            st.subheader(f"Generated {selected_tool} Locator Repository")
                            st.markdown(ai_table) # Display as a Markdown table
                            
                            # Optional: Show the raw context if user wants to debug
                            with st.expander("View Raw Scraped Data"):
                                st.text(raw_debug)
                        else:
                            st.error("AI returned empty results.")
                    except Exception as e:
                        st.error(f"Interaction Error: {str(e)}")
        else:
            st.warning("Please enter a website link first.")

def render_healer_agent():
    st.markdown('<div class="main-header"><h1>🩹 Smart Healer Agent</h1><p>Autonomous Repair Hub</p></div>', unsafe_allow_html=True)
    
    # --- STEP 1: SYNC FAILURE ---
    if st.button("🔄 Sync Latest Failure Data", type="primary", use_container_width=True):
        path_json = './test-results/last_failure.json'
        if os.path.exists(path_json):
            with open(path_json, 'r') as f:
                data = json.load(f)
                st.session_state['error_log'] = data.get('error')
                st.session_state['target_file_path'] = data.get('file')
                
                # Format DOM snapshot into a table
                snap = data.get('snapshot', [])
                table = "| Tag | Text/Label | Attributes |\n|---|---|---|\n"
                for el in snap[:40]:
                    label = (el.get('text') or el.get('placeholder') or "N/A").strip()
                    table += f"| {el.get('tag')} | {label} | ID:{el.get('id')} |\n"
                st.session_state['context_table'] = table
            st.toast("Failure Context Loaded!", icon="✅")
        else:
            st.error("No failure JSON found.")

    st.divider()

    # --- STEP 2: ANALYZE AND FIX ---
    col1, col2 = st.columns([1, 1], gap="large")

    with col1:
        st.subheader("📋 Failure Context")
        err_in = st.text_area("Error Log", value=st.session_state.get('error_log', ""), height=200)
        ctx_in = st.text_area("Snapshot Table", value=st.session_state.get('context_table', ""), height=300)

    with col2:
        st.subheader("🤖 AAQUA Fix Proposal")
        if st.button("🚀 Analyze & Generate Fix", type="secondary", use_container_width=True):
            target_path = st.session_state.get('target_file_path')
            if target_path:
                with st.spinner("Claude-3 analyzing..."):
                    # Now this call works because of the import!
                    res_raw = run_healing_agent(err_in, ctx_in, target_path)
                    
                    json_match = re.search(r'\{.*\}', res_raw, re.DOTALL)
                    if json_match:
                        st.session_state['last_fix_json'] = json.loads(json_match.group())
                    else:
                        st.error("AI returned invalid data format.")
            else:
                st.warning("Please Sync Failure Data first.")

        # --- DYNAMIC FIX BUTTONS ---
        if 'last_fix_json' in st.session_state:
            fixes = st.session_state['last_fix_json'].get('fixes', [])
            for i, fix in enumerate(fixes):
                with st.expander(f"Proposed Fix #{i+1}", expanded=True):
                    st.code(f"- {fix['old_line']}\n+ {fix['new_line']}", language="diff")
                    if st.button(f"Apply Fix #{i+1}", key=f"fix_btn_{i}"):
                        res = apply_fix_to_file(st.session_state['target_file_path'], fix['old_line'], fix['new_line'])
                        st.success(res)

def render_testplan_agent():
    st.markdown('<div class="main-header"><h1>📝 AutoTestPlan Agent</h1><p>Generate Professional Test Documentation</p></div>', unsafe_allow_html=True)
    
    # Input field
    req_input = st.text_area("Paste Requirements or User Stories:", height=200)
    
    if st.button("🚀 Generate Test Plan", type="primary", use_container_width=True):
        if req_input:
            with st.spinner("Writing Test Plan..."):
                # EXECUTION: Call logic from the OTHER file
                test_plan = call_bedrock_model(req_input)
                st.session_state['generated_test_plan'] = test_plan
        else:
            st.warning("Please enter requirements first.")

    # DISPLAY & DOWNLOAD
    if 'generated_test_plan' in st.session_state:
        st.divider()
        st.markdown(st.session_state['generated_test_plan'])
        
        col1, col2 = st.columns(2)
        with col1:
            st.download_button(
                label="📥 Download Markdown",
                data=st.session_state['generated_test_plan'],
                file_name="TestPlan.md",
                use_container_width=True
            )
        with col2:
            # EXECUTION: Convert to Word using logic from the OTHER file
            word_file = create_word_doc(st.session_state['generated_test_plan'])
            st.download_button(
                label="📄 Download Word (.docx)",
                data=word_file,
                file_name="TestPlan.docx",
                mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                use_container_width=True
            )

import streamlit as st
import pandas as pd
from functional_agent import generate_functional_cases, convert_to_excel

def render_functional_agent():
    st.markdown('<div class="main-header"><h1>🧪 Strategic Case Creator</h1><p>Exhaustive Coverage Engine</p></div>', unsafe_allow_html=True)
    
    # 1. Unique key added to fix DuplicateElementId
    user_input = st.text_area(
        "Paste Requirements:", 
        height=150, 
        placeholder="Paste your requirement...",
        key="functional_input_unique"
    )
    
    # 2026 Syntax: width='stretch'
    if st.button("🚀 Generate Full Coverage Suite", type="primary", width='stretch', key="run_btn_unique"):
        if user_input:
            with st.spinner("Analyzing all business branches for full coverage..."):
                data = generate_functional_cases(user_input)
                st.session_state['functional_cases_data'] = data
        else:
            st.warning("Please provide requirements first.")

    # Indentation Fixed: All code below is inside the function
    if 'functional_cases_data' in st.session_state:
        st.divider()
    
        # 1. Load data and enforce Schema to prevent FutureWarning
        raw_data = st.session_state['functional_cases_data']
        df = pd.DataFrame(raw_data).astype({
            "ID": str, "Type": str, "Scenario": str, 
            "Steps": str, "Expected Result": str, 
            "Test Data": str, "Priority": str
        })
        
        # 2. Normalize 'Type' for Metrics
        if 'Type' in df.columns:
            df['Type'] = df['Type'].str.strip().str.title()
            df['Type'] = df['Type'].replace({'Bva': 'BVA', 'Ep': 'EP', 'Edgecase': 'Edge Case'})

        # 3. Metrics Dashboard
        counts = df['Type'].value_counts()
        m_col1, m_col2, m_col3, m_col4 = st.columns(4)
        m_col1.metric("Total Cases", len(df))
        m_col2.metric("Positive Paths", counts.get("Positive", 0) + counts.get("EP", 0))
        m_col3.metric("BVA/Negative", counts.get("BVA", 0) + counts.get("Negative", 0))
        m_col4.metric("Edge Cases", counts.get("Edge Case", 0))

        # 4. Data Editor with unique key
        edited_df = st.data_editor(
            df, 
            num_rows="dynamic", 
            width='stretch',
            key="editor_unique_key",
            column_config={
                "Type": st.column_config.SelectboxColumn(
                    "Test Category",
                    options=["Positive", "Negative", "BVA", "EP", "Edge Case"],
                    width="medium"
                )
            }
        )
        
        # 5. Export Buttons
        col1, col2 = st.columns(2)
        with col1:
            excel_binary = convert_to_excel(edited_df)
            st.download_button(
                "📥 Download Excel", 
                data=excel_binary, 
                file_name="Full_Coverage_Suite.xlsx", 
                width='stretch',
                key="dl_excel_unique"
            )
        with col2:
            json_data = edited_df.to_json(orient='records', indent=4)
            st.download_button(
                "📦 Download JSON", 
                data=json_data, 
                file_name="Full_Coverage_Suite.json", 
                width='stretch',
                key="dl_json_unique"
            )
# ==========================================
# 2. MAIN APP FLOW (Sidebar & Routing)
# ==========================================

with st.sidebar:
    try:
        st.image(r'C:\Users\kavita.chonkar\.config\claude\image.png', width=200)
    except:
        st.markdown("<h1 style='color: white;'>🛡️ AAQUA</h1>", unsafe_allow_html=True)
    st.caption("Aaseya AI Quality Assurance")
    st.divider()
    nav_choice = st.radio("NAVIGATION", [
        "🏠 Home Dashboard", 
        "🤖 Framework Transformer",
        "🔍 Smart Locator Loader",
        "🩹 Smart Healer Agent", 
        "📝 AutoTestPlan Agent",
        "🧪 Functional Test Agent"
    ])

# Call the correct function based on choice
if nav_choice == "🏠 Home Dashboard":
    render_home_dashboard()
elif nav_choice == "🤖 Framework Transformer":
    render_transformer_agent()
elif nav_choice == "🔍 Smart Locator Loader":
    render_locator_agent()
elif nav_choice == "🩹 Smart Healer Agent":
    render_healer_agent()
elif nav_choice == "📝 AutoTestPlan Agent":
    render_testplan_agent()
elif nav_choice == "🧪 Functional Test Agent":
    render_functional_agent()