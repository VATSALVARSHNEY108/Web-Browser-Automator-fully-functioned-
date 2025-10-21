#!/usr/bin/env python3
import os
from flask import Flask, render_template, request, jsonify
from flask_socketio import SocketIO, emit
import threading
from browser_automator import BrowserAutomator
from ai_interpreter import AIInterpreter

app = Flask(__name__)
app.config['SECRET_KEY'] = os.urandom(24)
socketio = SocketIO(app, cors_allowed_origins="*")

# Global instances
automator = None
ai = None
browser_started = False
vision_mode = False


@app.route('/')
def index():
    return render_template('index.html')


@socketio.on('connect')
def handle_connect(auth=None):
    global automator, ai
    try:
        if automator is None:
            automator = BrowserAutomator()
            ai = AIInterpreter()
        emit('message', {'type': 'success', 'text': 'Connected to AI Browser Automator! 🚀'})
        emit('message', {'type': 'info', 'text': 'Type your commands below or type "help" for assistance.'})
        emit('status', {'browser': browser_started, 'vision': vision_mode})
    except ValueError as e:
        emit('message', {'type': 'error', 'text': f'Initialization Error: {str(e)}'})
        emit('message', {'type': 'error', 'text': 'Please ensure GEMINI_API_KEY is configured in Replit Secrets.'})


@socketio.on('command')
def handle_command(data):
    global browser_started, vision_mode, automator, ai

    command = data.get('command', '').strip()
    if not command:
        return

    emit('message', {'type': 'user', 'text': f'💬 You: {command}'})

    try:
        # Handle quit
        if command.lower() in ['quit', 'exit', 'q']:
            emit('message', {'type': 'warning', 'text': 'To close the browser, close this tab.'})
            return

        # Handle help
        if command.lower() == 'help':
            help_text = '''Commands:
🌐 Navigation: go to [url], go back, refresh
🖱️ Click: click [element]
⌨️ Type: type [text] in [element]
👁️ Vision: vision mode on/off, what do you see?, analyze page
📊 Extract: extract all links, extract text
🎯 Multi-step: play [video] on youtube
📸 Utils: take screenshot, scroll up/down
Type any natural language command!'''
            emit('message', {'type': 'info', 'text': help_text})
            return

        # Handle vision mode toggle
        if 'vision mode on' in command.lower():
            vision_mode = True
            emit('message', {'type': 'success', 'text': '👁️ Vision Mode ENABLED'})
            emit('status', {'browser': browser_started, 'vision': vision_mode})
            return

        if 'vision mode off' in command.lower():
            vision_mode = False
            emit('message', {'type': 'warning', 'text': 'Vision Mode disabled'})
            emit('status', {'browser': browser_started, 'vision': vision_mode})
            return

        # Start browser if needed
        if not browser_started:
            emit('message', {'type': 'info', 'text': '🔄 Starting browser...'})
            try:
                automator.start_browser(headless=False)
                browser_started = True
                emit('message', {'type': 'success', 'text': '✓ Browser started!'})
                emit('status', {'browser': browser_started, 'vision': vision_mode})
            except Exception as e:
                emit('message', {'type': 'error', 'text': f'❌ Browser start failed: {str(e)}'})
                return

        # Detect if this is a complex multi-step command
        multi_step_keywords = ['play', 'search for', 'find and', 'book', 'order', 'buy', 'login to', 'sign up']
        is_multi_step = any(keyword in command.lower() for keyword in multi_step_keywords)

        # Process with AI
        emit('message', {'type': 'ai', 'text': '🤖 AI analyzing command...'})

        current_url = automator.get_current_url() if browser_started else ""
        page_title = automator.get_page_title() if browser_started else ""

        # Multi-step planning and execution
        if is_multi_step:
            emit('message', {'type': 'ai', 'text': '🧠 Creating multi-step plan...'})
            plan = ai.plan_multi_step_sequence(command, current_url, page_title)

            if "error" in plan:
                emit('message', {'type': 'error', 'text': f'Planning Error: {plan["error"]}'})
                return

            # Display the plan
            emit('message', {'type': 'info', 'text': f'🎯 Goal: {plan.get("goal_understanding", command)}'})
            emit('message', {'type': 'info', 'text': '\n📋 Execution Plan:'})
            for step in plan.get('steps', []):
                emit('message',
                     {'type': 'info', 'text': f'  {step["step_number"]}. {step["action"]}: {step["reasoning"]}'})
            emit('message',
                 {'type': 'success', 'text': f'\nExpected Outcome: {plan.get("expected_outcome", "Goal achieved")}'})

            # Execute each step
            steps = plan.get('steps', [])
            emit('message', {'type': 'success', 'text': f'\n▶️ Executing {len(steps)} steps...'})

            import time
            for i, step in enumerate(steps, 1):
                emit('message', {'type': 'info', 'text': f'\n[Step {i}/{len(steps)}] {step["action"]}'})
                emit('message', {'type': 'ai', 'text': f'  → {step["reasoning"]}'})

                try:
                    exec_result = execute_action(automator, step['action'], step.get('parameters', {}))
                    emit('message', {'type': 'success', 'text': f'  ✓ {exec_result}'})
                    time.sleep(1)  # Small delay between steps
                except Exception as e:
                    emit('message', {'type': 'error', 'text': f'  ✗ Step failed: {str(e)}'})
                    emit('message', {'type': 'warning', 'text': '  Continuing to next step...'})

            emit('message', {'type': 'success', 'text': f'\n🎉 All {len(steps)} steps completed!'})
            return

        # Single-step command
        result = ai.interpret_command(command, current_url, page_title)

        # Check for multi-step (legacy support)
        if hasattr(result, 'is_multi_step') and result.is_multi_step:
            emit('message', {'type': 'info', 'text': '📋 Multi-Step Plan:'})
            for i, step in enumerate(result.steps, 1):
                emit('message', {'type': 'info', 'text': f'  {i}. {step.get("description", "Unknown")}'})

            emit('message', {'type': 'success', 'text': '\n▶️ Executing steps...'})

            for i, step in enumerate(result.steps, 1):
                action = step.get('action', '')
                params = step.get('parameters', {})
                desc = step.get('description', '')

                emit('message', {'type': 'info', 'text': f'[Step {i}/{len(result.steps)}] {desc}'})

                exec_result = execute_action(automator, action, params)
                emit('message', {'type': 'success', 'text': f'  ✓ {exec_result}'})

            emit('message', {'type': 'success', 'text': '✅ All steps completed!'})
        else:
            action_obj = result
            emit('message', {'type': 'ai', 'text': f'📍 Action: {action_obj.action}'})
            emit('message', {'type': 'ai', 'text': f'💭 Reasoning: {action_obj.reasoning}'})

            exec_result = execute_action(automator, action_obj.action, action_obj.parameters)
            emit('message', {'type': 'success', 'text': f'✓ Result: {exec_result}'})

    except Exception as e:
        emit('message', {'type': 'error', 'text': f'❌ Error: {str(e)}'})


