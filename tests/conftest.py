"""
tests/conftest.py — Pytest Configuration and Fixture Injection

PURPOSE:
This file is automatically loaded by pytest before running any tests.
It's used to override default pytest fixtures and inject custom behavior.

WHAT IT DOES:
- Overrides the default 'page' fixture that Playwright provides
- Wraps the standard Page object with our HealablePage wrapper
- Enables auto-healing for ALL tests without changing individual test code

WHY THIS APPROACH:
- Transparent enablement: Tests don't need to know about healing
- Centralized configuration: One place to enable/disable healing
- Follows pytest best practices for fixture customization
- Makes healing opt-in/opt-out by simply editing this file

ASSIGNMENT RELEVANCE:
- Demonstrates how the healer integrates into existing test suites
- Shows that healing requires minimal changes to existing code
- Proves that the solution is non-invasive and production-friendly
"""

# Import pytest to access the @pytest.fixture decorator
import pytest

# Import the Page type from Playwright's sync API for type hints
# This is the standard Playwright Page object that tests normally use
from playwright.sync_api import Page

# Import our custom HealablePage wrapper that adds auto-healing capabilities
# This is the core component we built that intercepts failures and heals them
from playwright_healer import HealablePage


# Define a pytest fixture with the same name as Playwright's built-in 'page' fixture
# By using the same name, we OVERRIDE the default fixture
# pytest will now inject OUR HealablePage instead of the standard Page
@pytest.fixture
def page(page: Page):
    """
    Override the default Playwright 'page' fixture to inject auto-healing.
    
    HOW IT WORKS:
    1. pytest-playwright provides a 'page' fixture by default
    2. We receive that Page object as our parameter (also called 'page')
    3. We wrap it in HealablePage before returning it
    4. Tests receive the HealablePage but can use it exactly like a normal Page
    
    MAGIC MOMENT:
    The parameter 'page: Page' is the ORIGINAL Playwright page fixture.
    The return value is our HealablePage wrapper.
    pytest handles the substitution automatically.
    
    OPTIONAL CONFIGURATION:
    You could customize healing behavior here:
        return HealablePage(page, max_retries=5, retry_delay_ms=1000)
    
    WHAT TESTS SEE:
    Tests just do: def test_something(page):
    They don't know they're getting a HealablePage - it acts identically
    to a normal Page, except failures trigger healing attempts.
    
    ASSIGNMENT TIP:
    Explain that this demonstrates the "Wrapper Pattern" or "Proxy Pattern"
    - Transparent wrapping of an existing object
    - Adds behavior (healing) without changing the interface
    - Tests remain unchanged but gain new capabilities
    """
    
    # Wrap the standard Page object with our HealablePage healer
    # This is where the magic happens - from now on, all page interactions
    # will go through our healing logic if they fail
    return HealablePage(page)
    
    # ALTERNATIVE: To disable healing, just return the original page:
    # return page
    
    # ALTERNATIVE: To configure healing parameters:
    # return HealablePage(page, max_retries=5, retry_delay_ms=1000)
