import streamlit as st
import boto3
import json
import os
import re

# --- 1. BACKEND LOGIC: THE "BRAIN" ---
# (Place these at the top so the UI functions can see them)

def apply_fix_to_file(file_path, old_line, new_line):
    """Physically replaces the failing line in your local test file."""
    try:
        if not os.path.exists(file_path):
            return f"❌ Error: File not found at {file_path}"
        
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Match exact or stripped (for indentation)
        if old_line in content:
            new_content = content.replace(old_line, new_line)
        elif old_line.strip() in content:
            new_content = content.replace(old_line.strip(), new_line.strip())
        else:
            return f"❌ Error: Could not find the original line in the file."

        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(new_content)
        return "✅ File Updated Successfully!"
    except Exception as e:
        return f"🚨 System Error: {str(e)}"

def run_healing_agent(error_log, context_data, file_path):
    """Queries Claude-3 to analyze the failure and provide a fix."""
    test_code = ""
    if os.path.exists(file_path):
        with open(file_path, 'r', encoding='utf-8') as f:
            test_code = f.read()

    bedrock = boto3.client(service_name='bedrock-runtime', region_name='us-east-1')
    
    system_prompt = """
    Role: AAQUA Senior SDET. Analyze failing code and DOM snapshot.
    STRICT MODE: Return ONLY a valid JSON object: {"fixes": [{"old_line": "...", "new_line": "..."}], "analysis": "reasoning"}
    Do not include markdown blocks or conversational text.
    """
    user_msg = f"FILE: {file_path}\nERROR:\n{error_log}\n\nSNAPSHOT:\n{context_data}\n\nCODE:\n{test_code}"

    payload = {
        "anthropic_version": "bedrock-2023-05-31",
        "system": system_prompt, 
        "messages": [{"role": "user", "content": user_msg}],
        "max_tokens": 4096,
        "temperature": 0
    }
    
    try:
        response = bedrock.invoke_model(modelId="anthropic.claude-3-sonnet-20240229-v1:0", body=json.dumps(payload))
        result = json.loads(response.get("body").read())
        return result['content'][0]['text']
    except Exception as e:
        return json.dumps({"fixes": [], "analysis": f"API Error: {str(e)}"})

# --- 2. UI LOGIC: THE "FACE" ---

def render_healer_agent():
    st.markdown('<div class="main-header"><h1>🩹 Smart Healer Agent</h1><p>Autonomous Repair Hub for Playwright</p></div>', unsafe_allow_html=True)
    
    # --- 1. CONTEXT LOADER ---
    st.markdown("### 📥 Active Context Loader")
    if st.button("🔄 Sync Latest Failure Data", type="primary", use_container_width=True):
        path_json = './test-results/last_failure.json' 
        
        if os.path.exists(path_json):
            with open(path_json, 'r') as f:
                data = json.load(f)
                st.session_state['error_log'] = data.get('error')
                st.session_state['target_file_path'] = data.get('file')
                
                snap = data.get('snapshot', [])
                table = "| Tag | Text/Label | Attributes |\n|---|---|---|\n"
                for el in snap[:40]:
                    label = (el.get('text') or el.get('placeholder') or "N/A").strip()
                    table += f"| {el.get('tag')} | {label} | ID:{el.get('id')} |\n"
                st.session_state['context_table'] = table
            st.toast("Failure Context Loaded!", icon="✅")
        else:
            st.error(f"No failure JSON found at {path_json}.")

    st.divider()

    # --- 2. TWO-COLUMN INTERFACE ---
    col1, col2 = st.columns([1, 1], gap="large")

    with col1:
        st.subheader("📋 Failure Context")
        err_in = st.text_area("Error Log", value=st.session_state.get('error_log', ""), height=150)
        ctx_in = st.text_area("Snapshot Table", value=st.session_state.get('context_table', ""), height=300)

    with col2:
        st.subheader("🤖 AAQUA Fix Proposal")
        if st.button("🚀 Analyze & Generate Fix", type="secondary", use_container_width=True):
            if st.session_state.get('target_file_path'):
                with st.spinner("Claude-3 is analyzing..."):
                    res_raw = run_healing_agent(err_in, ctx_in, st.session_state['target_file_path'])
                    json_match = re.search(r'\{.*\}', res_raw, re.DOTALL)
                    if json_match:
                        st.session_state['last_fix_json'] = json.loads(json_match.group())
                    else:
                        st.error("AI response format invalid.")
            else:
                st.warning("Please Sync Failure Data first.")

        # --- 3. DYNAMIC FIX BUTTONS ---
        if 'last_fix_json' in st.session_state:
            data = st.session_state['last_fix_json']
            fixes = data.get('fixes', [])
            
            if fixes:
                st.info(f"Analysis for: `{st.session_state.get('target_file_path')}`")
                for i, fix in enumerate(fixes):
                    with st.expander(f"Proposed Fix #{i+1}", expanded=True):
                        st.code(f"- {fix['old_line']}\n+ {fix['new_line']}", language="diff")
                        
                        if st.button(f"Apply Fix #{i+1}", key=f"apply_{i}", use_container_width=True):
                            res = apply_fix_to_file(st.session_state['target_file_path'], fix['old_line'], fix['new_line'])
                            if "✅" in res:
                                st.success(res)
                            else:
                                st.error(res)
            else:
                st.warning("No direct code fixes identified.")