import { test as base } from '@playwright/test';
import * as fs from 'fs';
import * as path from 'path';

// 1. Updated structure to include name and placeholder for better AI recognition
interface ElementSnapshot {
  tag: string;
  id: string;
  class: string;
  text: string;
  visible: boolean;
  testid: string;
  name?: string;
  placeholder?: string;
}

export const test = base.extend({});

test.afterEach(async ({ page }, testInfo) => {
  if (testInfo.status !== testInfo.expectedStatus) {
    
    testInfo.setTimeout(15000); // Increased slightly to allow for the 500ms wait

    let elements: ElementSnapshot[] = []; 

    try {
      // Use an async evaluate to allow for the 'settle' timeout
      elements = await page.evaluate(async () => {
        // 1. Wait a tiny bit for the DOM/Redirects to settle
        await new Promise(resolve => setTimeout(resolve, 500)); 

        // 2. Expand the query to include select and textarea
        const nodes = document.querySelectorAll('button, input, a, select, textarea, [data-testid]');
        
        return Array.from(nodes).map(el => {
          const htmlEl = el as HTMLElement;
          const inputEl = el as HTMLInputElement; // Casting for input-specific properties
          
          return {
            tag: htmlEl.tagName,
            id: htmlEl.id || "",
            class: htmlEl.className || "",
            // Enhanced text logic: priority to meaningful labels
            text: (
              htmlEl.innerText || 
              inputEl.placeholder || 
              inputEl.name || 
              inputEl.value || 
              ""
            ).slice(0, 50).trim(), 
            visible: htmlEl.getBoundingClientRect().width > 0,
            testid: htmlEl.getAttribute('data-testid') || ""
          };
        });
      });
    } catch (e) {
      console.error("❌ Failed to capture DOM snapshot:", e);
    }

    const resultsDir = path.join(process.cwd(), 'test-results');
    if (!fs.existsSync(resultsDir)) {
      fs.mkdirSync(resultsDir, { recursive: true });
    }

    const contextData = {
        error: testInfo.error?.message || "Timeout/Unknown Error",
        file: testInfo.file, 
        line: testInfo.line,
        testTitle: testInfo.title,
        url: page.url(), // Added URL to help AI understand which page it is on
        snapshot: elements
    };

    const filePath = path.join(resultsDir, 'last_failure.json');
    fs.writeFileSync(filePath, JSON.stringify(contextData, null, 2));
    
    console.log(`\n🚨 AI Context captured (URL: ${contextData.url}) to test-results/last_failure.json`);
  }
});