def execute_action(automator, action, parameters):
    """Execute browser action"""
    action_name = action.lower()

    action_map = {
        "navigate_to": lambda: automator.navigate_to(parameters.get("url", "")),
        "go_back": lambda: automator.go_back(),
        "go_forward": lambda: automator.go_forward(),
        "refresh": lambda: automator.refresh(),
        "get_current_url": lambda: automator.get_current_url(),
        "get_page_title": lambda: automator.get_page_title(),
        "click_element": lambda: automator.click_element(
            parameters.get("selector", ""),
            parameters.get("by_type", "css")
        ),
        "type_text": lambda: automator.type_text(
            parameters.get("selector", ""),
            parameters.get("text", ""),
            parameters.get("by_type", "css")
        ),
        "take_screenshot": lambda: automator.take_screenshot(
            parameters.get("filename", "screenshot.png")
        ),
        "scroll": lambda: automator.scroll(
            parameters.get("direction", "down"),
            parameters.get("amount", 500)
        ),
        "new_tab": lambda: automator.new_tab(
            parameters.get("name"),
            parameters.get("url")
        ),
        "switch_tab": lambda: automator.switch_tab(parameters.get("name", "")),
        "close_tab": lambda: automator.close_tab(parameters.get("name")),
        "list_tabs": lambda: automator.list_tabs(),
        "extract_links": lambda: automator.extract_links(parameters.get("contains")),
        "extract_all_text": lambda: automator.extract_all_text(),
    }

    if action_name in action_map:
        return action_map[action_name]()
    else:
        return f"Unknown action: {action_name}"


if __name__ == '__main__':
    socketio.run(app, host='0.0.0.0', port=5000, debug=False, allow_unsafe_werkzeug=True)
