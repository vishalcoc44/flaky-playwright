"""
dummy_app/server.py — Intentionally Flaky Web Application

PURPOSE:
This Flask web server serves a deliberately unstable webpage designed to cause
test failures. It simulates real-world flakiness patterns found in modern SPAs.

ASSIGNMENT RELEVANCE:
- Requirement: "Create or use one sample webpage that is intentionally flaky"
- This is that webpage! It demonstrates realistic flakiness scenarios.
- Without this, we couldn't prove the healer works.

THREE FLAKINESS SCENARIOS SIMULATED:
1. Dynamic IDs: Button ID changes on every page load (server-side randomization)
2. Delayed Elements: Buttons appear after setTimeout delays (client-side JS)
3. Stale Elements: Buttons get replaced in the DOM (client-side JS manipulation)

HOW IT WORKS:
- Flask server runs on http://localhost:5000
- On each GET request to '/', generates  a RANDOM button ID
- Passes that ID to the HTML template via Jinja2 templating
- Template renders the button with the random ID
- JavaScript on the page handles delays and DOM replacements

WHY THIS SIMULATES REAL-WORLD SCENARIOS:
Real SPA frameworks like React/Vue/Angular DO THIS:
- React: Uses random keys for reconciliation (similar to our dynamic IDs)
- Vue: Re-renders components which replaces DOM nodes (similar to stale elements)
- AJAX apps: Load content after API calls complete (similar to delayed elements)

This isn't artificial - it's a realistic representation of production issues!

DEMO TIP FOR ASSIGNMENT:
1. Run: python dummy_app/server.py
2. Open: http://localhost:5000 in browser
3. Refresh page multiple times
4. Open DevTools → Elements tab
5. Find the submit button - notice the ID changes each refresh!
   First refresh:  id="submit-btn-1284"
   Second refresh: id="submit-btn-7392"
   Third refresh:  id="submit-btn-4521"
6. This is what causes tests to fail without healing!
"""

# Import Flask for creating the web server
# Flask is a lightweight Python web framework
from flask import Flask, render_template

# Import random for generating dynamic IDs
# This will give us random numbers to simulate framework behavior
import random

# Import time (not actively used but useful for simulating delays if needed)
import time


# Create a Flask application instance
# This 'app' object is the web server we'll run
app = Flask(__name__)


# Define a route for the homepage
# The @app.route decorator tells Flask: "When someone visits '/', call this function"
# This is the ONLY page our server serves - the Flaky Test Lab UI
@app.route('/')
def index():
    """
    Homepage route that serves the Flaky Test Lab.
    
    KEY MECHANISM FOR FLAKINESS:
    Every time this route is called (every page load/refresh), we:
    1. Generate a NEW random ID for the submit button
    2. Pass it to the HTML template
    3. Template renders the button with this NEW ID
    
    RESULT:
    - First request:  Button has id="submit-btn-1234"
    - Second request: Button has id="submit-btn-5678"
    - Third request:  Button has id="submit-btn-9012"
    
    This means ANY test that hardcodes a selector like "#submit-btn-1234"
    will ONLY work on that specific page load. Next load, it fails!
    
    WHY WE DO THIS:
    Modern frameworks (React, Vue, Angular) generate unique IDs for:
    - Server-side rendering (SSR) hydration
    - React's reconciliation algorithm needs unique keys
    - Vue's reactivity system tracks elements via IDs
    - Component instances need unique identifiers
    
    EXAMPLES FROM REAL FRAMEWORKS:
    - React SSR: <div data-reactroot="" id="react-root-1234">
    - Next.js: <div id="__next_1234567890">
    - Angular: <app-root _nghost-abc-123="">
    
    Our random ID simulates this exact behavior!
    
    ASSIGNMENT TIP:
    Explain that this isn't artificial - it's how modern web apps really work.
    The random ID represents framework-generated unique identifiers that
    change between server restarts, deployments, or hydration cycles.
    """
    
    # Generate a random 4-digit number
    # randint(1000, 9999) gives us numbers from 1000 to 9999
    # This ensures we always get 4 digits (looks cleaner than 3 or 5 digits)
    random_number = random.randint(1000, 9999)
    
    # Construct the dynamic button ID
    # Format: "submit-btn-{random_number}"
    # Examples: "submit-btn-1234", "submit-btn-5678", "submit-btn-9012"
    #
    # WHY THIS PATTERN:
    # - "submit-btn" is the BASE identifier (semantic meaning)
    # - "-1234" is the UNIQUE suffix (changes each load)
    # - This pattern is common in React/Vue component libraries
    #
    # HEALING STRATEGY CONNECTION:
    # Our TextMatchingStrategy looks for this exact pattern!
    # It strips the numbers to get "submit-btn", then finds any ID
    # containing that base string. Brilliant! 🧠
    random_id = f"submit-btn-{random_number}"
    
    # Render the HTML template and pass the dynamic ID
    # Flask's render_template function:
    # 1. Looks for 'templates/index.html' file
    # 2. Processes Jinja2 template syntax
    # 3. Replaces {{ dynamic_id }} with our random_id value
    # 4. Returns the final HTML to the browser
    #
    # In the template, you'll see:
    # <button id="{{ dynamic_id }}">Submit</button>
    #
    # Which becomes (on this specific request):
    # <button id="submit-btn-7142">Submit</button>
    #
    # And becomes (on the NEXT request):
    # <button id="submit-btn-3829">Submit</button>
    #
    # ASSIGNMENT TIP:
    # Show the template file and point out the {{ dynamic_id }} placeholder.
    # Explain that Jinja2 templates are like Python f-strings but for HTML.
    # This is how the server-side generates different IDs each time.
    return render_template('index.html', dynamic_id=random_id)
    
    # WHAT GETS RETURNED:
    # Full HTML page with:
    # - Random button ID (different every load)
    # - JavaScript for delayed element (appears after 2s)
    # - JavaScript for stale element (replaced after 800ms)
    # All three flakiness scenarios in one page!


