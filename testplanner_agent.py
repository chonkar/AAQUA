import streamlit as st
import boto3
import json
import io
import markdown2
from docx import Document
from bs4 import BeautifulSoup

# --- CORE AI LOGIC ---
def call_bedrock_model(project_input):
    bedrock = boto3.client(service_name='bedrock-runtime', region_name='us-east-1')
    
    system_prompt = """
    You are a Senior QA Architect. Generate an enterprise-grade Test Plan.
    (Your detailed prompt instructions here...)
    Output ONLY Markdown.
    """

    user_msg = f"Generate an Enterprise Test Plan based on this input:\n\n{project_input}"

    payload = {
        "anthropic_version": "bedrock-2023-05-31",
        "system": system_prompt, 
        "messages": [{"role": "user", "content": user_msg}],
        "max_tokens": 4096,
        "temperature": 0.1
    }
    
    try:
        response = bedrock.invoke_model(
            modelId="anthropic.claude-3-sonnet-20240229-v1:0", 
            body=json.dumps(payload)
        )
        result = json.loads(response.get("body").read())
        return result['content'][0]['text']
    except Exception as e:
        return f"❌ AI Error: {str(e)}"

# --- WORD DOC GENERATOR ---
def create_word_doc(markdown_text):
    doc = Document()
    doc.add_heading('AAQUA: Enterprise Test Plan', 0)
    
    html = markdown2.markdown(markdown_text, extras=["tables"])
    soup = BeautifulSoup(html, 'html.parser')

    for element in soup.children:
        if element.name == 'h1': doc.add_heading(element.text, level=1)
        elif element.name == 'h2': doc.add_heading(element.text, level=2)
        elif element.name == 'h3': doc.add_heading(element.text, level=3)
        elif element.name == 'p': doc.add_paragraph(element.text)
        elif element.name in ['ul', 'ol']:
            for li in element.find_all('li'):
                doc.add_paragraph(li.text, style='List Bullet')
        elif element.name == 'table':
            rows = element.find_all('tr')
            if not rows: continue
            table = doc.add_table(rows=len(rows), cols=len(rows[0].find_all(['th', 'td'])))
            table.style = 'Table Grid'
            for i, row in enumerate(rows):
                for j, cell in enumerate(row.find_all(['th', 'td'])):
                    table.cell(i, j).text = cell.get_text(strip=True)

    bio = io.BytesIO()
    doc.save(bio)
    bio.seek(0)
    return bio.getvalue()

# --- RENAMED UI FUNCTION ---
def render_testplan_agent():
    st.markdown('<div class="main-header"><h1>📝 AutoTestPlan Agent</h1><p>Generate Professional Test Documentation</p></div>', unsafe_allow_html=True)
    
    input_placeholder = "Paste Project Details (Name, Domain, Tech Stack, etc.)..."
    req_input = st.text_area("Project Metadata:", height=300, placeholder=input_placeholder)
    
    if st.button("🚀 Generate Strategic Test Plan", type="primary", use_container_width=True):
        if req_input:
            with st.spinner("AAQUA is drafting the High-Level Strategy..."):
                test_plan = call_bedrock_model(req_input)
                st.session_state['generated_test_plan'] = test_plan
        else:
            st.warning("Please enter project details first.")

    # --- DISPLAY & DOWNLOAD SECTION ---
    if 'generated_test_plan' in st.session_state:
        st.divider()
        st.markdown(st.session_state['generated_test_plan'])
        
        col1, col2 = st.columns(2)
        with col1:
            st.download_button(
                label="📥 Download Markdown",
                data=st.session_state['generated_test_plan'],
                file_name="Enterprise_Plan.md",
                use_container_width=True
            )
        with col2:
            word_file = create_word_doc(st.session_state['generated_test_plan'])
            st.download_button(
                label="📄 Download Word Document",
                data=word_file,
                file_name="Test-Plan.docx",
                mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                use_container_width=True
            )