import os
import time
import json
import pickle
from datetime import datetime
from typing import List, Dict, Any, Optional
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from webdriver_manager.chrome import ChromeDriverManager
from selenium.common.exceptions import TimeoutException, NoSuchElementException


class BrowserAutomator:
    def __init__(self):
        self.driver = None
        self.wait = None
        self.action_history = []
        self.recording = False
        self.recorded_sequence = []
        self.tab_handles = {}
        self.current_tab_name = "main"

    def start_browser(self, headless=False):
        """Initialize and start the browser"""
        chrome_options = Options()
        if headless:
            chrome_options.add_argument('--headless=new')
        chrome_options.add_argument('--no-sandbox')
        chrome_options.add_argument('--disable-dev-shm-usage')
        chrome_options.add_argument('--disable-gpu')
        chrome_options.add_argument('--window-size=1920,1080')
        chrome_options.add_argument('--disable-software-rasterizer')

        # Try to use system chromium
        try:
            # Try to find chromium binary
            import subprocess
            result = subprocess.run(['which', 'chromium'], capture_output=True, text=True)
            if result.returncode == 0:
                chrome_options.binary_location = result.stdout.strip()

            # Use system chromedriver if available
            driver_result = subprocess.run(['which', 'chromedriver'], capture_output=True, text=True)
            if driver_result.returncode == 0:
                service = Service(driver_result.stdout.strip())
            else:
                service = Service(ChromeDriverManager().install())
        except:
            service = Service(ChromeDriverManager().install())

        self.driver = webdriver.Chrome(service=service, options=chrome_options)
        self.wait = WebDriverWait(self.driver, 10)

        # Register the initial window handle as "main" tab
        self.tab_handles["main"] = self.driver.current_window_handle
        self.current_tab_name = "main"

        return True

    def navigate_to(self, url):
        """Navigate to a URL"""
        if not url.startswith('http'):
            url = 'https://' + url
        self.driver.get(url)
        time.sleep(2)
        return f"Navigated to {url}"

    def click_element(self, selector, by_type="css"):
        """Click an element on the page with fallback selectors"""
        by_map = {
            "css": By.CSS_SELECTOR,
            "xpath": By.XPATH,
            "id": By.ID,
            "name": By.NAME,
            "class": By.CLASS_NAME,
            "tag": By.TAG_NAME,
            "link_text": By.LINK_TEXT,
            "partial_link_text": By.PARTIAL_LINK_TEXT
        }

        # Try the provided selector first
        try:
            element = self.wait.until(
                EC.element_to_be_clickable((by_map.get(by_type, By.CSS_SELECTOR), selector))
            )
            element.click()
            return f"Clicked element: {selector}"
        except:
            pass

        # If that fails, try common fallback selectors for search boxes
        fallback_selectors = [
            (By.CSS_SELECTOR, "input[name='search_query']"),  # YouTube
            (By.CSS_SELECTOR, "textarea[name='q']"),  # Google
            (By.CSS_SELECTOR, "input[name='q']"),  # Google old
            (By.CSS_SELECTOR, "input#search"),
            (By.CSS_SELECTOR, "input[type='search']"),
            (By.CSS_SELECTOR, "input[type='text']"),
            (By.CSS_SELECTOR, "textarea"),
            (By.CSS_SELECTOR, "input"),
        ]

        for by, fallback_sel in fallback_selectors:
            try:
                element = self.wait.until(EC.element_to_be_clickable((by, fallback_sel)))
                element.click()
                return f"Clicked element using fallback: {fallback_sel}"
            except:
                continue

        return f"Error: Could not find clickable element with selector '{selector}' or any fallbacks"

    def type_text(self, selector, text, by_type="css"):
        """Type text into an input field with fallback selectors"""
        by_map = {
            "css": By.CSS_SELECTOR,
            "xpath": By.XPATH,
            "id": By.ID,
            "name": By.NAME,
            "class": By.CLASS_NAME
        }

        # Try the provided selector first
        try:
            element = self.wait.until(
                EC.presence_of_element_located((by_map.get(by_type, By.CSS_SELECTOR), selector))
            )
            element.clear()
            element.send_keys(text)
            # Press Enter if it's a search box
            if 'search' in selector.lower():
                element.send_keys(Keys.ENTER)
            return f"Typed '{text}' into {selector}"
        except:
            pass

        # If that fails, try common fallback selectors
        fallback_selectors = [
            # Code editors (Monaco, CodeMirror, etc.)
            (By.CSS_SELECTOR, "div[role='textbox']"),  # LeetCode Monaco Editor
            (By.CSS_SELECTOR, ".monaco-editor textarea"),  # Monaco Editor textarea
            (By.CSS_SELECTOR, "div.CodeMirror textarea"),  # CodeMirror
            (By.CSS_SELECTOR, "[contenteditable='true']"),  # Generic contenteditable
            # Search boxes
            (By.CSS_SELECTOR, "input[name='search_query']"),  # YouTube
            (By.CSS_SELECTOR, "textarea[name='q']"),  # Google
            (By.CSS_SELECTOR, "input[name='q']"),  # Google old
            (By.CSS_SELECTOR, "input#search"),
            (By.CSS_SELECTOR, "input[type='search']"),
            # Generic inputs
            (By.CSS_SELECTOR, "input[type='text']"),
            (By.CSS_SELECTOR, "textarea"),
            (By.CSS_SELECTOR, "input"),
        ]

        for by, fallback_sel in fallback_selectors:
            try:
                element = self.wait.until(EC.presence_of_element_located((by, fallback_sel)))

                # For contenteditable or role=textbox, try JavaScript approach
                if 'contenteditable' in fallback_sel or 'role' in fallback_sel:
                    try:
                        # Click to focus
                        element.click()
                        time.sleep(0.5)
                        # Try to clear existing content
                        element.send_keys(Keys.CONTROL + "a")
                        time.sleep(0.2)
                        element.send_keys(Keys.DELETE)
                        time.sleep(0.2)
                        # Type the text
                        element.send_keys(text)
                        return f"Typed '{text[:50]}...' into code editor using {fallback_sel}"
                    except:
                        # Fallback: try direct JavaScript insertion
                        try:
                            self.driver.execute_script(f"arguments[0].textContent = `{text}`;", element)
                            return f"Inserted code using JavaScript into {fallback_sel}"
                        except:
                            continue
                else:
                    # Standard input/textarea
                    element.clear()
                    element.send_keys(text)
                    # Press Enter for search boxes
                    if 'search' in fallback_sel.lower() or 'q' in fallback_sel:
                        element.send_keys(Keys.ENTER)
                    return f"Typed '{text}' using fallback: {fallback_sel}"
            except:
                continue

        # Last resort: try to use Monaco API via JavaScript
        try:
            monaco_script = f"""
            var editor = monaco?.editor?.getModels()?.[0];
            if (editor) {{
                editor.setValue(`{text}`);
                return 'Monaco API';
            }}
            return null;
            """
            result = self.driver.execute_script(monaco_script)
            if result:
                return f"Typed code using Monaco Editor API"
        except:
            pass

        return f"Error: Could not find input field with selector '{selector}' or any fallbacks"

    def get_text(self, selector, by_type="css"):
        """Get text from an element"""
        try:
            by_map = {
                "css": By.CSS_SELECTOR,
                "xpath": By.XPATH,
                "id": By.ID,
                "class": By.CLASS_NAME
            }

            element = self.driver.find_element(by_map.get(by_type, By.CSS_SELECTOR), selector)
            return element.text
        except Exception as e:
            return f"Error getting text: {str(e)}"

    def take_screenshot(self, filename="screenshot.png"):
        """Take a screenshot of the current page"""
        try:
            self.driver.save_screenshot(filename)
            return f"Screenshot saved as {filename}"
        except Exception as e:
            return f"Error taking screenshot: {str(e)}"

    def capture_screen_for_analysis(self):
        """Capture screenshot for AI vision analysis (returns filename)"""
        try:
            import tempfile
            import os
            temp_file = tempfile.NamedTemporaryFile(delete=False, suffix='.png', prefix='screen_')
            filename = temp_file.name
            temp_file.close()
            self.driver.save_screenshot(filename)
            return filename
        except Exception as e:
            return None

    def scroll(self, direction="down", amount=500):
        """Scroll the page"""
        if direction == "down":
            self.driver.execute_script(f"window.scrollBy(0, {amount})")
        elif direction == "up":
            self.driver.execute_script(f"window.scrollBy(0, -{amount})")
        return f"Scrolled {direction} by {amount}px"

    def go_back(self):
        """Go back in browser history"""
        self.driver.back()
        return "Navigated back"

    def go_forward(self):
        """Go forward in browser history"""
        self.driver.forward()
        return "Navigated forward"

    def refresh(self):
        """Refresh the current page"""
        self.driver.refresh()
        return "Page refreshed"

    def get_current_url(self):
        """Get the current URL"""
        return self.driver.current_url

    def get_page_title(self):
        """Get the page title"""
        return self.driver.title

    def find_elements_by_text(self, text):
        """Find elements containing specific text"""
        try:
            elements = self.driver.find_elements(By.XPATH, f"//*[contains(text(), '{text}')]")
            return f"Found {len(elements)} elements containing '{text}'"
        except Exception as e:
            return f"Error finding elements: {str(e)}"

    def wait_for_element(self, selector, by_type="css", timeout=10):
        """Wait for an element to be present"""
        try:
            by_map = {
                "css": By.CSS_SELECTOR,
                "xpath": By.XPATH,
                "id": By.ID,
                "class": By.CLASS_NAME
            }
            wait = WebDriverWait(self.driver, timeout)
            wait.until(EC.presence_of_element_located((by_map.get(by_type, By.CSS_SELECTOR), selector)))
            return f"Element {selector} is now present"
        except TimeoutException:
            return f"Timeout waiting for element: {selector}"

    def execute_javascript(self, script):
        """Execute custom JavaScript"""
        try:
            result = self.driver.execute_script(script)
            return f"JavaScript executed. Result: {result}"
        except Exception as e:
            return f"Error executing JavaScript: {str(e)}"

    def get_page_source(self):
        """Get the HTML source of the current page"""
        return self.driver.page_source

    def close_browser(self):
        """Close the browser"""
        if self.driver:
            self.driver.quit()
            self.driver = None
            return "Browser closed"
        return "Browser was not running"

    def _record_action(self, action: str, params: Dict[str, Any]):
        """Internal method to record actions to history"""
        action_record = {
            "timestamp": datetime.now().isoformat(),
            "action": action,
            "parameters": params,
            "url": self.driver.current_url if self.driver else None
        }
        self.action_history.append(action_record)
        if self.recording:
            self.recorded_sequence.append(action_record)

    def new_tab(self, name: Optional[str] = None, url: Optional[str] = None):
        """Open a new browser tab"""
        try:
            self.driver.execute_script("window.open('');")
            time.sleep(0.5)
            new_handle = self.driver.window_handles[-1]

            if name is None:
                name = f"tab_{len(self.tab_handles) + 1}"

            self.tab_handles[name] = new_handle
            self.driver.switch_to.window(new_handle)
            self.current_tab_name = name

            if url:
                self.navigate_to(url)

            return f"Opened new tab '{name}'"
        except Exception as e:
            return f"Error opening new tab: {str(e)}"

    def switch_tab(self, name: str):
        """Switch to a named tab"""
        try:
            if name in self.tab_handles:
                self.driver.switch_to.window(self.tab_handles[name])
                self.current_tab_name = name
                return f"Switched to tab '{name}'"
            else:
                return f"Tab '{name}' not found. Available tabs: {list(self.tab_handles.keys())}"
        except Exception as e:
            return f"Error switching tab: {str(e)}"

    def close_tab(self, name: Optional[str] = None):
        """Close a named tab or current tab"""
        try:
            if name is None:
                name = self.current_tab_name

            if name in self.tab_handles:
                self.driver.switch_to.window(self.tab_handles[name])
                self.driver.close()
                del self.tab_handles[name]

                # Switch to remaining window if any exist
                if self.driver.window_handles:
                    self.driver.switch_to.window(self.driver.window_handles[0])
                    # Find which tab name corresponds to the current window
                    current_handle = self.driver.current_window_handle
                    for tab_name, handle in self.tab_handles.items():
                        if handle == current_handle:
                            self.current_tab_name = tab_name
                            break
                    else:
                        # If not found, set to first available tab or main
                        self.current_tab_name = list(self.tab_handles.keys())[0] if self.tab_handles else "main"

                return f"Closed tab '{name}'"
            else:
                return f"Tab '{name}' not found. Available tabs: {list(self.tab_handles.keys())}"
        except Exception as e:
            return f"Error closing tab: {str(e)}"

    def list_tabs(self):
        """List all open tabs"""
        tab_info = []
        for name, handle in self.tab_handles.items():
            try:
                self.driver.switch_to.window(handle)
                title = self.driver.title
                url = self.driver.current_url
                current = " (current)" if name == self.current_tab_name else ""
                tab_info.append(f"{name}{current}: {title} - {url}")
            except:
                tab_info.append(f"{name}: (unavailable)")

        if self.current_tab_name in self.tab_handles:
            self.driver.switch_to.window(self.tab_handles[self.current_tab_name])

        return "\n".join(tab_info) if tab_info else "No named tabs open"

    def start_recording(self):
        """Start recording action sequence"""
        self.recording = True
        self.recorded_sequence = []
        return "Started recording actions"

    def stop_recording(self):
        """Stop recording action sequence"""
        self.recording = False
        return f"Stopped recording. Captured {len(self.recorded_sequence)} actions"

    def save_sequence(self, filename: str):
        """Save recorded sequence to file"""
        try:
            with open(filename, 'w') as f:
                json.dump(self.recorded_sequence, f, indent=2)
            return f"Saved {len(self.recorded_sequence)} actions to {filename}"
        except Exception as e:
            return f"Error saving sequence: {str(e)}"

    def load_sequence(self, filename: str):
        """Load action sequence from file"""
        try:
            with open(filename, 'r') as f:
                self.recorded_sequence = json.load(f)
            return f"Loaded {len(self.recorded_sequence)} actions from {filename}"
        except Exception as e:
            return f"Error loading sequence: {str(e)}"

    def replay_sequence(self, speed: float = 1.0):
        """Replay recorded action sequence"""
        if not self.recorded_sequence:
            return "No sequence to replay"

        results = []
        for action_record in self.recorded_sequence:
            action = action_record["action"]
            params = action_record["parameters"]

            if action == "navigate_to":
                result = self.navigate_to(params["url"])
            elif action == "click_element":
                result = self.click_element(params["selector"], params.get("by_type", "css"))
            elif action == "type_text":
                result = self.type_text(params["selector"], params["text"], params.get("by_type", "css"))
            elif action == "scroll":
                result = self.scroll(params.get("direction", "down"), params.get("amount", 500))
            else:
                result = f"Skipped unknown action: {action}"

            results.append(result)
            time.sleep(1 / speed)

        return f"Replayed {len(results)} actions"

    def extract_table(self, selector: str = "table"):
        """Extract data from HTML table"""
        try:
            tables = self.driver.find_elements(By.CSS_SELECTOR, selector)
            if not tables:
                return "No tables found"

            table_data = []
            for table in tables[:1]:
                rows = table.find_elements(By.TAG_NAME, "tr")
                for row in rows:
                    cells = row.find_elements(By.TAG_NAME, "td")
                    if not cells:
                        cells = row.find_elements(By.TAG_NAME, "th")
                    row_data = [cell.text for cell in cells]
                    if row_data:
                        table_data.append(row_data)

            return json.dumps(table_data, indent=2)
        except Exception as e:
            return f"Error extracting table: {str(e)}"

    def extract_links(self, contains: Optional[str] = None):
        """Extract all links from the page"""
        try:
            links = self.driver.find_elements(By.TAG_NAME, "a")
            link_data = []

            for link in links:
                href = link.get_attribute("href")
                text = link.text.strip()

                if href and (contains is None or contains.lower() in href.lower() or contains.lower() in text.lower()):
                    link_data.append({"text": text, "url": href})

            return json.dumps(link_data[:50], indent=2)
        except Exception as e:
            return f"Error extracting links: {str(e)}"

    def extract_images(self):
        """Extract all image URLs from the page"""
        try:
            images = self.driver.find_elements(By.TAG_NAME, "img")
            image_data = []

            for img in images[:30]:
                src = img.get_attribute("src")
                alt = img.get_attribute("alt")
                if src:
                    image_data.append({"src": src, "alt": alt or ""})

            return json.dumps(image_data, indent=2)
        except Exception as e:
            return f"Error extracting images: {str(e)}"

    def extract_all_text(self):
        """Extract all visible text from the page"""
        try:
            body = self.driver.find_element(By.TAG_NAME, "body")
            return body.text[:5000]
        except Exception as e:
            return f"Error extracting text: {str(e)}"

    def save_cookies(self, filename: str = "cookies.pkl"):
        """Save browser cookies to file"""
        try:
            cookies = self.driver.get_cookies()
            with open(filename, 'wb') as f:
                pickle.dump(cookies, f)
            return f"Saved {len(cookies)} cookies to {filename}"
        except Exception as e:
            return f"Error saving cookies: {str(e)}"

    def load_cookies(self, filename: str = "cookies.pkl"):
        """Load cookies from file"""
        try:
            with open(filename, 'rb') as f:
                cookies = pickle.load(f)

            for cookie in cookies:
                try:
                    self.driver.add_cookie(cookie)
                except Exception:
                    pass

            return f"Loaded {len(cookies)} cookies from {filename}"
        except Exception as e:
            return f"Error loading cookies: {str(e)}"

    def clear_cookies(self):
        """Clear all browser cookies"""
        try:
            self.driver.delete_all_cookies()
            return "Cleared all cookies"
        except Exception as e:
            return f"Error clearing cookies: {str(e)}"

    def get_history(self, limit: int = 10):
        """Get recent action history"""
        recent = self.action_history[-limit:]
        history_text = []
        for i, action in enumerate(recent, 1):
            history_text.append(f"{i}. {action['action']} at {action['timestamp']}")
        return "\n".join(history_text) if history_text else "No history available"

    def wait_for_text(self, text: str, timeout: int = 10):
        """Wait for specific text to appear on page"""
        try:
            WebDriverWait(self.driver, timeout).until(
                EC.presence_of_element_located((By.XPATH, f"//*[contains(text(), '{text}')]"))
            )
            return f"Text '{text}' found on page"
        except TimeoutException:
            return f"Timeout: Text '{text}' not found after {timeout} seconds"

    def wait_for_url_change(self, timeout: int = 10):
        """Wait for URL to change"""
        try:
            current_url = self.driver.current_url
            WebDriverWait(self.driver, timeout).until(EC.url_changes(current_url))
            return f"URL changed to: {self.driver.current_url}"
        except TimeoutException:
            return "Timeout: URL did not change"

    def wait_for_element_state(self, selector: str, state: str = "visible", timeout: int = 10):
        """Wait for element to reach specific state (visible, clickable, invisible)"""
        try:
            by = By.CSS_SELECTOR
            wait = WebDriverWait(self.driver, timeout)

            if state == "visible":
                wait.until(EC.visibility_of_element_located((by, selector)))
            elif state == "clickable":
                wait.until(EC.element_to_be_clickable((by, selector)))
            elif state == "invisible":
                wait.until(EC.invisibility_of_element_located((by, selector)))
            else:
                return f"Unknown state: {state}"

            return f"Element '{selector}' is now {state}"
        except TimeoutException:
            return f"Timeout: Element '{selector}' did not become {state}"

    def detect_form(self):
        """Detect all forms on the page"""
        try:
            forms = self.driver.find_elements(By.TAG_NAME, "form")
            form_data = []

            for i, form in enumerate(forms, 1):
                inputs = form.find_elements(By.CSS_SELECTOR, "input, textarea, select")
                fields = []

                for inp in inputs:
                    field_type = inp.get_attribute("type") or "text"
                    name = inp.get_attribute("name") or inp.get_attribute("id") or f"field_{len(fields)}"
                    placeholder = inp.get_attribute("placeholder") or ""
                    fields.append({
                        "name": name,
                        "type": field_type,
                        "placeholder": placeholder
                    })

                form_data.append({
                    "form_index": i,
                    "fields": fields
                })

            return json.dumps(form_data, indent=2)
        except Exception as e:
            return f"Error detecting forms: {str(e)}"

    def fill_form(self, form_data: Dict[str, str]):
        """Fill form fields with provided data"""
        try:
            filled_count = 0
            for field_name, value in form_data.items():
                selectors = [
                    f"input[name='{field_name}']",
                    f"textarea[name='{field_name}']",
                    f"select[name='{field_name}']",
                    f"input[id='{field_name}']",
                    f"textarea[id='{field_name}']"
                ]

                for selector in selectors:
                    try:
                        element = self.driver.find_element(By.CSS_SELECTOR, selector)
                        element.clear()
                        element.send_keys(value)
                        filled_count += 1
                        break
                    except:
                        continue

            return f"Filled {filled_count} form fields"
        except Exception as e:
            return f"Error filling form: {str(e)}"

    def inspect_element(self, selector: str, by_type: str = "css"):
        """Get detailed information about an element"""
        try:
            by_map = {
                "css": By.CSS_SELECTOR,
                "xpath": By.XPATH,
                "id": By.ID,
                "class": By.CLASS_NAME
            }

            element = self.driver.find_element(by_map.get(by_type, By.CSS_SELECTOR), selector)

            info = {
                "tag": element.tag_name,
                "text": element.text[:200],
                "visible": element.is_displayed(),
                "enabled": element.is_enabled(),
                "attributes": {
                    "id": element.get_attribute("id"),
                    "class": element.get_attribute("class"),
                    "name": element.get_attribute("name"),
                    "type": element.get_attribute("type"),
                    "value": element.get_attribute("value"),
                    "href": element.get_attribute("href"),
                },
                "size": element.size,
                "location": element.location
            }

            return json.dumps(info, indent=2)
        except Exception as e:
            return f"Error inspecting element: {str(e)}"

    def get_element_info(self, selector: str):
        """Quick element info check"""
        return self.inspect_element(selector)

    def repeat_action(self, action: str, params: Dict[str, Any], count: int):
        """Repeat an action multiple times"""
        results = []
        for i in range(count):
            if action == "click_element":
                result = self.click_element(params.get("selector", ""), params.get("by_type", "css"))
            elif action == "type_text":
                result = self.type_text(params.get("selector", ""), params.get("text", ""),
                                        params.get("by_type", "css"))
            elif action == "scroll":
                result = self.scroll(params.get("direction", "down"), params.get("amount", 500))
            else:
                result = f"Unknown action: {action}"

            results.append(f"{i + 1}. {result}")
            time.sleep(0.5)

        return "\n".join(results)

    def batch_click(self, selector: str, by_type: str = "css", max_clicks: int = 10):
        """Click all matching elements"""
        try:
            by_map = {
                "css": By.CSS_SELECTOR,
                "xpath": By.XPATH,
                "class": By.CLASS_NAME
            }

            elements = self.driver.find_elements(by_map.get(by_type, By.CSS_SELECTOR), selector)
            clicked = 0

            for element in elements[:max_clicks]:
                try:
                    element.click()
                    clicked += 1
                    time.sleep(0.3)
                except:
                    continue

            return f"Clicked {clicked} out of {len(elements)} elements"
        except Exception as e:
            return f"Error batch clicking: {str(e)}"

    def get_element_count(self, selector: str, by_type: str = "css"):
        """Count elements matching selector"""
        try:
            by_map = {
                "css": By.CSS_SELECTOR,
                "xpath": By.XPATH,
                "class": By.CLASS_NAME
            }

            elements = self.driver.find_elements(by_map.get(by_type, By.CSS_SELECTOR), selector)
            return f"Found {len(elements)} elements matching '{selector}'"
        except Exception as e:
            return f"Error counting elements: {str(e)}"

    def highlight_element(self, selector: str, by_type: str = "css", duration: int = 2):
        """Visually highlight an element on the page"""
        try:
            by_map = {
                "css": By.CSS_SELECTOR,
                "xpath": By.XPATH,
                "id": By.ID
            }

            element = self.driver.find_element(by_map.get(by_type, By.CSS_SELECTOR), selector)

            original_style = element.get_attribute("style")

            self.driver.execute_script(
                "arguments[0].setAttribute('style', arguments[1]);",
                element,
                "border: 3px solid red; background-color: yellow;"
            )

            time.sleep(duration)

            self.driver.execute_script(
                "arguments[0].setAttribute('style', arguments[1]);",
                element,
                original_style or ""
            )

            return f"Highlighted element '{selector}' for {duration} seconds"
        except Exception as e:
            return f"Error highlighting element: {str(e)}"
