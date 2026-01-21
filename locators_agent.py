import boto3
import json
import requests
from bs4 import BeautifulSoup

def get_dom_and_generate_locators(input_data, tool, is_url=False):
    dom_context = ""
    try:
        if is_url:
            headers = {'User-Agent': 'Mozilla/5.0'}
            response = requests.get(input_data, headers=headers, timeout=10)
            html_content = response.text
        else:
            html_content = input_data

        soup = BeautifulSoup(html_content, 'html.parser')
        elements = soup.find_all(['input', 'button', 'textarea', 'select', 'a'])
        
        for el in elements[:60]:
            tag_name = el.name
            attrs = {k: v for k, v in el.attrs.items() if k in ['id', 'name', 'placeholder']}
            dom_context += f"Tag: <{tag_name}> | Attributes: {attrs}\n"

    except Exception as e:
        dom_context = f"Scraper Error: {str(e)}"

       

    # 2. AI LOGIC WITH MANDATORY TABLE STRUCTURE
    bedrock = boto3.client(service_name='bedrock-runtime', region_name='us-east-1')
    
    # Incorporating your specific Table Structure and Strict Rules
    system_prompt = f"""
    You are a Senior QA Automation Engineer. Generate a {tool} locator repository.
    
    TABLE STRUCTURE:
    1. Field Name | 2. Element ID/Name | 3. CSS Selector | 4. Relative XPath

    STRICT RULES FOR XPATH GENERATION:
    - You MUST look at the 'Tag' provided in the context.
    - If the Tag is <textarea>, the Relative XPath MUST start with //textarea (e.g., //textarea[@name='q']).
    - NEVER use //input if the tag provided is <textarea>.
    - Provide logical names (e.g., 'Comments Area' for a textarea).
    - Output ONLY the Markdown table.
    """

    payload = {
        "anthropic_version": "bedrock-2023-05-31",
        "system": system_prompt,
        "messages": [{"role": "user", "content": f"Source: {input_data}\n\nContext found:\n{dom_context}"}],
        "max_tokens": 2500,
        "temperature": 0
    }
    
    try:
        response = bedrock.invoke_model(
            modelId="anthropic.claude-3-sonnet-20240229-v1:0", 
            body=json.dumps(payload)
        )
        result = json.loads(response.get("body").read())
        ai_table = result['content'][0]['text']
        
        return ai_table, dom_context
        
    except Exception as e:
        return f"❌ AI Error: {str(e)}", dom_context