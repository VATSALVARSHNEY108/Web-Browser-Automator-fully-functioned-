#!/usr/bin/env python3
import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox
import threading
import queue
from browser_automator import BrowserAutomator
from ai_interpreter import AIInterpreter


class BrowserAutomatorGUI:
    def __init__(self, root):
        self.root = root
        self.root.title(' 😁VATSAL VARSHNEY - AI Browser Automator')

        # ~22.5:9 aspect ratio - 904 × 2316 pixels
        window_width = 360
        window_height = 720

        # Center the window on screen
        screen_width = root.winfo_screenwidth()
        screen_height = root.winfo_screenheight()
        x = (screen_width - window_width) // 2
        y = (screen_height - window_height) // 2

        self.root.geometry(f"{window_width}x{window_height}+{x}+{y}")
        self.root.resizable(True, True)

        # Initialize browser automation
        self.automator = BrowserAutomator()
        self.ai = AIInterpreter()
        self.browser_started = False
        self.vision_mode = False

        # Message queue for thread-safe UI updates
        self.message_queue = queue.Queue()

        # Setup UI
        self.setup_ui()

        # Start message queue processor
        self.process_queue()

    def setup_ui(self):
        # Configure style
        style = ttk.Style()
        style.theme_use('clam')

        # Configure colors
        bg_color = '#1e1e1e'
        fg_color = '#ffffff'
        accent_color = '#007acc'
        input_bg = '#2d2d2d'

        self.root.configure(bg=bg_color)

        # Main container
        main_frame = tk.Frame(self.root, bg=bg_color)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # Title
        title_label = tk.Label(
            main_frame,
            text="✨ 😁VATSAL VARSHNEY - AI Browser Automator Browser Automator",
            font=('Segoe UI', 20, 'bold'),
            bg=bg_color,
            fg=accent_color
        )
        title_label.pack(pady=(0, 10))

        # Status bar
        status_frame = tk.Frame(main_frame, bg=bg_color)
        status_frame.pack(fill=tk.X, pady=(0, 10))

        self.status_label = tk.Label(
            status_frame,
            text="🔴 Browser: Not Started | Vision: OFF",
            font=('Segoe UI', 10),
            bg=bg_color,
            fg='#ffaa00',
            anchor='w'
        )
        self.status_label.pack(side=tk.LEFT, fill=tk.X, expand=True)

        # Help button
        help_btn = tk.Button(
            status_frame,
            text="❓ Help",
            command=self.show_help,
            bg=accent_color,
            fg=fg_color,
            font=('Segoe UI', 9),
            relief=tk.FLAT,
            cursor='hand2',
            padx=10,
            pady=2
        )
        help_btn.pack(side=tk.RIGHT, padx=5)

        # Output area
        output_frame = tk.Frame(main_frame, bg=bg_color)
        output_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 10))

        self.output_text = scrolledtext.ScrolledText(
            output_frame,
            wrap=tk.WORD,
            font=('Consolas', 10),
            bg=input_bg,
            fg=fg_color,
            insertbackground=fg_color,
            relief=tk.FLAT,
            padx=10,
            pady=10
        )
        self.output_text.pack(fill=tk.BOTH, expand=True)

        # Configure text tags for colors
        self.output_text.tag_config('success', foreground='#4ec9b0')
        self.output_text.tag_config('error', foreground='#f48771')
        self.output_text.tag_config('info', foreground='#569cd6')
        self.output_text.tag_config('warning', foreground='#dcdcaa')
        self.output_text.tag_config('ai', foreground='#c586c0')

        # Welcome message
        self.print_message("Welcome to AI Browser Automator! 🚀\n", 'info')
        self.print_message("Control your browser with natural language commands.\n\n", 'info')
        self.print_message("Examples:\n", 'warning')
        self.print_message("  • go to youtube.com\n", None)
        self.print_message("  • play bb ki vines on youtube\n", None)
        self.print_message("  • click the search button\n", None)
        self.print_message("  • extract all links\n", None)
        self.print_message("  • vision mode on\n\n", None)
        self.print_message("Type 'help' for more commands or 'quit' to exit.\n\n", 'warning')

        # Input area
        input_frame = tk.Frame(main_frame, bg=bg_color)
        input_frame.pack(fill=tk.X)

        # Command label
        cmd_label = tk.Label(
            input_frame,
            text="Command:",
            font=('Segoe UI', 10, 'bold'),
            bg=bg_color,
            fg=fg_color
        )
        cmd_label.pack(side=tk.LEFT, padx=(0, 10))

        # Input entry
        self.input_entry = tk.Entry(
            input_frame,
            font=('Segoe UI', 11),
            bg=input_bg,
            fg=fg_color,
            insertbackground=fg_color,
            relief=tk.FLAT,
            bd=0
        )
        self.input_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, ipady=8, padx=(0, 10))
        self.input_entry.bind('<Return>', lambda e: self.send_command())
        self.input_entry.focus()

        # Add padding to entry
        entry_frame = tk.Frame(input_frame, bg=input_bg, bd=1, relief=tk.SOLID)
        self.input_entry.pack_forget()
        self.input_entry = tk.Entry(
            entry_frame,
            font=('Segoe UI', 11),
            bg=input_bg,
            fg=fg_color,
            insertbackground=fg_color,
            relief=tk.FLAT,
            bd=0
        )
        self.input_entry.pack(fill=tk.BOTH, expand=True, padx=8, ipady=8)
        self.input_entry.bind('<Return>', lambda e: self.send_command())
        entry_frame.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 10))
        self.input_entry.focus()

        # Send button
        self.send_btn = tk.Button(
            input_frame,
            text="Send ▶",
            command=self.send_command,
            bg=accent_color,
            fg=fg_color,
            font=('Segoe UI', 10, 'bold'),
            relief=tk.FLAT,
            cursor='hand2',
            padx=20,
            pady=10
        )
        self.send_btn.pack(side=tk.RIGHT)

    def print_message(self, message, tag=None):
        """Thread-safe message printing"""
        self.output_text.insert(tk.END, message, tag)
        self.output_text.see(tk.END)
        self.output_text.update_idletasks()

    def update_status(self):
        """Update status bar"""
        browser_status = "🟢 Browser: Running" if self.browser_started else "🔴 Browser: Not Started"
        vision_status = "ON" if self.vision_mode else "OFF"
        self.status_label.config(text=f"{browser_status} | Vision: {vision_status}")

    def show_help(self):
        """Show help dialog"""
        help_text = """AI Browser Automator - Command Guide

🌐 NAVIGATION
  • go to [url]
  • open [url]
  • go back / forward
  • refresh page

🖱️ INTERACTION
  • click [element]
  • type [text] in [element]
  • find [element]

👁️ AI VISION
  • vision mode on/off
  • what do you see?
  • analyze this page
  • extract text / read screen
  • understand this page

🎯 MULTI-STEP AUTOMATION
  • play [video] on youtube
  • search for [topic]
  • AI plans complete workflows!

📊 DATA EXTRACTION
  • extract all links
  • extract table data
  • extract images
  • get all page text

📑 MULTI-TAB
  • open [url] in new tab
  • switch to [tab]
  • close current tab
  • list all tabs

🎬 RECORDING
  • start recording
  • stop recording
  • replay sequence

📸 UTILITIES
  • take a screenshot
  • scroll up/down
  • get current url
  • get page title

Special: help, quit, exit"""

        # Create help window
        help_window = tk.Toplevel(self.root)
        help_window.title("Help - Commands")
        help_window.geometry("600x700")

        # Center help window
        help_window.transient(self.root)
        help_window.grab_set()

        text_widget = scrolledtext.ScrolledText(
            help_window,
            wrap=tk.WORD,
            font=('Consolas', 10),
            bg='#2d2d2d',
            fg='#ffffff',
            padx=15,
            pady=15
        )
        text_widget.pack(fill=tk.BOTH, expand=True)
        text_widget.insert(tk.END, help_text)
        text_widget.config(state=tk.DISABLED)

    def send_command(self):
        """Handle send button click"""
        command = self.input_entry.get().strip()
        if not command:
            return

        # Clear input
        self.input_entry.delete(0, tk.END)

        # Display command
        self.print_message(f"\n💬 You: {command}\n", 'warning')

        # Process in thread to avoid blocking UI
        thread = threading.Thread(target=self.process_command_thread, args=(command,))
        thread.daemon = True
        thread.start()

    def process_command_thread(self, command):
        """Process command in background thread"""
        try:
            # Handle quit
            if command.lower() in ['quit', 'exit', 'q']:
                self.message_queue.put(('print', 'Closing browser and exiting...\n', 'warning'))
                if self.browser_started:
                    self.automator.close_browser()
                self.root.after(500, self.root.destroy)
                return

            # Handle help
            if command.lower() == 'help':
                self.root.after(0, self.show_help)
                return

            # Handle vision mode toggle
            if 'vision mode on' in command.lower():
                self.vision_mode = True
                self.message_queue.put(
                    ('print', '👁️ Vision Mode ENABLED - AI will analyze screen before each action!\n', 'success'))
                self.message_queue.put(('status', None, None))
                return

            if 'vision mode off' in command.lower():
                self.vision_mode = False
                self.message_queue.put(('print', 'Vision Mode disabled - back to normal mode\n', 'warning'))
                self.message_queue.put(('status', None, None))
                return

            # Start browser if needed
            if not self.browser_started:
                self.message_queue.put(('print', '🔄 Starting browser...\n', 'info'))
                try:
                    self.automator.start_browser(headless=False)
                    self.browser_started = True
                    self.message_queue.put(('print', '✓ Browser started!\n', 'success'))
                    self.message_queue.put(('status', None, None))
                except Exception as e:
                    self.message_queue.put(('print', f'❌ Browser start failed: {str(e)}\n', 'error'))
                    return

            # Enhanced vision command detection
            vision_analysis_keywords = ['what do you see', 'analyze this', 'analyze the', 'describe what',
                                        'look at the', 'what is on']
            is_vision_analysis = any(keyword in command.lower() for keyword in vision_analysis_keywords)

            # OCR / Text extraction
            is_text_extraction = any(keyword in command.lower() for keyword in
                                     ['extract text', 'read screen', 'read text', 'what text', 'ocr'])

            # Page understanding
            is_page_understanding = any(keyword in command.lower() for keyword in
                                        ['understand page', 'understand this', 'what is this page', 'page context',
                                         'explain page'])

            # Element recognition
            is_element_recognition = any(
                keyword in command.lower() for keyword in ['recognize', 'identify element', 'smart find'])

            # Combined vision command check
            is_vision_command = is_vision_analysis or is_text_extraction or is_page_understanding or is_element_recognition

            # Handle vision commands
            if is_vision_command:
                self.handle_vision_command(command, is_text_extraction, is_page_understanding, is_element_recognition,
                                           is_vision_analysis)
                return

            # Detect if this is a complex multi-step command
            multi_step_keywords = ['play', 'search for', 'find and', 'book', 'order', 'buy', 'login to', 'sign up']
            is_multi_step = any(keyword in command.lower() for keyword in multi_step_keywords)

            # Multi-step planning and execution
            if is_multi_step:
                self.handle_multi_step_command(command)
                return

            # Normal single-step command processing
            self.message_queue.put(('print', '🤖 AI analyzing command...\n', 'ai'))

            current_url = self.automator.get_current_url() if self.browser_started else ""
            page_title = self.automator.get_page_title() if self.browser_started else ""

            action_obj = self.ai.interpret_command(command, current_url, page_title)

            if action_obj:
                self.message_queue.put(('print', f'📍 Action: {action_obj.action}\n', 'ai'))
                self.message_queue.put(('print', f'💭 Reasoning: {action_obj.reasoning}\n', 'ai'))

                exec_result = self.execute_action(action_obj.action, action_obj.parameters)
                self.message_queue.put(('print', f'✓ Result: {exec_result}\n', 'success'))
            else:
                # Command couldn't be interpreted - ask for clarification
                self.message_queue.put(('print', '🤔 I didn\'t quite understand that command...\n', 'warning'))
                self.handle_clarification(command)

        except Exception as e:
            self.message_queue.put(('print', f'❌ Error: {str(e)}\n', 'error'))

    def handle_vision_command(self, command, is_text_extraction, is_page_understanding, is_element_recognition,
                              is_vision_analysis):
        """Handle vision-related commands"""
        import os
        import time

        screenshot_path = None
        try:
            self.message_queue.put(('print', '📸 Capturing screen for AI analysis...\n', 'info'))
            screenshot_path = self.automator.capture_screen_for_analysis()

            if not screenshot_path:
                self.message_queue.put(('print', '❌ Failed to capture screen\n', 'error'))
                return

            # TEXT EXTRACTION / OCR
            if is_text_extraction:
                self.message_queue.put(('print', '📝 Extracting text from screen (OCR)...\n', 'info'))
                text_data = self.ai.extract_text_from_screen(screenshot_path)

                if "error" not in text_data:
                    self.message_queue.put(('print', f'\n📝 Extracted Text from Screen:\n', 'success'))
                    self.message_queue.put(('print', f'Page Title: {text_data.get("page_title", "N/A")}\n\n', None))
                    self.message_queue.put(
                        ('print', f'All Text:\n{text_data.get("all_text", "No text found")[:500]}...\n\n', None))
                    self.message_queue.put(
                        ('print', f'Buttons: {", ".join(text_data.get("buttons", [])[:10])}\n', None))
                    self.message_queue.put(('print', f'Links: {", ".join(text_data.get("links", [])[:10])}\n', None))
                else:
                    self.message_queue.put(('print', f'❌ Error extracting text: {text_data.get("error")}\n', 'error'))

            # PAGE UNDERSTANDING
            elif is_page_understanding:
                self.message_queue.put(('print', '🧠 Deep understanding of page context...\n', 'info'))
                context = self.ai.understand_page_context(screenshot_path)

                if "error" not in context:
                    self.message_queue.put(('print', f'\n🧠 Page Understanding:\n', 'success'))
                    self.message_queue.put(('print', f'Website: {context.get("website", "Unknown")}\n', None))
                    self.message_queue.put(('print', f'Page Type: {context.get("page_type", "Unknown")}\n', None))
                    self.message_queue.put(('print', f'Purpose: {context.get("purpose", "N/A")}\n\n', None))
                    self.message_queue.put(
                        ('print', f'Content Summary:\n{context.get("content_summary", "N/A")}\n\n', None))
                    self.message_queue.put(
                        ('print', f'Suggestions:\n{context.get("suggestions", "No suggestions")}\n', None))
                else:
                    self.message_queue.put(('print', f'❌ Error understanding page: {context.get("error")}\n', 'error'))

            # ELEMENT RECOGNITION
            elif is_element_recognition:
                what_to_recognize = command.lower()
                for keyword in ['recognize', 'identify element', 'smart find']:
                    what_to_recognize = what_to_recognize.replace(keyword, '').strip()

                self.message_queue.put(('print', '🔍 Smart element recognition...\n', 'info'))
                recognition = self.ai.smart_element_recognition(screenshot_path, what_to_recognize)

                if recognition.get('found'):
                    self.message_queue.put(('print', f'\n🔍 Element Recognition Results:\n', 'success'))
                    self.message_queue.put(('print', f'Found: ✓ Yes\n', None))
                    self.message_queue.put(('print', f'Type: {recognition.get("element_type", "unknown")}\n', None))
                    self.message_queue.put(('print', f'Visual: {recognition.get("visual_description", "N/A")}\n', None))
                    self.message_queue.put(('print', f'Position: {recognition.get("position", "unknown")}\n\n', None))
                else:
                    self.message_queue.put(
                        ('print', f'❌ Element not found: {recognition.get("error", "Unknown error")}\n', 'error'))

            # GENERAL VISION ANALYSIS
            else:
                self.message_queue.put(('print', '👁️ AI is analyzing what\'s on screen...\n', 'info'))
                analysis = self.ai.analyze_screen(screenshot_path, command)
                self.message_queue.put(('print', f'\n👁️ AI Vision Analysis:\n{analysis}\n', 'success'))

        except Exception as e:
            self.message_queue.put(('print', f'❌ Vision Error: {str(e)}\n', 'error'))
        finally:
            # Clean up temp file
            if screenshot_path and os.path.exists(screenshot_path):
                try:
                    os.remove(screenshot_path)
                except:
                    pass

    def handle_multi_step_command(self, command):
        """Handle multi-step command planning and execution"""
        import time

        try:
            current_url = self.automator.get_current_url() if self.browser_started else ""
            page_title = self.automator.get_page_title() if self.browser_started else ""

            self.message_queue.put(('print', '🧠 Planning multi-step sequence...\n', 'ai'))
            plan = self.ai.plan_multi_step_sequence(command, current_url, page_title)

            if "error" in plan:
                self.message_queue.put(('print', f'❌ Planning Error: {plan["error"]}\n', 'error'))
                return

            # Display the plan
            self.message_queue.put(('print', f'\n🎯 Goal: {plan.get("goal_understanding", command)}\n\n', 'success'))
            self.message_queue.put(('print', '📋 Execution Plan:\n', 'info'))
            for step in plan.get('steps', []):
                self.message_queue.put(
                    ('print', f'  {step["step_number"]}. {step["action"]}: {step["reasoning"]}\n', None))

            self.message_queue.put(
                ('print', f'\nExpected Outcome: {plan.get("expected_outcome", "Goal achieved")}\n\n', 'success'))

            # Execute each step
            steps = plan.get('steps', [])
            self.message_queue.put(('print', f'▶️ Executing {len(steps)} steps...\n\n', 'success'))

            for i, step in enumerate(steps, 1):
                self.message_queue.put(('print', f'Step {i}/{len(steps)}: {step["action"]}\n', 'info'))
                self.message_queue.put(('print', f'  → Reasoning: {step["reasoning"]}\n', 'ai'))

                try:
                    result = self.execute_action(step['action'], step.get('parameters', {}))
                    self.message_queue.put(('print', f'  ✓ Step {i} Complete: {result}\n\n', 'success'))
                    time.sleep(1)  # Small delay between steps
                except Exception as e:
                    self.message_queue.put(('print', f'  ✗ Step {i} Failed: {str(e)}\n', 'error'))
                    self.message_queue.put(('print', '  Continuing to next step...\n\n', 'warning'))

            self.message_queue.put(('print', f'🎉 All {len(steps)} steps completed!\n', 'success'))

        except Exception as e:
            self.message_queue.put(('print', f'❌ Multi-step Error: {str(e)}\n', 'error'))

    def handle_clarification(self, original_command):
        """Handle command clarification with chatbot"""
        try:
            current_url = self.automator.get_current_url() if self.browser_started else ""
            page_title = self.automator.get_page_title() if self.browser_started else ""

            self.message_queue.put(('print', '🤖 Chatbot analyzing...\n', 'ai'))
            clarification_data = self.ai.ask_clarification(original_command, current_url, page_title)

            if not clarification_data.get("is_ambiguous", False):
                self.message_queue.put(
                    ('print', '❌ Sorry, I couldn\'t understand that command. Please try rephrasing.\n', 'error'))
                return

            # Display why it's ambiguous
            self.message_queue.put(('print', '\n🤖 Chatbot: I need some clarification!\n\n', 'warning'))

            if clarification_data.get("ambiguity_reasons"):
                self.message_queue.put(('print', 'Why I\'m confused:\n', 'info'))
                for reason in clarification_data["ambiguity_reasons"]:
                    self.message_queue.put(('print', f'  • {reason}\n', None))
                self.message_queue.put(('print', '\n', None))

            # Show possible interpretations
            if clarification_data.get("possible_interpretations"):
                self.message_queue.put(('print', 'What I think you might mean:\n', 'info'))
                for i, interp in enumerate(clarification_data["possible_interpretations"], 1):
                    confidence = int(interp.get("confidence", 0) * 100)
                    self.message_queue.put(
                        ('print', f'  {i}. {interp["interpretation"]} (confidence: {confidence}%)\n', None))
                self.message_queue.put(('print', '\n', None))

            # Ask clarifying questions
            questions = clarification_data.get("clarifying_questions", [])
            if questions:
                self.message_queue.put(('print', 'Clarifying Questions:\n', 'warning'))
                for i, q_data in enumerate(questions, 1):
                    self.message_queue.put(('print', f'\n{i}. {q_data["question"]}\n', 'ai'))

                    if q_data.get("suggested_answers"):
                        self.message_queue.put(('print', 'Suggestions:\n', None))
                        for j, suggestion in enumerate(q_data["suggested_answers"], 1):
                            self.message_queue.put(('print', f'  {j}. {suggestion}\n', None))

                self.message_queue.put(('print', '\n💡 Please rephrase your command with more details!\n', 'success'))

        except Exception as e:
            self.message_queue.put(('print', f'❌ Clarification Error: {str(e)}\n', 'error'))

    def execute_action(self, action, parameters):
        """Execute browser action"""
        action_name = action.lower()

        action_map = {
            "navigate_to": lambda: self.automator.navigate_to(parameters.get("url", "")),
            "go_back": lambda: self.automator.go_back(),
            "go_forward": lambda: self.automator.go_forward(),
            "refresh": lambda: self.automator.refresh(),
            "get_current_url": lambda: self.automator.get_current_url(),
            "get_page_title": lambda: self.automator.get_page_title(),
            "click_element": lambda: self.automator.click_element(
                parameters.get("selector", ""),
                parameters.get("by_type", "css")
            ),
            "type_text": lambda: self.automator.type_text(
                parameters.get("selector", ""),
                parameters.get("text", ""),
                parameters.get("by_type", "css")
            ),
            "take_screenshot": lambda: self.automator.take_screenshot(
                parameters.get("filename", "screenshot.png")
            ),
            "scroll": lambda: self.automator.scroll(
                parameters.get("direction", "down"),
                parameters.get("amount", 500)
            ),
            "new_tab": lambda: self.automator.new_tab(
                parameters.get("name"),
                parameters.get("url")
            ),
            "switch_tab": lambda: self.automator.switch_tab(parameters.get("name", "")),
            "close_tab": lambda: self.automator.close_tab(parameters.get("name")),
            "list_tabs": lambda: self.automator.list_tabs(),
            "extract_links": lambda: self.automator.extract_links(parameters.get("contains")),
            "extract_all_text": lambda: self.automator.extract_all_text(),
            "wait_for_element": lambda: self.automator.wait_for_element(
                parameters.get("selector", ""),
                parameters.get("by_type", "css"),
                parameters.get("timeout", 10)
            ),
        }

        if action_name in action_map:
            return action_map[action_name]()
        else:
            return f"Unknown action: {action_name}"

    def process_queue(self):
        """Process message queue for thread-safe UI updates"""
        try:
            while True:
                msg_type, message, tag = self.message_queue.get_nowait()
                if msg_type == 'print':
                    self.print_message(message, tag)
                elif msg_type == 'status':
                    self.update_status()
        except queue.Empty:
            pass

        # Schedule next check
        self.root.after(100, self.process_queue)


def main():
    root = tk.Tk()
    app = BrowserAutomatorGUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()
