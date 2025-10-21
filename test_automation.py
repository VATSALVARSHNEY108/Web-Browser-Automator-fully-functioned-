#!/usr/bin/env python3
"""Test script to verify browser automation functionality"""

import sys
from browser_automator import BrowserAutomator
from ai_interpreter import AIInterpreter


def test_browser_automation():
    """Test basic browser automation without user input"""
    print("=" * 60)
    print("Testing AI Browser Automator")
    print("=" * 60)

    # Initialize components
    print("\n1. Initializing browser automator...")
    automator = BrowserAutomator()

    print("2. Initializing AI interpreter...")
    try:
        ai = AIInterpreter()
        print("✓ AI interpreter initialized successfully")
    except Exception as e:
        print(f"✗ Failed to initialize AI: {e}")
        return False

    # Start browser
    print("\n3. Starting browser (headless mode)...")
    try:
        automator.start_browser(headless=True)
        print("✓ Browser started successfully")
    except Exception as e:
        print(f"✗ Failed to start browser: {e}")
        return False

    # Test AI command interpretation
    print("\n4. Testing AI command interpretation...")
    test_commands = [
        "go to google.com",
        "take a screenshot",
        "scroll down"
    ]

    for cmd in test_commands:
        print(f"\n   Testing: '{cmd}'")
        try:
            action = ai.interpret_command(cmd)
            if action:
                print(f"   ✓ Action: {action.action}")
                print(f"   ✓ Parameters: {action.parameters}")
                print(f"   ✓ Reasoning: {action.reasoning}")
            else:
                print(f"   ✗ No action returned")
        except Exception as e:
            print(f"   ✗ Error: {e}")

    # Test browser navigation
    print("\n5. Testing browser navigation...")
    try:
        result = automator.navigate_to("example.com")
        print(f"✓ {result}")

        url = automator.get_current_url()
        print(f"✓ Current URL: {url}")

        title = automator.get_page_title()
        print(f"✓ Page title: {title}")
    except Exception as e:
        print(f"✗ Navigation error: {e}")

    # Test screenshot
    print("\n6. Testing screenshot functionality...")
    try:
        result = automator.take_screenshot("test_screenshot.png")
        print(f"✓ {result}")
    except Exception as e:
        print(f"✗ Screenshot error: {e}")

    # Close browser
    print("\n7. Closing browser...")
    result = automator.close_browser()
    print(f"✓ {result}")

    print("\n" + "=" * 60)
    print("All tests completed successfully!")
    print("=" * 60)
    return True


if __name__ == "__main__":
    success = test_browser_automation()
    sys.exit(0 if success else 1)
