# Flaky Playwright — Walkthrough

This walkthrough documents every working page and core module in the project with in-depth explanations, how they interact, and step-by-step instructions to explore and test the system.

---

## 🚀 Quick Overview

This repository demonstrates an *auto-healer* layer for Playwright tests that: 
- Detects failing selectors (timeouts, stale references)
- Attempts to find replacement selectors using strategies
- Logs healing events to `healing_history.json`
- Optionally updates test source files to permanently replace broken selectors
- Provides a live Dashboard to inspect healing events

Primary components:
- Flaky Test Lab — `dummy_app/` (UI scenarios that break tests intentionally)
- Healing Dashboard — `dashboard/` (visualizes healing events)
- Healer library — `playwright_healer/` (core logic: `HealablePage`, strategies, and `SourceUpdater`)
- Tests — `tests/test_flaky.py` (three failing/repairable scenarios)
- Master launcher — `run_all.py` (starts simulation + dashboard)

---

## 🧪 Flaky Test Lab (http://127.0.0.1:5000)
Files: `dummy_app/server.py`, `dummy_app/templates/index.html`

Purpose
- This page intentionally includes three scenario types that break typical automation scripts: **Dynamic IDs**, **Delayed Elements**, and **Stale DOM (hot-swap)**. Use it to validate how the healer detects and fixes these conditions.

Structure & Behavior (deep dive)
- Server-side: `server.py` generates a random ID each request as `dynamic_id` and passes it to the template:
  - `random_id = f"submit-btn-{random.randint(1000, 9999)}"`
  - This value appears in the template as `<button id="{{ dynamic_id }}" ...>` so each refresh creates a new ID.

- Template: `index.html` contains 3 scenario cards in `.scenarios-grid`:
  1. Dynamic Identities
     - Button: `<button id="{{ dynamic_id }}" class="btn-modern">Execute Action</button>`
     - Healer challenge: tests that reference a previous ID should fail, then healer must discover the new ID.
  2. Late Arrival (Delayed Element)
     - The DOM initially has an empty `#delayed-container`.
     - A client-side `setTimeout` (2s) appends a `<button id="delayed-btn">` after 2000ms.
     - Healer challenge: checks that timeout handlers/wait-and-retry logic or retry mechanisms can locate the button when it appears.
  3. Phantom Clone (Stale Element)
     - A button with id `stale-btn` is replaced (hot-swapped) after 800ms via `cloneNode()` and `replaceChild()`.
     - Healer challenge: deals with stale references/DOM mutation mid-test. The original reference becomes invalid.

How to exercise it interactively
1. Start the app and open http://127.0.0.1:5000 in a browser.
2. Refresh the page several times to see different `#submit-btn-XXXX` IDs.
3. Open DevTools → Console and observe `delayed-btn` appearing after 2s and `stale-btn` being replaced after 800ms.

Developer notes and pitfalls
- Dynamic ID heuristic in the healer assumes an ID naming pattern (text + digits). Pure numeric IDs or totally unrelated naming schemes will break the heuristic.
- The delayed scenario is suitable to validate retry/wait heuristics; a strictly single immediate check will fail without healing.
- The stale element scenario simulates real-world SPA DOM swaps; healing might need to re-query rather than rely on previously returned DOM references.

---

## 📊 Healing Dashboard (http://127.0.0.1:5001)
Files: `dashboard/server.py`, `dashboard/templates/index.html`, `healing_history.json`

Purpose
- Visual live view of healing events: counts, success rate, time-saved estimate and the event history (old vs new selector).

Server & API
- `dashboard/server.py` serves `index.html` at `/` and provides `/api/history` which reads `healing_history.json` (if present) and returns JSON.
- Polling: the dashboard polls `/api/history` every 3 seconds to refresh data.

UI elements (what each does)
- Stats area:
  - `#total-heals` — number of events in the history array.
  - `#success-rate` — percentage of events where `status === 'success'`.
  - `#time-saved` — a heuristic (in the dashboard code it sets `successCount * 5` minutes saved per success).
- Events list:
  - Each event shows status (success/failed), timestamp, old selector (struck-through), new selector (highlighted), and the page URL.
  - If no events, a friendly placeholder invites you to run tests.
- Where logs come from: the healer writes events into `healing_history.json` using `_log_healing()` in `HealablePage`.

Developer notes
- Dashboard relies on the JSON being valid; partial writes or concurrent writes could cause parsing errors (the server handles that but returns `[]` if read fails).
- Time-saved is a best-effort heuristic (feel free to tune or derive from observed test durations).

---

## 🧠 Healer Library (playwright_healer)
Files: `playwright_healer/healer.py`, `playwright_healer/strategies.py`, `playwright_healer/corrector.py`

### HealablePage (core behavior)
Key points
- Acts as a transparent proxy around a Playwright `Page`.
- Uses `__getattr__` to forward all unknown attributes and methods to the underlying `page` (so calls like `page.goto()` still work).
- Intercepts `click(selector)` to catch `TimeoutError` and attempt healing.

Healing flow (in detail)
1. Test calls `page.click(selector)` (actually using `HealablePage.click`).
2. If Playwright throws `TimeoutError`, the exception is caught and healer starts healing.
3. The healer calls `_heal(selector)` which gathers the current page content (`page.content()`) and passes it to each healing strategy.
4. If a strategy returns a replacement selector, the healer:
   - Retries the original action with the new selector, e.g. `page.click(new_selector)`.
   - If the retry succeeds, calls `SourceUpdater.update_selector(old, new)` to change the test source file.
   - Logs the event to `healing_history.json` (timestamp, old/new/status/url).
