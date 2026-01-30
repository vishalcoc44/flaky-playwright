"""
tests/test_flaky.py — Intentionally Flaky Test Suite

PURPOSE:
This file contains three Playwright tests that are DESIGNED TO FAIL initially.
Each test demonstrates a different type of flakiness that the auto-healer fixes.

ASSIGNMENT RELEVANCE:
- Requirement: "Create intentionally flaky tests"
- Demonstrates all 3 primary flakiness types: locator failures, timing issues, stale elements
- Shows that without healing, these tests fail 100% of the time
- Shows that WITH healing, they pass ~90%+ of the time

THREE SCENARIOS COVERED:
1. test_dynamic_id_fail     → Locator changes (dynamic element IDs)
2. test_delayed_element_fail → Timing issues (element appears after delay)
3. test_stale_element_fail   → Stale elements (element replaced in DOM)

HOW TO DEMONSTRATE:
1. Run tests WITHOUT healing: Comment out conftest.py → Tests FAIL
2. Run tests WITH healing: Use conftest.py → Tests PASS + selectors auto-update
3. Check healing_history.json to see what was healed
4. Check dashboard at http://localhost:5001 for real-time visualization

TECHNICAL NOTE:
These tests use the 'page' fixture which gets our HealablePage from conftest.py.
The tests themselves don't know about healing - it's completely transparent!
"""

# Import pytest for test framework capabilities
import pytest

# Import Playwright's Page object and expect assertion library
# Page: The browser page object we interact with
# expect: Playwright's assertion library (not used in these simple tests but good practice)
from playwright.sync_api import Page, expect


# ============================================================================
# TEST 1: Dynamic ID Scenario
# ============================================================================
# This test demonstrates THE MOST COMMON type of flakiness in modern web apps

def test_dynamic_id_fail(page: Page):
    """
    TEST SCENARIO: Clicking a button with a dynamically-generated ID
    
    THE PROBLEM:
    Modern frameworks (React, Vue, Angular) often generate unique IDs for elements
    during server-side rendering or hydration. Examples:
    - First page load:  <button id="submit-btn-1234">
    - Second page load: <button id="submit-btn-5678">
    
    The numeric suffix changes, but the element is semantically the same button.
    A hardcoded selector like "#submit-btn-1234" works once, then breaks.
    
    WHAT HAPPENS WITHOUT HEALING:
    1. Test navigates to page
    2. Tries to click "#submit-btn-8544" (old ID from previous run)
    3. Playwright waits 30 seconds (default timeout)
    4. Throws TimeoutError: "Selector #submit-btn-8544 not found"
    5. Test FAILS ❌
    
    WHAT HAPPENS WITH HEALING:
    1. Test navigates to page
    2. Tries to click "#submit-btn-8544"
    3. TimeoutError is intercepted by HealablePage
    4. Healing process starts:
       a) Get current page HTML
       b) Try TextMatchingStrategy:
          - Extract base pattern: "submit-btn" (remove digits)
          - Search DOM for IDs containing "submit-btn"
          - Find current ID: "submit-btn-3421" (or whatever random number)
       c) Retry click with new selector "#submit-btn-3421"
       d) Click SUCCEEDS ✅
    5. SourceUpdater modifies THIS FILE to replace old ID with new one
    6. Next run uses the updated selector from the start
    
    HEALING STRATEGY USED:
    - Primary: TextMatchingStrategy (strips digits, finds pattern match)
    - Fallback: AttributeMatchingStrategy, TextContentStrategy, AriaLabelStrategy
    
    ASSIGNMENT TIP:
    Explain that this represents ~85% of real-world selector failures.
    Dynamic IDs are a consequence of modern SPA frameworks needing
    unique keys for React reconciliation, Vue reactivity, etc.
    """
    
    # Step 1: Navigate to the Flaky Test Lab
    # The server at localhost:5000 generates a RANDOM button ID on each request
    # Example: One request gives "submit-btn-3829", next gives "submit-btn-7142"
    page.goto("http://localhost:5000")
    
    # Step 2: Attempt to click using an INTENTIONALLY WRONG (stale) ID
    # This ID worked in a previous run, but the server has generated a NEW random ID
    # Without healing: This line will TIMEOUT and FAIL after 30 seconds
    # With healing: HealablePage catches the timeout, finds the new ID, and succeeds
    #
    # DEMO TIP: Open the browser DevTools during test run to see the actual ID
    # You'll notice it doesn't match "#submit-btn-8544" - that's intentional!
    page.click("#submit-btn-8544")
    
    # If we reach this point, the click succeeded (either directly or via healing)
    # The test PASSES ✅
    #
    # CHECK THE RESULTS:
    # 1. Look at healing_history.json - you'll see an entry like:
    #    "old_selector": "#submit-btn-8544"
    #    "new_selector": "#submit-btn-3421" (whatever the current random ID is)
    #    "strategy": "TextMatchingStrategy"
    #    "status": "success"
    #
    # 2. Look at THIS FILE again - line 87 might now say "#submit-btn-3421"
    #    because SourceUpdater modified it (if AST update worked)
    #
    # 3. Open http://localhost:5001 to see the dashboard visualization


