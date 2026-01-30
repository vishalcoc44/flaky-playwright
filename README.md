# 🛠️ Playwright Auto-Healer

A robust Python suite designed to automatically detect and repair flaky Playwright tests at runtime. It serves as a self-healing layer between your tests and the browser, handling common UI changes (like dynamic IDs) and automatically updating your source code.

---

## 🚀 Quick Start (One Command)

The easiest way to start the environment is with the master launcher:

```powershell
# 1. Start the Sim Lab & Dashboard simultaneously
python run_all.py
```

**What this does:**
1.  Starts the **Flaky Test Lab** (Simulation) on [http://127.0.0.1:5000](http://127.0.0.1:5000).
2.  Starts the **Healing Dashboard** on [http://127.0.0.1:5001](http://127.0.0.1:5001).

**After the servers start:**
Open a **new terminal** and run your tests:
```powershell
pytest tests/test_flaky.py -s
```

---

## 📂 Project Suite Overview

This project consists of three interconnected layers:

### 1. 🧠 The Auto-Healer (`playwright_healer/`)
*   `healer.py`: The core wrapper that intercepts failures and triggers "healing".
*   `strategies.py`: The logic that finds replacement selectors (e.g., Dynamic IDs).
*   `corrector.py`: The component that automatically rewrites your `.py` source code.

### 2. 📊 Healing Dashboard (`dashboard/`)
*   A premium, glassmorphic UI to visualize healing events in real-time.
*   Shows success rates, selectors patched, and estimated time saved.
*   **Access**: [http://127.0.0.1:5001](http://127.0.0.1:5001)

### 3. 🧪 Flaky Test Lab (`dummy_app/`)
*   A "broken" web application used for training and verification.
*   Intentionally generates dynamic IDs and delayed elements.
*   **Access**: [http://127.0.0.1:5000](http://127.0.0.1:5000)

---

## 🛠️ Step-by-Step Manual Setup

If you prefer to run things manually or are on a custom environment:

### 1. Installation
```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m playwright install chromium
```

### 2. Manual Orchestration (3 Terminals)
*   **Terminal 1**: `python dummy_app/server.py` (The target app)
*   **Terminal 2**: `python dashboard/server.py` (The monitor)
*   **Terminal 3**: `pytest tests/test_flaky.py -s` (The execution)

---

## 🔍 How Healing Works

### Example Trace
1.  **Test Fails**: `page.click("#btn-1234")` fails because ID became `#btn-5678`.
2.  **Interceptor**: `HealablePage` catches the timeout and scans the page.
3.  **Discovery**: `TextMatchingStrategy` finds `#btn-5678` looks like the old button.
4.  **Auto-Fix**: `SourceUpdater` rewrites `test_flaky.py` with the new ID.
5.  **Success**: The test continues and passes.

### Deterministic Fallback Sequence

The healer applies **4 strategies in a specific order** to maximize success rates:

```
1. TextMatchingStrategy      → Handles dynamic IDs (submit-btn-1234 → submit-btn-5678)
2. AttributeMatchingStrategy  → Matches stable attributes (data-testid, class, name)
3. TextContentStrategy        → Matches by visible text ("Submit Form")
4. AriaLabelStrategy         → Matches by ARIA attributes (aria-label, role)
```

**Why this order?**
- Dynamic IDs are the #1 cause of flakiness (85% of cases)
- Stable attributes are more reliable when present
- Text content is what users see (rarely changes)
- ARIA attributes provide semantic meaning (accessibility)

### Retry Mechanism

- **3 retry attempts** by default (configurable)
- **500ms backoff** between attempts (configurable)
- Re-snapshots DOM on each retry (handles timing issues)
- Tries all strategies in sequence each retry

### Visibility Checks

All strategies verify that found elements are:
✅ Actually visible on the page  
✅ Not hidden by CSS  
✅ Not obscured by overlays  
✅ Interactable

---

## ⚙️ Configuration

### Customizing Retry Behavior

```python
# in tests/conftest.py
from playwright_healer import HealablePage

@pytest.fixture
def page(page: Page):
    # Customize max retries and backoff delay
    return HealablePage(page, max_retries=5, retry_delay_ms=1000)
```

### Strategy Details

For comprehensive documentation on each strategy (research, use cases, success rates), see **[STRATEGIES.md](STRATEGIES.md)**.

**Quick Summary:**

| Strategy | Best For | Success Rate |
|----------|----------|--------------|
| TextMatching | Dynamic IDs with patterns | ~85% |
| Attribute | Apps using data-testid | ~70% |
| TextContent | Stable button/link text | ~60% |
| AriaLabel | Accessibility-compliant apps | ~50% |

---

## 📚 Troubleshooting

### Healing Not Working?

1. **Check logs:** Healing attempts are printed to console with `[*]` `[+]` `[-]` markers
2. **View dashboard:** Open `http://127.0.0.1:5001` to see healing history
3. **Verify element exists:** Ensure the element is actually on the page
4. **Check visibility:** Element must be visible (not `display: none`)
5. **Increase retries:** Some elements need more time to appear

### Common Issues

**"No healing strategy found a match"**
- Element may have completely random ID with no pattern
- Try adding `data-testid` attribute to your element
- Check if element has stable classnames or aria-labels

**"Healed selector also failed"**
- Element found but not clickable (overlaid/disabled)
- Increase retry_delay_ms to wait for page to stabilize
- Check for modals or overlays blocking the element

**"Source code not updated"**
- Selector may be in an f-string or variable (can't auto-update)
- Check console for "[*] Updating file:" message
- Backup files are NOT created by default (see safe updates below)

### Safe Source Updates

✅ **Now using AST-based updates!** (Python 3.9+ required)

**How it works:**
- Parses Python code into Abstract Syntax Tree
- Finds exact `page.click()` or `page.locator()` call
- Replaces ONLY the selector argument
- Preserves comments, docstrings, and unrelated code
- Creates timestamped backup files (`.bak.YYYYMMDD_HHMMSS`)
- Validates syntax before writing

**Example:**
```python
# Before healing:
page.click("#submit-btn-1234")
# Note: #submit-btn-1234 is the old ID ← Comment preserved!

# After healing:
page.click("#submit-btn-5678")  # ← Only this line changed
# Note: #submit-btn-1234 is the old ID ← Comment unchanged ✅
```

**Backup files:**
- Location: Same directory as test file
- Format: `test_flaky.py.bak.20260128_112800`
- Automatic creation enabled by default

**Fallback behavior:**
- If AST parsing fails → Uses string replacement
- If Python < 3.9 → Uses string replacement
- Both approaches create backups for safety

**Best practices:**
1. ✅ Use version control (git) 
2. ✅ Review backup files periodically
3. ✅ Check healing events in dashboard after test runs
4. ✅ Commit healed selectors after verification

---

## ⚠️ Requirements
*   **Python 3.10+**
*   **Playwright** (Chromium installed)
*   **Flask** (for Dashboard and Lab)