5. If no strategy finds a match, the original exception is re-raised after logging a failed heal.

Limitations & suggestions
- Only `page.click()` is intercepted. Using `page.locator(...).click()` or other Locator methods would not be auto-healed unless those proxies are also wrapped.
- The healing step is synchronous: `find_match()` runs quickly on page HTML, but there are places where async checks or scoring would be beneficial.

### Strategies (how matches are found)
File: `playwright_healer/strategies.py`

- `TextMatchingStrategy`
  - Parses the page HTML with `BeautifulSoup` and attempts a dynamic ID heuristic:
    - If original selector starts with `#`, remove digits from the ID to get a base token (e.g. `submit-btn-1234` -> `submit-btn-`).
    - Search DOM for element IDs that contain that base token and return the first candidate (e.g. `#submit-btn-5678`).
  - It's intentionally simple for this prototype — no candidate scoring, no class/tag matching, and no use of visible text.
  - Works well for the `dummy_app` pattern.

- `AttributeMatchingStrategy` (placeholder)
  - Present as a future extension point to match on classes, stable attributes, or text content.

Improvement ideas
- Add candidate scoring (match by tag, class overlap, text similarity), filter out hidden elements, and prefer exact attribute matches.
- Keep a small history cache per test to improve matching across successive runs.

### SourceUpdater (automatic code edits)
File: `playwright_healer/corrector.py`

Behavior
- Uses `inspect.stack()` to find the first caller frame outside the healer library and assumes it's the test file.
- Performs naive string replacements in the file content replacing `"old_selector"` and `'old_selector'` with the new selector.
- Writes the changed content back to disk.

Caveats
- This is a coarse mechanism and might replace unintended occurrences (e.g., the same string in comments or unrelated code).
- Safer alternatives: use AST-based edits (parse the file and replace the selector argument in the specific function call), or patch only on lines near the failing call by locating the file/line via the stack frame's `lineno`.

---

## ✅ Tests & How They Map to Scenarios
File: `tests/test_flaky.py`

- `test_dynamic_id_fail(page)`
  - Navigates to `http://localhost:5000` and calls `page.click('#submit-btn-7354')` (Intentionally stale ID)
  - Expected healer behavior: detect new `#submit-btn-<new>` and replace the selector in the test file after a successful fix.

- `test_delayed_element_fail(page)`
  - Navigates to `/` and clicks `#delayed-btn` which only appears after 2s.
  - Expected healer behavior: detect it in the DOM after a short retry or via a strategy that sees the element and retries the click.

- `test_stale_element_fail(page)`
  - Navigates to `/` and clicks `#stale-btn` while the page swaps that node after 800ms.
  - Expected healer behavior: re-query the DOM and find the replacement button rather than failing on stale references.

Notes
- The tests use the default Playwright `page` fixture (provided by `pytest-playwright`), but in your test runner you must replace or inject `HealablePage` wrapper so `page` is an instance of `HealablePage`. That setup is not shown in the simple repo but may be introduced by conftest if required.

---

## 🔧 How to run & explore step-by-step (recommended exercise)
1. Create and activate venv:
   - `python -m venv venv`
   - `.
   venv\Scripts\Activate.ps1` (PowerShell on Windows)
2. Install dependencies and Playwright browsers:
   - `pip install -r requirements.txt`
   - `python -m playwright install chromium`
3. Start the environment:
   - Option A (convenient): `python run_all.py` — this starts the Simulation Lab on 5000 and the Dashboard on 5001.
   - Option B (manual): run `python dummy_app/server.py` in one terminal and `python dashboard/server.py` in another.
4. In a NEW terminal run the tests:
   - `pytest tests/test_flaky.py -s`
   - Or run single tests: `pytest tests/test_flaky.py::test_dynamic_id_fail -q -s`
5. Observe the Dashboard at http://127.0.0.1:5001 and/or inspect `healing_history.json` to see events.
6. Inspect the tests file after a successful heal — `SourceUpdater` may have modified the selector occurrence.
7. Re-run tests to confirm permanent fix.

---

## ⚠️ Troubleshooting & Recommendations
- If `page` fixture is unavailable, make sure `pytest-playwright` is installed and configured.
- If Playwright fails to start, re-install browsers using `python -m playwright install`.
- If the `SourceUpdater` did not find a match, ensure the test file contains a plaintext selector argument (literal string). Dynamically constructed selectors won't be updated.
- If you foresee production use, prefer:
  - AST-based code updates instead of naive string replace,
  - More robust strategy scoring (increase precision),
  - Wrapping `Locator` objects to support `locator(...).click()` interception, and
  - Concurrency-safe logging for `healing_history.json` (atomic writes/locks).

---

## 📁 Reference (main files)
- `dummy_app/server.py` — Flaky Test Lab server
- `dummy_app/templates/index.html` — Lab UI and scenario scripts
- `dashboard/server.py` — Dashboard server
- `dashboard/templates/index.html` — Dashboard UI & polling JavaScript
- `playwright_healer/healer.py` — `HealablePage` core proxy
- `playwright_healer/strategies.py` — Healing strategies (TextMatchingStrategy)
- `playwright_healer/corrector.py` — `SourceUpdater` that edits test files
- `tests/test_flaky.py` — scenario tests used for demo
- `run_all.py` — master launcher
- `healing_history.json` — persisted heal event log

---

If you'd like, I can:
- Add inline code comments to relevant files to explain key lines,
- Create example unit tests for the strategies (to show their behavior on sample HTML), or
- Implement a safer AST-based `SourceUpdater` for more reliable edits.

Would you like me to add any of those enhancements? 🔧