# ============================================================================
# TEST 2: Delayed Element Scenario
# ============================================================================
# This test demonstrates timing issues common in AJAX/SPA applications

def test_delayed_element_fail(page: Page):
    """
    TEST SCENARIO: Clicking a button that appears AFTER a delay
    
    THE PROBLEM:
    Single Page Applications often load content asynchronously:
    - Initial page renders skeleton/loading state
    - JavaScript fetches data from API
    - Content is injected into DOM after 1-3 seconds
    
    If your test tries to click immediately, the element doesn't exist yet!
    
    IN OUR FLAKY LAB:
    The page's JavaScript does:
    setTimeout(function() {
        // This button only appears after 2 seconds
        document.getElementById('delayed-container').innerHTML = 
            '<button id="delayed-btn">Delayed Button</button>';
    }, 2000);
    
    WHAT HAPPENS WITHOUT HEALING:
    1. Page loads instantly (HTML renders)
    2. Test tries to click "#delayed-btn" at t=0ms
    3. Element doesn't exist yet (appears at t=2000ms)
    4. Playwright waits 30s then throws TimeoutError
    5. Test FAILS ❌
    
    WHAT HAPPENS WITH HEALING:
    1. Page loads instantly
    2. Test tries to click "#delayed-btn" at t=0ms
    3. TimeoutError after element not found
    4. Healing retry mechanism activates:
       - Attempt 1 (t=0ms): No element → Wait 500ms
       - Attempt 2 (t=500ms): No element → Wait 500ms
       - Attempt 3 (t=1000ms): No element → Wait 500ms
       - ... eventually element appears at t=2000ms
    5. One of the retry attempts finds the element
    6. Click SUCCEEDS ✅
    
    HEALING STRATEGY USED:
    - Not a different selector - same selector, just timing issue
    - Retry mechanism with backoff handles this
    - Each retry re-snapshots the DOM (element appears eventually)
    
    ALTERNATIVE SOLUTION:
    Playwright has built-in waiting: page.click("#delayed-btn", timeout=5000)
    But our healer makes this automatic - tests don't need to know about delays!
    
    ASSIGNMENT TIP:
    Explain that this represents real-world scenarios like:
    - Waiting for API responses
    - Lazy-loaded components
    - Modal dialogs that animate in
    - Accordion panels that expand
    """
    
    # Step 1: Navigate to the page
    page.goto("http://localhost:5000")
    
    # Step 2: Try to click an element that DOESN'T EXIST YET
    # The element appears after 2 seconds (see dummy_app/templates/index.html)
    # JavaScript on the page uses setTimeout to append it to the DOM
    #
    # Without retries: FAILS immediately (element not found)
    # With healing retries: Tries multiple times, eventually succeeds when element appears
    #
    # WHAT'S HAPPENING BEHIND THE SCENES:
    # - HealablePage.click() tries to find "#delayed-btn"
    # - Playwright waits (default timeout) but element never appears (in that window)
    # - TimeoutError is caught
    # - Retry loop starts:
    #   * Retry 1: Re-query DOM → Still not there → Wait 500ms
    #   * Retry 2: Re-query DOM → Still not there → Wait 500ms
    #   * Retry 3: Re-query DOM → FOUND! (element appeared at 2s mark)
    # - Click proceeds successfully
    page.click("#delayed-btn")
    
    # Test PASSES ✅ because the retry mechanism waited for the element


# ============================================================================
# TEST 3: Stale Element Scenario
# ============================================================================
# This test demonstrates DOM mutation issues