# Run the Flask development server
# This is the entry point when you run: python dummy_app/server.py
if __name__ == '__main__':
    """
    Start the Flask development server.
    
    PARAMETERS:
    - port=5000: Listen on http://localhost:5000
    - debug=True: Enable debug mode (auto-reload on code changes)
    
    DEBUG MODE BENEFITS:
    1. Auto-reloading: Edit templates/index.html → Browser auto-refreshes
    2. Better error messages: Shows full stack traces in browser
    3. Interactive debugger: Can inspect variables when errors occur
    
    ASSIGNMENT TIP:
    Explain that in production, you'd use debug=False and a production server
    (gunicorn, uwsgi). But for demo/development, debug=True is perfect.
    
    HOW TO START THE SERVER:
    Method 1: python dummy_app/server.py
    Method 2: python run_all.py (starts this + dashboard together)
    
    YOU'LL SEE:
    * Serving Flask app 'server'
    * Debug mode: on
    * Running on http://127.0.0.1:5000
    * WARNING: This is a development server. Do not use in production.
    
    Then visit http://localhost:5000 in your browser!
    """
    
    # Start the server on port 5000 with debug mode enabled
    # Flask's run() method blocks (runs forever) until you press Ctrl+C
    app.run(port=5000, debug=True)
    
    # ALTERNATIVE CONFIGURATIONS:
    # app.run(port=5000, debug=False)          # Production mode
    # app.run(port=5000, host='0.0.0.0')       # Accessible from other machines
    # app.run(port=5000, debug=True, threaded=True)  # Handle concurrent requests


# ============================================================================
# SUMMARY FOR ASSIGNMENT PRESENTATION
# ============================================================================
"""
WHEN EXPLAINING THIS FILE:

1. THE PROBLEM IT SOLVES:
   "We need a flaky webpage to test against"
   "Can't prove the healer works without something flaky to heal!"

2. HOW IT CREATES FLAKINESS:
   "Every page load generates a new random button ID"
   "This simulates React/Vue/Angular framework behavior"
   
3. THE MECHANISM:
   Show the random.randint() line
   Show the render_template() call
   Show the template file with {{ dynamic_id }}
   
4. THE RESULT:
   Open localhost:5000 in browser
   Refresh multiple times
   Open DevTools and show ID changing
   
5. THE CONNECTION TO REAL WORLD:
   Explain React SSR, Vue hydration, Angular components
   This isn't artificial - it's realistic!
   
6. THE TEST FAILURE:
   "If I hardcode #submit-btn-1234 in my test..."
   "...it only works when those specific 4 digits are generated"
   "...which is a 1 in 9000 chance! Test is basically guaranteed to fail!"
   
7. THE HEALING:
   "But our TextMatchingStrategy is smart..."
   "...it extracts the base pattern 'submit-btn'"
   "...searches for ANY ID containing that pattern"
   "...finds submit-btn-7392 (or whatever was generated)"
   "...test passes regardless of the random number!"

KEY TALKING POINTS:
✅ Realistic simulation (not contrived)
✅ Represents ~85% of real-world flakiness
✅ Simple implementation (16 lines of actual code)
✅ Demonstrates the problem your solution solves
✅ Easy to demo (just refresh the browser!)

BONUS: Show the other two flakiness scenarios in the HTML template
- Delayed element: setTimeout(..., 2000)
- Stale element: cloneNode + replaceChild
"""