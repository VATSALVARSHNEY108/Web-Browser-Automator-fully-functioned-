#!/usr/bin/env python3
import os
import sys
from rich.console import Console
from rich.panel import Panel
from rich.prompt import Prompt
from rich.table import Table
from rich import print as rprint
from browser_automator import BrowserAutomator
from ai_interpreter import AIInterpreter

console = Console()


class BrowserAutomatorCLI:
    def __init__(self):
        self.automator = BrowserAutomator()
        self.ai = AIInterpreter()
        self.browser_started = False
        self.vision_mode = False

    def display_welcome(self):
        """Display welcome message"""
        welcome_text = """
[bold cyan]✨ Advanced AI Browser Automator ✨[/bold cyan]
[yellow]Control your browser with natural language commands![/yellow]

[bold green]🚀 ADVANCED FEATURES:[/bold green]
  • Multi-tab management (open/switch/close tabs)
  • Session recording & playback (record and replay actions)
  • Data extraction (scrape tables, links, images)
  • Smart form auto-fill
  • Cookie management (save/load sessions)
  • Batch operations (repeat actions, bulk clicks)

[bold red]🤖 INTELLIGENT CHATBOT CLARIFICATION (NEWEST!):[/bold red]
  • AI asks questions when commands are unclear!
  • No more "command not understood" errors
  • Chatbot helps you get it right
  • Smart suggestions and interpretations

[bold magenta]🧠 INTELLIGENT MULTI-STEP AUTOMATION:[/bold magenta]
  • AI plans complete workflows automatically!
  • Just say your goal - AI does ALL the steps
  • Example: "play bb ki vines on youtube" - Done in one command!
  • AI understands, plans, and executes everything

[bold cyan]👁️ AI VISION & UNDERSTANDING:[/bold cyan]
  • AI can SEE and ANALYZE what's on screen!
  • OCR text extraction from images
  • Deep page understanding and context awareness
  • Smart element recognition with visual AI
  • Vision-guided automation

[bold green]🎯 Just Tell AI Your Goal (Multi-Step):[/bold green]
  • play bb ki vines on youtube
  • search for python tutorials on youtube
  • find and open the first result

[bold]Basic Commands:[/bold]
  • go to youtube.com
  • open github in new tab
  • extract all links
  • start recording

[bold cyan]🧠 Screen Understanding Commands:[/bold cyan]
  • extract text / read screen (OCR text extraction)
  • understand this page / what is this page
  • recognize [element] (smart element detection)
  • what do you see on screen?
  • analyze this page
  • find the login button
  • vision mode on/off

Special commands:
  • help - Show all commands
  • quit/exit - Exit program
        """
        console.print(Panel(welcome_text, title="Welcome", border_style="green"))

    def display_help(self):
        """Display help information"""
        table = Table(title="✨ Advanced AI Browser Automator Commands", show_header=True, header_style="bold magenta")
        table.add_column("Category", style="cyan", width=20)
        table.add_column("Examples", style="green", width=60)

        table.add_row("🌐 Navigation", "go to google.com\nopen youtube.com\ngo back\nrefresh page")
        table.add_row("🖱️ Clicking", "click the search button\nclick on login")
        table.add_row("⌨️ Typing", "type hello in search box\nfill in email with test@example.com")
        table.add_row("📸 Screenshots", "take a screenshot\nsave screenshot as test.png")

        table.add_row("📑 Multi-Tab", "open github in new tab\nswitch to youtube tab\nclose current tab\nlist all tabs")
        table.add_row("🎬 Recording", "start recording\nstop recording\nsave sequence to file.json\nreplay sequence")
        table.add_row("📊 Data Extract", "extract all links\nextract table data\nextract images\nget all page text")
        table.add_row("📝 Forms", "detect all forms\nfill form with data")
        table.add_row("🍪 Cookies", "save cookies\nload cookies\nclear all cookies")
        table.add_row("⏱️ Advanced Wait", "wait for login text\nwait for element to be visible\nwait for url change")
        table.add_row("🔄 Batch Ops", "repeat action 5 times\nclick all buttons\ncount elements")
        table.add_row("🔍 Inspection", "inspect element\nhighlight the button\nget element info")
        table.add_row("ℹ️ Information", "get current url\nget page title\nget action history")

        table.add_row("👁️ VISION", "what do you see?\nanalyze this page\nfind the login button\nvision mode on/off")
        table.add_row("📝 OCR TEXT", "extract text\nread screen\nread text from page")
        table.add_row("🧠 UNDERSTAND", "understand this page\nwhat is this page\nexplain page\npage context")
        table.add_row("🔍 RECOGNIZE", "recognize [button/element]\nidentify element [name]\nsmart find [element]")
        table.add_row("🧠 MULTI-STEP",
                      "play [video] on youtube\nsearch for [topic]\nfind and click [element]\nAI plans and executes ALL steps!")
        table.add_row("🤖 CHATBOT",
                      "If unclear, AI asks questions!\nGives suggestions\nHelps clarify commands\nNo more errors!")

        console.print(table)

        console.print("\n[bold green]💡 Pro Tips:[/bold green]")
        console.print("  • For complex tasks, just describe your goal - AI creates a complete plan!")
        console.print("  • If AI doesn't understand, it will ask clarifying questions!")

    def handle_clarification(self, original_command: str):
        """Handle command clarification with chatbot"""
        try:
            current_url = self.automator.get_current_url() if self.browser_started else ""
            page_title = self.automator.get_page_title() if self.browser_started else ""

            with console.status("[bold cyan]🤖 Chatbot analyzing..."):
                clarification_data = self.ai.ask_clarification(original_command, current_url, page_title)

            if not clarification_data.get("is_ambiguous", False):
                console.print("[red]Sorry, I couldn't understand that command at all. Please try rephrasing.[/red]")
                return

            # Display why it's ambiguous
            console.print("\n[bold yellow]🤖 Chatbot:[/bold yellow] I need some clarification!")

            if clarification_data.get("ambiguity_reasons"):
                console.print("\n[cyan]Why I'm confused:[/cyan]")
                for reason in clarification_data["ambiguity_reasons"]:
                    console.print(f"  • {reason}")

            # Show possible interpretations
            if clarification_data.get("possible_interpretations"):
                console.print("\n[cyan]What I think you might mean:[/cyan]")
                for i, interp in enumerate(clarification_data["possible_interpretations"], 1):
                    confidence = int(interp.get("confidence", 0) * 100)
                    console.print(f"  {i}. {interp['interpretation']} (confidence: {confidence}%)")

            # Ask clarifying questions
            questions = clarification_data.get("clarifying_questions", [])
            if questions:
                console.print("\n[bold cyan]Let me ask you:[/bold cyan]")
                for i, q_data in enumerate(questions, 1):
                    console.print(f"\n[yellow]Question {i}:[/yellow] {q_data['question']}")

                    if q_data.get("suggested_answers"):
                        console.print("[dim]Suggestions:[/dim]")
                        for j, suggestion in enumerate(q_data["suggested_answers"], 1):
                            console.print(f"  {j}. {suggestion}")

                # Get user response
                console.print("\n[bold green]Your answer:[/bold green]", end=" ")
                from prompt_toolkit import prompt
                user_answer = prompt("")

                if user_answer.strip():
                    # Re-interpret with clarification
                    console.print("\n[cyan]🤖 Got it! Let me try again with that info...[/cyan]")

                    with console.status("[bold green]Re-analyzing with clarification..."):
                        action_obj = self.ai.interpret_with_clarification(
                            original_command,
                            user_answer,
                            current_url,
                            page_title
                        )

                    if action_obj:
                        console.print(f"\n[cyan]→ Action:[/cyan] {action_obj.action}")
                        console.print(f"[cyan]→ Reasoning:[/cyan] {action_obj.reasoning}")

                        # Ask for confirmation
                        console.print("\n[yellow]Does this look right? (yes/no):[/yellow]", end=" ")
                        confirm = prompt("").strip().lower()

                        if confirm in ['yes', 'y', 'yeah', 'sure', 'ok']:
                            with console.status("[bold green]Executing action..."):
                                result = self.execute_action(action_obj.action, action_obj.parameters)
                            console.print(f"[green]✓ Result:[/green] {result}")
                        else:
                            console.print("[yellow]Okay, please try rephrasing your command.[/yellow]")
                    else:
                        console.print("[red]Still couldn't understand. Please try rephrasing differently.[/red]")

        except Exception as e:
            console.print(f"[red]Chatbot Error:[/red] {str(e)}")

    def execute_action(self, action, parameters):
        """Execute a browser action"""
        action_name = action.lower()

        action_map = {
            # Basic Navigation
            "navigate_to": lambda: self.automator.navigate_to(parameters.get("url", "")),
            "go_back": lambda: self.automator.go_back(),
            "go_forward": lambda: self.automator.go_forward(),
            "refresh": lambda: self.automator.refresh(),
            "get_current_url": lambda: self.automator.get_current_url(),
            "get_page_title": lambda: self.automator.get_page_title(),

            # Element Interaction
            "click_element": lambda: self.automator.click_element(
                parameters.get("selector", ""),
                parameters.get("by_type", "css")
            ),
            "type_text": lambda: self.automator.type_text(
                parameters.get("selector", ""),
                parameters.get("text", ""),
                parameters.get("by_type", "css")
            ),
            "get_text": lambda: self.automator.get_text(
                parameters.get("selector", ""),
                parameters.get("by_type", "css")
            ),
            "find_elements_by_text": lambda: self.automator.find_elements_by_text(
                parameters.get("text", "")
            ),
            "highlight_element": lambda: self.automator.highlight_element(
                parameters.get("selector", ""),
                parameters.get("by_type", "css"),
                parameters.get("duration", 2)
            ),
            "inspect_element": lambda: self.automator.inspect_element(
                parameters.get("selector", ""),
                parameters.get("by_type", "css")
            ),
            "get_element_count": lambda: self.automator.get_element_count(
                parameters.get("selector", ""),
                parameters.get("by_type", "css")
            ),

            # Multi-Tab Management
            "new_tab": lambda: self.automator.new_tab(
                parameters.get("name"),
                parameters.get("url")
            ),
            "switch_tab": lambda: self.automator.switch_tab(parameters.get("name", "")),
            "close_tab": lambda: self.automator.close_tab(parameters.get("name")),
            "list_tabs": lambda: self.automator.list_tabs(),

            # Session Recording
            "start_recording": lambda: self.automator.start_recording(),
            "stop_recording": lambda: self.automator.stop_recording(),
            "save_sequence": lambda: self.automator.save_sequence(
                parameters.get("filename", "sequence.json")
            ),
            "load_sequence": lambda: self.automator.load_sequence(
                parameters.get("filename", "sequence.json")
            ),
            "replay_sequence": lambda: self.automator.replay_sequence(
                parameters.get("speed", 1.0)
            ),

            # Data Extraction
            "extract_table": lambda: self.automator.extract_table(
                parameters.get("selector", "table")
            ),
            "extract_links": lambda: self.automator.extract_links(
                parameters.get("contains")
            ),
            "extract_images": lambda: self.automator.extract_images(),
            "extract_all_text": lambda: self.automator.extract_all_text(),

            # Cookie & Session Management
            "save_cookies": lambda: self.automator.save_cookies(
                parameters.get("filename", "cookies.pkl")
            ),
            "load_cookies": lambda: self.automator.load_cookies(
                parameters.get("filename", "cookies.pkl")
            ),
            "clear_cookies": lambda: self.automator.clear_cookies(),

            # Form Handling
            "detect_form": lambda: self.automator.detect_form(),
            "fill_form": lambda: self.automator.fill_form(
                parameters.get("form_data", {})
            ),

            # Advanced Waiting
            "wait_for_element": lambda: self.automator.wait_for_element(
                parameters.get("selector", ""),
                parameters.get("by_type", "css"),
                parameters.get("timeout", 10)
            ),
            "wait_for_text": lambda: self.automator.wait_for_text(
                parameters.get("text", ""),
                parameters.get("timeout", 10)
            ),
            "wait_for_url_change": lambda: self.automator.wait_for_url_change(
                parameters.get("timeout", 10)
            ),
            "wait_for_element_state": lambda: self.automator.wait_for_element_state(
                parameters.get("selector", ""),
                parameters.get("state", "visible"),
                parameters.get("timeout", 10)
            ),

            # Batch Operations
            "repeat_action": lambda: self.automator.repeat_action(
                parameters.get("action", ""),
                parameters.get("params", {}),
                parameters.get("count", 1)
            ),
            "batch_click": lambda: self.automator.batch_click(
                parameters.get("selector", ""),
                parameters.get("by_type", "css"),
                parameters.get("max_clicks", 10)
            ),

            # Other
            "take_screenshot": lambda: self.automator.take_screenshot(
                parameters.get("filename", "screenshot.png")
            ),
            "scroll": lambda: self.automator.scroll(
                parameters.get("direction", "down"),
                parameters.get("amount", 500)
            ),
            "execute_javascript": lambda: self.automator.execute_javascript(
                parameters.get("script", "")
            ),
            "get_history": lambda: self.automator.get_history(
                parameters.get("limit", 10)
            ),
        }

        if action_name in action_map:
            return action_map[action_name]()
        else:
            return f"Unknown action: {action_name}"

    def process_command(self, command):
        """Process a user command"""
        command = command.strip()

        if not command:
            return

        if command.lower() in ['quit', 'exit', 'q']:
            console.print("[yellow]Closing browser and exiting...[/yellow]")
            self.automator.close_browser()
            sys.exit(0)

        if command.lower() == 'help':
            self.display_help()
            return

        # Handle vision mode toggle
        if 'vision mode on' in command.lower() or 'enable vision' in command.lower():
            self.vision_mode = True
            console.print("[magenta]👁️ Vision Mode ENABLED - AI will analyze screen before each action![/magenta]")
            return

        if 'vision mode off' in command.lower() or 'disable vision' in command.lower():
            self.vision_mode = False
            console.print("[yellow]Vision Mode disabled - back to normal mode[/yellow]")
            return

        if not self.browser_started:
            console.print("[yellow]Starting browser...[/yellow]")
            try:
                self.automator.start_browser(headless=False)
                self.browser_started = True
                console.print("[green]✓ Browser started successfully![/green]")
            except Exception as e:
                console.print(f"[red]Failed to start browser in normal mode: {str(e)}[/red]")
                console.print("[yellow]Attempting headless mode...[/yellow]")
                try:
                    self.automator.start_browser(headless=True)
                    self.browser_started = True
                    console.print("[green]✓ Browser started in headless mode![/green]")
                except Exception as e2:
                    console.print(f"[red]Failed to start browser: {str(e2)}[/red]")
                    console.print("[yellow]Please ensure Chrome is installed on your system.[/yellow]")
                    return

        # Enhanced vision command detection
        vision_analysis_keywords = ['what do you see', 'analyze this', 'analyze the', 'describe what', 'look at the',
                                    'what is on']
        is_vision_analysis = any(keyword in command.lower() for keyword in vision_analysis_keywords)

        # OCR / Text extraction
        is_text_extraction = any(
            keyword in command.lower() for keyword in ['extract text', 'read screen', 'read text', 'what text', 'ocr'])

        # Page understanding
        is_page_understanding = any(keyword in command.lower() for keyword in
                                    ['understand page', 'understand this', 'what is this page', 'page context',
                                     'explain page'])

        # Element recognition
        is_element_recognition = any(
            keyword in command.lower() for keyword in ['recognize', 'identify element', 'smart find'])

        # Only treat "find" as vision if it's asking to LOCATE something visually
        is_vision_find = ('find the' in command.lower() or 'find a' in command.lower()) and (
                    'button' in command.lower() or 'input' in command.lower() or 'field' in command.lower() or 'link' in command.lower() or 'icon' in command.lower())

        # Combined vision command check
        is_vision_command = is_vision_analysis or is_text_extraction or is_page_understanding or is_element_recognition

        if is_vision_command or is_vision_find:
            screenshot_path = None
            try:
                with console.status("[bold magenta]📸 Capturing screen for AI analysis..."):
                    screenshot_path = self.automator.capture_screen_for_analysis()

                if not screenshot_path:
                    console.print("[red]Failed to capture screen[/red]")
                    return

                # TEXT EXTRACTION / OCR
                if is_text_extraction:
                    with console.status("[bold magenta]📝 Extracting text from screen (OCR)..."):
                        text_data = self.ai.extract_text_from_screen(screenshot_path)

                    if "error" not in text_data:
                        console.print(Panel(f"""[bold cyan]📝 Extracted Text from Screen:[/bold cyan]

[yellow]Page Title:[/yellow] {text_data.get('page_title', 'N/A')}

[yellow]All Text:[/yellow]
{text_data.get('all_text', 'No text found')[:500]}...

[yellow]Buttons:[/yellow] {', '.join(text_data.get('buttons', [])[:10])}
[yellow]Links:[/yellow] {', '.join(text_data.get('links', [])[:10])}
[yellow]Form Fields:[/yellow] {', '.join(text_data.get('form_fields', [])[:10])}
[yellow]Headings:[/yellow] {', '.join(text_data.get('headings', [])[:10])}""",
                                            title="📝 OCR Text Extraction", border_style="cyan"))
                    else:
                        console.print(f"[red]Error extracting text: {text_data.get('error')}[/red]")

                # PAGE UNDERSTANDING
                elif is_page_understanding:
                    with console.status("[bold magenta]🧠 Deep understanding of page context..."):
                        context = self.ai.understand_page_context(screenshot_path)

                    if "error" not in context:
                        interactive = context.get('interactive_elements', {})
                        console.print(Panel(f"""[bold cyan]🧠 Page Understanding:[/bold cyan]

[yellow]Website:[/yellow] {context.get('website', 'Unknown')}
[yellow]Page Type:[/yellow] {context.get('page_type', 'Unknown')}
[yellow]Purpose:[/yellow] {context.get('purpose', 'N/A')}

[bold green]Content Summary:[/bold green]
{context.get('content_summary', 'N/A')}

[bold green]Current State:[/bold green]
{context.get('current_state', 'N/A')}

[yellow]Available Actions:[/yellow]
{chr(10).join(['  • ' + action for action in context.get('available_actions', [])[:8]])}

[yellow]Interactive Elements:[/yellow]
  Buttons: {', '.join(interactive.get('buttons', [])[:5])}
  Inputs: {', '.join(interactive.get('input_fields', [])[:5])}
  Links: {', '.join(interactive.get('links', [])[:5])}

[bold magenta]💡 Suggestions:[/bold magenta]
{context.get('suggestions', 'No suggestions')}""",
                                            title="🧠 Deep Page Analysis", border_style="magenta"))
                    else:
                        console.print(f"[red]Error understanding page: {context.get('error')}[/red]")

                # ELEMENT RECOGNITION
                elif is_element_recognition:
                    what_to_recognize = command.lower()
                    for keyword in ['recognize', 'identify element', 'smart find']:
                        what_to_recognize = what_to_recognize.replace(keyword, '').strip()

                    with console.status("[bold magenta]🔍 Smart element recognition..."):
                        recognition = self.ai.smart_element_recognition(screenshot_path, what_to_recognize)

                    if recognition.get('found'):
                        ident = recognition.get('identification_methods', {})
                        console.print(Panel(f"""[bold cyan]🔍 Element Recognition Results:[/bold cyan]

[yellow]Found:[/yellow] ✓ Yes
[yellow]Type:[/yellow] {recognition.get('element_type', 'unknown')}
[yellow]Visual:[/yellow] {recognition.get('visual_description', 'N/A')}
[yellow]Text:[/yellow] {recognition.get('text_content', 'N/A')}
[yellow]Position:[/yellow] {recognition.get('position', 'unknown')}
[yellow]Coordinates:[/yellow] {recognition.get('coordinates', 'N/A')}

[bold green]How to Find It:[/bold green]
  By Text: {ident.get('by_text', 'N/A')}
  CSS Selector: {ident.get('by_selector', 'N/A')}
  XPath: {ident.get('by_xpath', 'N/A')}

[yellow]Interaction:[/yellow] {recognition.get('interaction_type', 'unknown')}
[yellow]Confidence:[/yellow] {recognition.get('confidence', 0):.0%}

[bold green]Context:[/bold green]
{recognition.get('context', 'No context')}""",
                                            title="🔍 Smart Element Recognition", border_style="green"))
                    else:
                        console.print(f"[red]Element not found: {recognition.get('error', 'Unknown error')}[/red]")

                # VISION FIND
                elif is_vision_find:
                    # Extract what to find
                    what_to_find = command.lower().replace('find', '').replace('the', '').strip()

                    with console.status("[bold magenta]👁️ AI is looking for elements on screen..."):
                        result = self.ai.find_element_by_vision(screenshot_path, what_to_find)

                    console.print(Panel(f"""[bold cyan]Vision Search Results:[/bold cyan]

[yellow]Element Type:[/yellow] {result.get('element_type', 'unknown')}
[yellow]Found:[/yellow] {result.get('found', False)}
[yellow]Text:[/yellow] {result.get('text', 'N/A')}
[yellow]Location:[/yellow] {result.get('location', 'unknown')}
[yellow]Selectors:[/yellow] {', '.join(result.get('selector_suggestions', []))}

[green]Reasoning:[/green] {result.get('reasoning', 'No details')}""",
                                        title="🔍 Visual Element Search", border_style="magenta"))

                # GENERAL VISION ANALYSIS
                else:
                    # General screen analysis
                    with console.status("[bold magenta]👁️ AI is analyzing what's on screen..."):
                        analysis = self.ai.analyze_screen(screenshot_path, command)

                    console.print(Panel(f"[bold green]{analysis}[/bold green]",
                                        title="👁️ AI Vision Analysis", border_style="magenta"))

            except Exception as e:
                console.print(f"[red]Vision Error:[/red] {str(e)}")
            finally:
                # Always clean up temp file
                import os
                if screenshot_path and os.path.exists(screenshot_path):
                    try:
                        os.remove(screenshot_path)
                    except:
                        pass

            return

        # Vision-guided mode: analyze screen before normal actions
        if self.vision_mode:
            screenshot_path = None
            try:
                with console.status("[bold magenta]👁️ Vision Mode: Analyzing screen..."):
                    screenshot_path = self.automator.capture_screen_for_analysis()
                    if screenshot_path:
                        vision_result = self.ai.vision_guided_action(screenshot_path, command)

                        console.print(
                            f"[magenta]👁️ AI sees:[/magenta] {vision_result.get('screen_analysis', 'analyzing...')}")
                        console.print(
                            f"[magenta]→ Suggested Action:[/magenta] {vision_result.get('action', 'unknown')}")
                        console.print(f"[magenta]→ Confidence:[/magenta] {vision_result.get('confidence', 0):.0%}")

                        # Use vision-guided action if available
                        if vision_result.get('action') and vision_result.get('action') != 'unknown':
                            with console.status("[bold green]Executing vision-guided action..."):
                                result = self.execute_action(vision_result['action'],
                                                             vision_result.get('parameters', {}))
                            console.print(f"[green]✓ Result:[/green] {result}")
                            return

            except Exception as e:
                console.print(f"[yellow]Vision mode error (falling back to normal): {str(e)}[/yellow]")
            finally:
                # Always clean up screenshot
                import os
                if screenshot_path and os.path.exists(screenshot_path):
                    try:
                        os.remove(screenshot_path)
                    except:
                        pass

        # Detect if this is a complex multi-step command
        multi_step_keywords = ['play', 'search for', 'find and', 'book', 'order', 'buy', 'login to', 'sign up']
        is_multi_step = any(keyword in command.lower() for keyword in multi_step_keywords)

        # Multi-step planning and execution
        if is_multi_step:
            try:
                current_url = self.automator.get_current_url() if self.browser_started else ""
                page_title = self.automator.get_page_title() if self.browser_started else ""

                with console.status("[bold magenta]🧠 Planning multi-step sequence..."):
                    plan = self.ai.plan_multi_step_sequence(command, current_url, page_title)

                if "error" in plan:
                    console.print(f"[red]Planning Error:[/red] {plan['error']}")
                    return

                # Display the plan
                console.print(Panel(f"""[bold cyan]🎯 Goal:[/bold cyan] {plan.get('goal_understanding', command)}

[bold yellow]📋 Execution Plan:[/bold yellow]
{chr(10).join([f"  {step['step_number']}. {step['action']}: {step['reasoning']}" for step in plan.get('steps', [])])}

[bold green]Expected Outcome:[/bold green] {plan.get('expected_outcome', 'Goal achieved')}""",
                                    title="🧠 Multi-Step Plan", border_style="cyan"))

                # Execute each step
                steps = plan.get('steps', [])
                for i, step in enumerate(steps, 1):
                    console.print(f"\n[bold magenta]Step {i}/{len(steps)}:[/bold magenta] {step['action']}")
                    console.print(f"[cyan]→ Reasoning:[/cyan] {step['reasoning']}")

                    try:
                        with console.status(f"[bold green]Executing step {i}..."):
                            result = self.execute_action(step['action'], step.get('parameters', {}))

                        console.print(f"[green]✓ Step {i} Complete:[/green] {result}")

                        # Small delay between steps
                        import time
                        time.sleep(1)

                    except Exception as e:
                        console.print(f"[red]✗ Step {i} Failed:[/red] {str(e)}")
                        console.print("[yellow]Continuing to next step...[/yellow]")

                console.print(f"\n[bold green]🎉 All {len(steps)} steps completed![/bold green]")

            except Exception as e:
                console.print(f"[red]Multi-step Error:[/red] {str(e)}")

        # Normal single-step command processing
        else:
            try:
                with console.status("[bold green]Analyzing command with AI..."):
                    current_url = self.automator.get_current_url() if self.browser_started else ""
                    page_title = self.automator.get_page_title() if self.browser_started else ""

                    action_obj = self.ai.interpret_command(command, current_url, page_title)

                if action_obj:
                    console.print(f"[cyan]→ Action:[/cyan] {action_obj.action}")
                    console.print(f"[cyan]→ Reasoning:[/cyan] {action_obj.reasoning}")

                    with console.status("[bold green]Executing action..."):
                        result = self.execute_action(action_obj.action, action_obj.parameters)

                    console.print(f"[green]✓ Result:[/green] {result}")
                else:
                    # Command couldn't be interpreted - ask for clarification
                    console.print("[yellow]🤔 I didn't quite understand that command...[/yellow]")
                    self.handle_clarification(command)

            except Exception as e:
                console.print(f"[red]Error:[/red] {str(e)}")

    def run(self):
        """Main run loop"""
        self.display_welcome()

        try:
            while True:
                command = Prompt.ask("\n[bold blue]Enter command[/bold blue]")
                self.process_command(command)

        except KeyboardInterrupt:
            console.print("\n[yellow]Interrupted by user. Closing browser...[/yellow]")
            self.automator.close_browser()
            sys.exit(0)
        except Exception as e:
            console.print(f"[red]Fatal error:[/red] {str(e)}")
            self.automator.close_browser()
            sys.exit(1)


if __name__ == "__main__":
    cli = BrowserAutomatorCLI()
    cli.run()
