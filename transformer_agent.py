import boto3
import json

def transform_selenium_to_playwright(source_code, target_lang):
    bedrock = boto3.client(service_name='bedrock-runtime', region_name='us-east-1')
    
    system_prompt = f"""
    You are a Senior Automation Architect. Task: Migrate Selenium to Playwright ({target_lang}).

    FRAMEWORK RULES:
    1. ARTIFACT TYPE: Identify if the code is a Page Object or a Test Script.
    2. FIXTURE PATTERN: In {target_lang}, use the 'page' fixture. Avoid 'static' page variables.
    3. PAGE OBJECTS: 
       - Constructors must accept the 'page' object. 
       - Use 'this.page.locator()' for all elements.
    4. TEST SCRIPTS:
       - Convert Cucumber/JUnit/TestNG annotations into Playwright 'test()' blocks.
       - Example: @Test -> test('test name', async ({{ page }}) => {{ ... }});
    5. LOCATORS: Prefer user-facing locators (getByRole, getByText) over brittle XPaths.
    6. CLEAN CODE: Remove all Selenium-specific imports (org.openqa.selenium) and replace with Playwright equivalents.
    
    STRICT RESTRICTION: Output ONLY valid source code. No explanations or markdown blocks.
    
    CRITICAL REQUIREMENTS:
    1. Use Async/Await patterns for JavaScript/TypeScript/Python.
    2. Convert Selenium 'By' locators to Playwright 'Locators' (e.g., page.locator()).
    3. Replace 'Thread.sleep' with 'page.wait_for_timeout' or auto-waiting assertions.
    4. Maintain original class/method names.
    5. For Java/C#, ensure Playwright-specific imports are used.
    6. Output ONLY the code. No markdown formatting like ```python.
    """

    payload = {
        "anthropic_version": "bedrock-2023-05-31",
        "system": system_prompt,
        "messages": [{"role": "user", "content": f"Source Code:\n{source_code}"}],
        "max_tokens": 4096,
        "temperature": 0
    }
    
    try:
        response = bedrock.invoke_model(
            modelId="anthropic.claude-3-sonnet-20240229-v1:0", 
            body=json.dumps(payload)
        )
        result = json.loads(response.get("body").read())
        return result['content'][0]['text']
    except Exception as e:
        return f"// Error during transformation: {str(e)}"

def generate_framework_config(target_lang):
    """Generates the base configuration file for a new Playwright project."""
    configs = {
        "TypeScript": ("playwright.config.ts", "import { defineConfig } from '@playwright/test';\nexport default defineConfig({ testDir: './tests', use: { headless: true } });"),
        "Python": ("pytest.ini", "[pytest]\naddopts = --headed --browser chromium"),
        "JavaScript": ("playwright.config.js", "const { defineConfig } = require('@playwright/test');\nmodule.exports = defineConfig({ use: { headless: true } });"),
        "Java": ("pom.xml", "\n<dependency>\n<groupId>com.microsoft.playwright</groupId>\n<artifactId>playwright</artifactId>\n<version>1.40.0</version>\n</dependency>"),
        "C#": ("PlaywrightConfig.cs", "// Playwright .NET configuration setup")
    }
    return configs.get(target_lang, ("config.txt", "Config for " + target_lang))