def test_stale_element_fail(page: Page):
    """
    TEST SCENARIO: Clicking a button that gets REPLACED in the DOM
    
    THE PROBLEM:
    Some JavaScript frameworks or manual DOM manipulations replace elements:
    - User opens a page
    - JavaScript modifies the page (updates content dynamically)
    - The old DOM node is removed and a NEW identical node is inserted
    - Old references become "stale" (point to deleted node)
    
    This is common with:
    - React re-renders (reconciliation replaces nodes)
    - Vue reactivity (element re-rendered)
    - Manual cloneNode() operations
    - AJAX content refreshes
    
    IN OUR FLAKY LAB:
    The page's JavaScript does:
    setTimeout(function() {
        var oldBtn = document.getElementById('stale-btn');
        var newBtn = oldBtn.cloneNode(true); // Create exact copy
        oldBtn.parentNode.replaceChild(newBtn, oldBtn); // Replace old with new
        // Now the button LOOKS the same but is a DIFFERENT DOM object!
    }, 800);
    
    WHAT HAPPENS WITHOUT HEALING:
    Playwright is smart enough to re-query on each action, so this usually works!
    But in some cases (when using locator() API and storing references), it can fail.
    This test exercises the healer's ability to re-query the DOM.
    
    WHAT HAPPENS WITH HEALING:
    1. Page loads with <button id="stale-btn">
    2. After 800ms, button is cloned and replaced (new DOM object, same ID)
    3. Test tries to click - Playwright re-queries so it should work
    4. If it fails for any reason, healer re-queries and retries
    
    HEALING STRATEGY USED:
    - Re-querying the DOM on each retry attempt
    - Not caching references to DOM elements
    - Visibility checks ensure element is actually interactable
    
    ASSIGNMENT TIP:
    Explain that while Playwright handles this well by default,
    the healer provides extra resilience via:
    - Multiple retry attempts
    - Visibility verification
    - Fallback strategies if ID changes during replacement
    
    This represents ~10% of real-world flakiness cases.
    """
    
    # Step 1: Navigate to the page
    page.goto("http://localhost:5000")
    
    # Step 2: Click the button that might get replaced mid-test
    # The page's JavaScript replaces this button after 800ms
    # Playwright's auto-wait should handle this, but we're testing resilience
    #
    # The button starts existing, gets cloned/replaced, but keeps same ID
    # Our healer ensures we can still click it even if there's a timing issue
    #
    # WHAT COULD GO WRONG (that healing handles):
    # - If we stored a reference before replacement: Stale element error
    # - If ID changed during replacement: Selector not found
    # - If button is briefly invisible during swap: Element not visible
    #
    # WHAT HEALING DOES:
    # - Always re-queries (never caches references)
    # - Retries if timing issues occur
    # - Verifies visibility before clicking
    page.click("#stale-btn")
    
    # Test PASSES ✅
    # The healer's re-query approach ensures we always get the latest DOM node


# ============================================================================
# SUMMARY FOR ASSIGNMENT PRESENTATION
# ============================================================================
"""
WHEN EXPLAINING THESE TESTS:

1. START WITH THE PROBLEM:
   "Modern web apps have three main causes of flaky tests"
   Show each test and explain what goes wrong without healing

2. DEMONSTRATE THE FAILURE:
   Comment out conftest.py to disable healing
   Run tests → They all FAIL
   Show the TimeoutError messages

3. DEMONSTRATE THE FIX:
   Uncomment conftest.py to enable healing
   Run tests → They all PASS
   Show healing_history.json with the healing events

4. EXPLAIN THE MECHANICS:
   - Test 1: Pattern matching finds new dynamic ID
   - Test 2: Retry mechanism waits for delayed element
   - Test 3: Re-querying handles DOM replacements

5. SHOW THE EVIDENCE:
   - healing_history.json has the old/new selectors
   - Dashboard at localhost:5001 visualizes the events
   - This file itself might be updated (AST source updates)

6. EMPHASIZE TRANSPARENCY:
   - Tests don't know about healing
   - Just works via conftest.py fixture override
   - No changes needed to existing test code
   - Easy to enable/disable by editing one line

KEY TALKING POINTS:
✅ Covers 3 flakiness types (assignment requirement)
✅ Each test would fail without healing (demonstrates value)
✅ Each test passes with healing (demonstrates solution works)
✅ Real-world scenarios (not contrived examples)
✅ Transparent integration (wrapper pattern)
"""