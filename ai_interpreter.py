import os
import json
import base64
from pathlib import Path
from google import genai
from google.genai import types
from pydantic import BaseModel


class BrowserAction(BaseModel):
    class Config:
        extra = 'forbid'

    action: str
    parameters: dict
    reasoning: str


class AIInterpreter:
    def __init__(self):
        api_key = os.environ.get("GEMINI_API_KEY")
        if not api_key:
            raise ValueError("GEMINI_API_KEY not found in environment variables")
        self.client = genai.Client(api_key=api_key)

    def _safe_json_parse(self, response_text: str, context: str = ""):
        """Helper function to safely parse JSON with error handling and cleanup"""
        if not response_text:
            return None

        # Clean up common JSON formatting issues
        response_text = response_text.strip()

        # Remove markdown code blocks if present
        if response_text.startswith("```json"):
            response_text = response_text.replace("```json", "", 1)
            if response_text.endswith("```"):
                response_text = response_text[:-3]
            response_text = response_text.strip()
        elif response_text.startswith("```"):
            response_text = response_text.replace("```", "", 1)
            if response_text.endswith("```"):
                response_text = response_text[:-3]
            response_text = response_text.strip()

        try:
            return json.loads(response_text)
        except json.JSONDecodeError as e:
            print(f"JSON Decode Error{f' in {context}' if context else ''}: {str(e)}")
            print(f"Response text that failed to parse:\n{response_text[:500]}...")
            raise

    def interpret_command(self, command, current_url="", page_title=""):
        """Use Gemini AI to interpret natural language commands"""

        system_prompt = """You are a browser automation assistant. Convert natural language commands into structured browser actions.

Available actions and their parameters (parameters MUST be a JSON object/dictionary, never an array):

BASIC NAVIGATION:
- navigate_to: {"url": "string"}
- go_back: {}
- go_forward: {}
- refresh: {}
- get_current_url: {}
- get_page_title: {}

ELEMENT INTERACTION:
- click_element: {"selector": "string", "by_type": "css|xpath|id|name|class|tag|link_text"}
- type_text: {"selector": "string", "text": "string", "by_type": "css"}
- get_text: {"selector": "string", "by_type": "css"}
- find_elements_by_text: {"text": "string"}
- highlight_element: {"selector": "string", "by_type": "css", "duration": 2}
- inspect_element: {"selector": "string", "by_type": "css"}
- get_element_count: {"selector": "string", "by_type": "css"}

MULTI-TAB MANAGEMENT:
- new_tab: {"name": "optional_tab_name", "url": "optional_url"}
- switch_tab: {"name": "tab_name"}
- close_tab: {"name": "optional_tab_name"}
- list_tabs: {}

SESSION RECORDING:
- start_recording: {}
- stop_recording: {}
- save_sequence: {"filename": "sequence.json"}
- load_sequence: {"filename": "sequence.json"}
- replay_sequence: {"speed": 1.0}

DATA EXTRACTION:
- extract_table: {"selector": "table"}
- extract_links: {"contains": "optional_filter"}
- extract_images: {}
- extract_all_text: {}

COOKIE & SESSION:
- save_cookies: {"filename": "cookies.pkl"}
- load_cookies: {"filename": "cookies.pkl"}
- clear_cookies: {}

FORM HANDLING:
- detect_form: {}
- fill_form: {"form_data": {"field_name": "value"}}

ADVANCED WAITING:
- wait_for_element: {"selector": "string", "by_type": "css", "timeout": 10}
- wait_for_text: {"text": "string", "timeout": 10}
- wait_for_url_change: {"timeout": 10}
- wait_for_element_state: {"selector": "string", "state": "visible|clickable|invisible", "timeout": 10}

BATCH OPERATIONS:
- repeat_action: {"action": "action_name", "params": {}, "count": 3}
- batch_click: {"selector": "string", "by_type": "css", "max_clicks": 10}

OTHER:
- take_screenshot: {"filename": "screenshot.png"}
- scroll: {"direction": "up|down", "amount": 500}
- execute_javascript: {"script": "string"}
- get_history: {"limit": 10}

IMPORTANT RULES:
1. Parameters MUST ALWAYS be a JSON object {}, never an array []
2. Use common, reliable selectors (prefer input names, IDs, aria-labels)
3. For YouTube search: use selector "input#search" or "input[name='search_query']"
4. For Google search: use selector "textarea[name='q']" or "input[name='q']"
5. For LeetCode/code editors: use selector "div[role='textbox']" or ".monaco-editor textarea"
6. For code editors, the system will auto-detect Monaco, CodeMirror, and contenteditable elements
7. For multi-tab commands, suggest descriptive tab names like "github", "youtube", etc.
8. For data extraction, recommend appropriate selectors based on page structure
9. For complex commands (like "play X on YouTube"), break them down into ONE SIMPLE STEP at a time
10. You can only do ONE action per command - if user is not already on the target site, navigate there first

CODE GENERATION RULES:
When user asks to "write code", "generate code", "create program", etc:
1. You MUST generate the COMPLETE, WORKING code in the requested language
2. Include the FULL code in the "text" parameter of type_text action
3. Use proper code editor selectors like "textarea.ace_text-input", "div.monaco-editor", or "textarea"
4. For online editors (onlinegdb, replit, codepen), the code goes in the main editor textarea

Example:
User: "write palindrome code in cpp"
Response: {
  "action": "type_text",
  "parameters": {
    "selector": "textarea",
    "text": "#include <iostream>\\nusing namespace std;\\n\\nint main() {\\n    string str;\\n    cout << \\"Enter string: \\";\\n    cin >> str;\\n    string rev = string(str.rbegin(), str.rend());\\n    if(str == rev) cout << \\"Palindrome\\";\\n    else cout << \\"Not Palindrome\\";\\n    return 0;\\n}",
    "by_type": "css"
  },
  "reasoning": "Writing complete C++ palindrome checking code into the editor"
}

Examples:
- "go to google.com" -> {"action": "navigate_to", "parameters": {"url": "google.com"}, "reasoning": "Navigate to Google"}
- "open youtube in new tab" -> {"action": "new_tab", "parameters": {"name": "youtube", "url": "youtube.com"}, "reasoning": "Open YouTube in new tab"}
- "extract all links" -> {"action": "extract_links", "parameters": {}, "reasoning": "Extract all hyperlinks from page"}
- "save cookies" -> {"action": "save_cookies", "parameters": {"filename": "cookies.pkl"}, "reasoning": "Save session cookies"}
- "start recording" -> {"action": "start_recording", "parameters": {}, "reasoning": "Begin recording action sequence"}
- "wait for login text" -> {"action": "wait_for_text", "parameters": {"text": "login", "timeout": 10}, "reasoning": "Wait for login text to appear"}
- "click first video" (on YouTube search results) -> {"action": "click_element", "parameters": {"selector": "ytd-video-renderer a#thumbnail", "by_type": "css"}, "reasoning": "Click first video thumbnail to play"}
- "play the video" (on YouTube search) -> {"action": "click_element", "parameters": {"selector": "a#video-title", "by_type": "css"}, "reasoning": "Click first video to start playback"}

HANDLING COMPLEX COMMANDS:
When user asks to "play X" or "search for X" on YouTube/video sites:

YOUTUBE WORKFLOW:
Step 1: Navigate to YouTube (if not already there)
Step 2: Type search query into search box (system auto-presses Enter)
Step 3: Click the first video thumbnail to play

Current page determines next action:
- NOT on youtube.com → navigate_to youtube.com
- On youtube.com homepage → type_text into search box (auto-submits with Enter)
- On youtube.com search results → click_element on first video (selector: "ytd-video-renderer a#thumbnail")

Examples:
Command: "play kuley kuley song"
- If NOT on YouTube → navigate_to youtube.com
- If on YouTube homepage → type_text "kuley kuley song" 
- If on search results → click first video thumbnail

IMPORTANT: After typing a search on YouTube, the next command should click the first video!
Use selector: "ytd-video-renderer a#thumbnail" or "a#video-title" for first video

Return JSON with: action (string), parameters (object), reasoning (string)"""

        context = f"\nCurrent URL: {current_url}\nPage Title: {page_title}\n" if current_url else ""
        prompt = f"{context}User command: {command}"

        try:
            response = self.client.models.generate_content(
                model="gemini-2.5-flash",
                contents=[types.Content(role="user", parts=[types.Part(text=prompt)])],
                config=types.GenerateContentConfig(
                    system_instruction=system_prompt,
                    response_mime_type="application/json",
                ),
            )

            # Extract text from response candidates
            if response.candidates and len(response.candidates) > 0:
                candidate = response.candidates[0]
                if candidate.content and candidate.content.parts:
                    response_text = ""
                    for part in candidate.content.parts:
                        if hasattr(part, 'text') and part.text:
                            response_text += part.text

                    if response_text:
                        action_data = json.loads(response_text)

                        # Handle case where AI returns a list instead of a dict
                        if isinstance(action_data, list):
                            # If it's a list, try to use the first item
                            if len(action_data) > 0:
                                action_data = action_data[0]
                            else:
                                return None

                        # Ensure action_data is a dict
                        if not isinstance(action_data, dict):
                            return None

                        # Validate that parameters is a dict, not a list
                        if 'parameters' in action_data and isinstance(action_data['parameters'], list):
                            # Try to convert list to dict if possible, or use empty dict
                            action_data['parameters'] = {}

                        # Ensure parameters exists
                        if 'parameters' not in action_data:
                            action_data['parameters'] = {}

                        # Ensure action exists
                        if 'action' not in action_data:
                            return None

                        # Ensure reasoning exists
                        if 'reasoning' not in action_data:
                            action_data['reasoning'] = "No reasoning provided"

                        return BrowserAction(**action_data)

            return None

        except json.JSONDecodeError as e:
            raise Exception(f"Invalid JSON response from AI: {e}")
        except Exception as e:
            raise Exception(f"Failed to interpret command: {e}")

    def get_smart_selector(self, description, page_source=""):
        """Use AI to generate a smart selector for an element"""

        prompt = f"""Given this element description: "{description}"

Page context: {page_source[:1000] if page_source else "No context available"}

Generate the most reliable CSS selector or XPath to find this element. 
Respond with JSON containing: {{"selector": "...", "by_type": "css or xpath", "confidence": 0-1}}"""

        try:
            response = self.client.models.generate_content(
                model="gemini-2.5-flash",
                contents=prompt
            )

            # Extract text from response candidates
            if response.candidates and len(response.candidates) > 0:
                candidate = response.candidates[0]
                if candidate.content and candidate.content.parts:
                    response_text = ""
                    for part in candidate.content.parts:
                        if hasattr(part, 'text') and part.text:
                            response_text += part.text

                    if response_text:
                        return json.loads(response_text)

            return {"selector": description, "by_type": "id", "confidence": 0.5}

        except Exception as e:
            return {"selector": description, "by_type": "id", "confidence": 0.5}

    def analyze_screen(self, screenshot_path: str, question: str = "What do you see on this screen?"):
        """Use Gemini Vision to analyze screenshot and answer questions about what's visible"""
        try:
            # Read and encode the image
            with open(screenshot_path, 'rb') as f:
                image_data = f.read()

            # Create the vision prompt
            prompt = f"""You are analyzing a web page screenshot. 

Question: {question}

Please provide a detailed analysis including:
1. What you see on the screen (main elements, text, images)
2. The purpose/type of the page (e.g., login page, product page, search results)
3. Key interactive elements (buttons, forms, links)
4. Any important information or calls to action
5. Suggestions for what actions could be taken

Be specific and detailed in your analysis."""

            # Use Gemini Vision model
            response = self.client.models.generate_content(
                model="gemini-2.0-flash-exp",
                contents=[
                    types.Content(
                        role="user",
                        parts=[
                            types.Part(text=prompt),
                            types.Part(
                                inline_data=types.Blob(
                                    mime_type="image/png",
                                    data=image_data
                                )
                            )
                        ]
                    )
                ]
            )

            # Extract the analysis text
            if response.candidates and len(response.candidates) > 0:
                candidate = response.candidates[0]
                if candidate.content and candidate.content.parts:
                    analysis_text = ""
                    for part in candidate.content.parts:
                        if hasattr(part, 'text') and part.text:
                            analysis_text += part.text
                    return analysis_text if analysis_text else "Could not analyze the screen."

            return "No analysis available from vision model."

        except Exception as e:
            return f"Error analyzing screen: {str(e)}"

    def find_element_by_vision(self, screenshot_path: str, description: str):
        """Use vision AI to find elements on screen and suggest selectors"""
        try:
            with open(screenshot_path, 'rb') as f:
                image_data = f.read()

            prompt = f"""Analyze this web page screenshot and find: "{description}"

Please identify:
1. Is this element visible on the screen? (yes/no)
2. What type of element is it? (button, input field, link, image, etc.)
3. What text or label is associated with it?
4. Where is it located on the page? (top, middle, bottom, left, right)
5. Suggest the best CSS selector or approach to find it

Respond in JSON format:
{{
    "found": true/false,
    "element_type": "type",
    "text": "text content",
    "location": "position",
    "selector_suggestions": ["selector1", "selector2"],
    "reasoning": "explanation"
}}"""

            response = self.client.models.generate_content(
                model="gemini-2.0-flash-exp",
                contents=[
                    types.Content(
                        role="user",
                        parts=[
                            types.Part(text=prompt),
                            types.Part(
                                inline_data=types.Blob(
                                    mime_type="image/png",
                                    data=image_data
                                )
                            )
                        ]
                    )
                ],
                config=types.GenerateContentConfig(
                    response_mime_type="application/json"
                )
            )

            if response.candidates and len(response.candidates) > 0:
                candidate = response.candidates[0]
                if candidate.content and candidate.content.parts:
                    response_text = ""
                    for part in candidate.content.parts:
                        if hasattr(part, 'text') and part.text:
                            response_text += part.text

                    if response_text:
                        return json.loads(response_text)

            return {"found": False, "error": "Could not analyze image"}

        except Exception as e:
            return {"found": False, "error": str(e)}

    def vision_guided_action(self, screenshot_path: str, user_intent: str):
        """Use vision to understand the screen and suggest the next action"""
        try:
            with open(screenshot_path, 'rb') as f:
                image_data = f.read()

            prompt = f"""You are controlling a web browser. Analyze this screenshot and the user's intent.

User wants to: {user_intent}

Based on what you see on the screen, suggest the BEST next action to accomplish this goal.

Respond in JSON format:
{{
    "action": "navigate_to|click_element|type_text|scroll|wait_for_text|etc",
    "parameters": {{}},
    "reasoning": "why this action makes sense based on what's visible",
    "confidence": 0.0-1.0,
    "screen_analysis": "what you see that led to this decision"
}}"""

            response = self.client.models.generate_content(
                model="gemini-2.0-flash-exp",
                contents=[
                    types.Content(
                        role="user",
                        parts=[
                            types.Part(text=prompt),
                            types.Part(
                                inline_data=types.Blob(
                                    mime_type="image/png",
                                    data=image_data
                                )
                            )
                        ]
                    )
                ],
                config=types.GenerateContentConfig(
                    response_mime_type="application/json"
                )
            )

            if response.candidates and len(response.candidates) > 0:
                candidate = response.candidates[0]
                if candidate.content and candidate.content.parts:
                    response_text = ""
                    for part in candidate.content.parts:
                        if hasattr(part, 'text') and part.text:
                            response_text += part.text

                    if response_text:
                        return json.loads(response_text)

            return {"action": "unknown", "error": "Could not analyze"}

        except Exception as e:
            return {"action": "unknown", "error": str(e)}

    def extract_text_from_screen(self, screenshot_path: str):
        """OCR - Extract ALL text visible on the screen"""
        try:
            with open(screenshot_path, 'rb') as f:
                image_data = f.read()

            prompt = """Extract ALL visible text from this screenshot.

Please provide:
1. All readable text, organized by sections
2. Button labels and link text
3. Form field labels and placeholders
4. Headings and titles
5. Menu items
6. Any other visible text

Respond in JSON format:
{
    "page_title": "main heading or title",
    "all_text": "all extracted text",
    "buttons": ["button1", "button2"],
    "links": ["link1", "link2"],
    "form_fields": ["field1", "field2"],
    "headings": ["heading1", "heading2"],
    "other_elements": ["element1", "element2"]
}"""

            response = self.client.models.generate_content(
                model="gemini-2.0-flash-exp",
                contents=[
                    types.Content(
                        role="user",
                        parts=[
                            types.Part(text=prompt),
                            types.Part(
                                inline_data=types.Blob(
                                    mime_type="image/png",
                                    data=image_data
                                )
                            )
                        ]
                    )
                ],
                config=types.GenerateContentConfig(
                    response_mime_type="application/json"
                )
            )

            if response.candidates and len(response.candidates) > 0:
                candidate = response.candidates[0]
                if candidate.content and candidate.content.parts:
                    response_text = ""
                    for part in candidate.content.parts:
                        if hasattr(part, 'text') and part.text:
                            response_text += part.text

                    if response_text:
                        return json.loads(response_text)

            return {"error": "Could not extract text"}

        except Exception as e:
            return {"error": str(e)}

    def understand_page_context(self, screenshot_path: str):
        """Deep understanding of what's on screen - purpose, content, and available actions"""
        try:
            with open(screenshot_path, 'rb') as f:
                image_data = f.read()

            prompt = """You are an AI that understands web pages. Analyze this screenshot comprehensively.

Provide a COMPLETE understanding of:
1. What website/page is this? (identify the site)
2. What is the main purpose of this page?
3. What content is displayed? (summarize what you see)
4. What actions can a user take? (all clickable elements, forms, etc.)
5. What is the current state? (logged in? search results? video playing?)
6. Any text, images, or media visible
7. Navigation elements (menus, breadcrumbs, etc.)

Respond in JSON format:
{
    "website": "name of the website",
    "page_type": "homepage|search|video|product|login|etc",
    "purpose": "what this page is for",
    "content_summary": "detailed summary of visible content",
    "available_actions": ["action1", "action2"],
    "interactive_elements": {
        "buttons": ["button1", "button2"],
        "input_fields": ["field1", "field2"],
        "links": ["link1", "link2"]
    },
    "current_state": "description of current page state",
    "visible_text": "key text content",
    "navigation": ["menu1", "menu2"],
    "suggestions": "what the user could do next"
}"""

            response = self.client.models.generate_content(
                model="gemini-2.0-flash-exp",
                contents=[
                    types.Content(
                        role="user",
                        parts=[
                            types.Part(text=prompt),
                            types.Part(
                                inline_data=types.Blob(
                                    mime_type="image/png",
                                    data=image_data
                                )
                            )
                        ]
                    )
                ],
                config=types.GenerateContentConfig(
                    response_mime_type="application/json"
                )
            )

            if response.candidates and len(response.candidates) > 0:
                candidate = response.candidates[0]
                if candidate.content and candidate.content.parts:
                    response_text = ""
                    for part in candidate.content.parts:
                        if hasattr(part, 'text') and part.text:
                            response_text += part.text

                    if response_text:
                        return json.loads(response_text)

            return {"error": "Could not understand page"}

        except Exception as e:
            return {"error": str(e)}

    def smart_element_recognition(self, screenshot_path: str, element_description: str):
        """Advanced element recognition with position and visual characteristics"""
        try:
            with open(screenshot_path, 'rb') as f:
                image_data = f.read()

            prompt = f"""Find and analyze this element: "{element_description}"

Provide detailed recognition information:
1. Is it visible? Where exactly?
2. What does it look like? (color, size, style)
3. What text is on/near it?
4. Exact position (coordinates if possible)
5. What type of element? (button, link, input, etc.)
6. How to interact with it?
7. Multiple ways to identify it (class, id, text, position)

Respond in JSON format:
{{
    "found": true/false,
    "element_type": "button|link|input|image|etc",
    "visual_description": "color, size, appearance",
    "text_content": "any text on or near element",
    "position": "exact location description",
    "coordinates": "approximate x,y position",
    "identification_methods": {{
        "by_text": "text to search",
        "by_selector": "suggested CSS selector",
        "by_xpath": "suggested XPath",
        "by_attributes": {{"attribute": "value"}}
    }},
    "interaction_type": "click|type|hover|etc",
    "confidence": 0.0-1.0,
    "similar_elements": ["list of similar elements if any"],
    "context": "what's around this element"
}}"""

            response = self.client.models.generate_content(
                model="gemini-2.0-flash-exp",
                contents=[
                    types.Content(
                        role="user",
                        parts=[
                            types.Part(text=prompt),
                            types.Part(
                                inline_data=types.Blob(
                                    mime_type="image/png",
                                    data=image_data
                                )
                            )
                        ]
                    )
                ],
                config=types.GenerateContentConfig(
                    response_mime_type="application/json"
                )
            )

            if response.candidates and len(response.candidates) > 0:
                candidate = response.candidates[0]
                if candidate.content and candidate.content.parts:
                    response_text = ""
                    for part in candidate.content.parts:
                        if hasattr(part, 'text') and part.text:
                            response_text += part.text

                    if response_text:
                        return json.loads(response_text)

            return {"found": False, "error": "Could not recognize element"}

        except Exception as e:
            return {"found": False, "error": str(e)}

    def plan_multi_step_sequence(self, user_goal: str, current_url: str = "", page_title: str = ""):
        """Create a complete step-by-step plan to achieve a complex goal"""
        try:
            context = f"\nCurrent URL: {current_url}\nPage Title: {page_title}\n" if current_url else ""

            prompt = f"""{context}User's Goal: {user_goal}

You are a browser automation planner. Break down this goal into a complete sequence of browser actions.

IMPORTANT:
- Create a COMPLETE plan that achieves the entire goal
- Each step should be one atomic action
- Steps will be executed in sequence
- Include ALL necessary steps (navigate, search, click, type, etc.)
- Be specific with selectors and parameters
- RESPOND WITH VALID JSON ONLY - no markdown, no code blocks, no extra text
- Use double quotes for all strings, not single quotes
- Do not include trailing commas
- Do not include comments in the JSON

Respond in JSON format with a list of actions:
{{
    "goal_understanding": "what the user wants to accomplish",
    "steps": [
        {{
            "step_number": 1,
            "action": "action_name",
            "parameters": {{}},
            "reasoning": "why this step"
        }},
        {{
            "step_number": 2,
            "action": "action_name", 
            "parameters": {{}},
            "reasoning": "why this step"
        }}
    ],
    "expected_outcome": "what should happen after all steps"
}}

Available actions:
- navigate_to: {{"url": "string"}}
- type_text: {{"selector": "string", "text": "string", "by_type": "css"}}
- click_element: {{"selector": "string", "by_type": "css|xpath|link_text"}}
- wait_for_element: {{"selector": "string", "timeout": 10}}
- wait_for_text: {{"text": "string", "timeout": 10}}
- scroll: {{"direction": "up|down", "amount": 500}}

Examples:
Goal: "play bb ki vines on youtube"
Steps:
1. navigate_to youtube.com (if not there)
2. type_text in search box "bb ki vines"
3. wait_for_text "results" (wait for results to load)
4. click_element first video

Goal: "search for python on google"
Steps:
1. navigate_to google.com (if not there)
2. type_text in search box "python"

Now create a complete plan for: {user_goal}"""

            response = self.client.models.generate_content(
                model="gemini-2.5-flash",
                contents=[types.Content(role="user", parts=[types.Part(text=prompt)])],
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                ),
            )

            if response.candidates and len(response.candidates) > 0:
                candidate = response.candidates[0]
                if candidate.content and candidate.content.parts:
                    response_text = ""
                    for part in candidate.content.parts:
                        if hasattr(part, 'text') and part.text:
                            response_text += part.text

                    if response_text:
                        try:
                            plan = self._safe_json_parse(response_text, "plan_multi_step_sequence")
                            return plan
                        except json.JSONDecodeError as json_err:
                            return {"error": f"Invalid JSON response from AI: {str(json_err)}"}

            return {"error": "Could not create plan - no response from AI"}

        except json.JSONDecodeError as json_err:
            return {"error": f"JSON parsing error: {str(json_err)}"}
        except Exception as e:
            return {"error": f"Planning error: {str(e)}"}

    def ask_clarification(self, command: str, current_url: str = "", page_title: str = ""):
        """Ask AI to generate clarifying questions when command is ambiguous"""
        try:
            context = f"\nCurrent URL: {current_url}\nPage Title: {page_title}\n" if current_url else ""

            prompt = f"""{context}User Command: {command}

You are a helpful chatbot assistant for browser automation. The user's command is unclear or ambiguous.

Analyze the command and generate clarifying questions to better understand what the user wants.

IMPORTANT:
- RESPOND WITH VALID JSON ONLY - no markdown, no code blocks, no extra text
- Use double quotes for all strings, not single quotes
- Do not include trailing commas
- Do not include comments in the JSON

Respond in JSON format:
{{
    "is_ambiguous": true/false,
    "ambiguity_reasons": ["reason1", "reason2"],
    "clarifying_questions": [
        {{
            "question": "What do you mean by...",
            "why_asking": "To understand...",
            "suggested_answers": ["option1", "option2"]
        }}
    ],
    "possible_interpretations": [
        {{
            "interpretation": "The user wants to...",
            "confidence": 0.7
        }}
    ]
}}

Examples of ambiguous commands:
- "click" → Which element? Where?
- "search" → Search for what? On which site?
- "play" → Play what? Where?
- "open" → Open what URL?

Examples of clear commands:
- "go to youtube.com" → Clear action
- "click the login button" → Clear element
- "search for python on google" → Clear query and site

Analyze: {command}"""

            response = self.client.models.generate_content(
                model="gemini-2.5-flash",
                contents=[types.Content(role="user", parts=[types.Part(text=prompt)])],
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                ),
            )

            if response.candidates and len(response.candidates) > 0:
                candidate = response.candidates[0]
                if candidate.content and candidate.content.parts:
                    response_text = ""
                    for part in candidate.content.parts:
                        if hasattr(part, 'text') and part.text:
                            response_text += part.text

                    if response_text:
                        try:
                            clarification = self._safe_json_parse(response_text, "ask_clarification")
                            return clarification
                        except json.JSONDecodeError as json_err:
                            return {"is_ambiguous": False, "error": f"Invalid JSON: {str(json_err)}"}

            return {"is_ambiguous": False}

        except json.JSONDecodeError as json_err:
            return {"is_ambiguous": False, "error": f"JSON error: {str(json_err)}"}
        except Exception as e:
            return {"is_ambiguous": False, "error": str(e)}

    def interpret_with_clarification(self, original_command: str, clarification_answer: str, current_url: str = "",
                                     page_title: str = ""):
        """Re-interpret command with user's clarification"""
        try:
            context = f"\nCurrent URL: {current_url}\nPage Title: {page_title}\n" if current_url else ""

            enhanced_command = f"{original_command}\n\nClarification: {clarification_answer}"

            # Use the normal interpret_command with enhanced context
            return self.interpret_command(enhanced_command, current_url, page_title)

        except Exception as e:
            return None
