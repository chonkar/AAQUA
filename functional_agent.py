import boto3
import json
import pandas as pd
import io
import re

def generate_functional_cases(requirements):
    """Queries Claude-3 to generate a structured list of test cases."""
    bedrock = boto3.client(service_name='bedrock-runtime', region_name='us-east-1')
    
    system_prompt = system_prompt = system_prompt = """
You are a Senior QA Architect. Your primary goal is **Exhaustive Functional Coverage**.

STRICT COVERAGE REQUIREMENTS:
1. POSITIVE PATHS: You must generate a unique "Positive" test case for EVERY single business rule, input field, and logical branch mentioned. 
2. NO GROUPING: If there are 10 requirements, there must be at least 10 positive cases. Do not combine them.
3. STRATEGIC VARIATION: Use Equivalence Partitioning (EP) to ensure every valid "type" of data is tested (e.g., if a system accepts 'Visa' and 'Mastercard', create a positive case for both).

SUPPLEMENTARY TECHNIQUES:
- BVA: One case for every boundary limit found.
- Negative: One case for every primary error condition.

STRICT FORMAT: Return ONLY a JSON list. 
REQUIRED KEYS: "ID", "Type", "Scenario", "Steps", "Expected Result", "Test Data", "Priority".
"Type" MUST be: ["Positive", "Negative", "BVA", "EP", "Edge Case"].
"""
    
    payload = {
        "anthropic_version": "bedrock-2023-05-31",
        "system": system_prompt, 
        "messages": [{"role": "user", "content": f"Requirements: {requirements}"}],
        "max_tokens": 4096,
        "temperature": 0
    }
    
    try:
        response = bedrock.invoke_model(
            modelId="anthropic.claude-3-sonnet-20240229-v1:0", 
            body=json.dumps(payload)
        )
        response_body = json.loads(response.get("body").read())
        raw_text = response_body['content'][0]['text']
    
        # Robust Regex Extraction to find JSON even if AI adds conversational text
        json_match = re.search(r'\[\s*{.*}\s*\]', raw_text, re.DOTALL)
        if json_match:
            return json.loads(json_match.group(0))
        else:
            return json.loads(raw_text.strip())

    except Exception as e:
        # Fallback row if AI or Parsing fails
        return [{
            "ID": "ERR", "Type": "Negative", 
            "Scenario": f"Error: {str(e)}", 
            "Steps": "Check requirements or API logs", 
            "Expected Result": "Valid JSON output", 
            "Test Data": "N/A", "Priority": "High"
        }]

def convert_to_excel(df):
    """Converts DataFrame to Excel binary for download."""
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine='xlsxwriter') as writer:
        df.to_excel(writer, index=False, sheet_name='Functional_Cases')
    return output.getvalue()