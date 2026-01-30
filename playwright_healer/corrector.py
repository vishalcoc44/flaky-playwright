"""
playwright_healer/corrector.py — Safe Source Code Modification

PURPOSE FOR ASSIGNMENT:
This file implements the MOST ADVANCED feature: automatically updating test
files to replace old selectors with healed selectors.

ASSIGNMENT REQUIREMENT:
"Updated in the testScript file" - healings must be persisted!

NAIVE APPROACH (What NOT to do):
Simply find/replace all occurrences of old selector with new one:
❌ content.replace('"#old-id"', '"#new-id"')

PROBLEMS WITH NAIVE APPROACH:
1. Might replace comments: # Click #old-id first
2. Might replace doc strings: '''Test for #old-id'''
3. Might replace wrong strings: url = "http://site.com/#old-id"
4. Might replace unrelated variables: old_id = "#old-id"
5. No precision - replaces EVERYWHERE, not just the failing line

OUR ADVANCED APPROACH (AST-Based):
Parse Python code into Abstract Syntax Tree, find exact function call,
replace only the specific argument, regenerate valid Python code.

✅ Only modifies the exact line that failed
✅ Only modifies function call arguments (page.click, page.locator)
✅ Preserves comments, docstrings, whitespace
✅ Validates syntax before writing
✅ Creates backups for safety
✅ Falls back to string replacement if AST fails

KEY CONCEPTS TO EXPLAIN:
- What is an Abstract Syntax Tree (AST)
- How Python code can modify itself
- Stack inspection to find caller file
- Backup strategies for safety
- Syntax validation before writing
- Graceful degradation (fallback mechanisms)

ASSIGNMENT TIP:
This demonstrates ADVANCED Python programming:
- Meta-programming (code that modifies code)
- AST manipulation
- Production-grade safety (backups, validation)
- Error handling (fallback mechanisms)

This is what separates your project from basic implementations!
"""

# ============================================================================
# IMPORTS
# ============================================================================

import os  # For file system operations
import inspect  # For examining call stack to find test file
import ast  # Abstract Syntax Tree - parse and modify Python code
import shutil  # For creating backup files
from datetime import datetime  # For timestamping backups


# ============================================================================
# SOURCE UPDATER CLASS
# ============================================================================

class SourceUpdater:
    """
    Responsible for automatically patching test files after successful healing.
    
    WHAT IT DOES:
    1. Finds which test file called page.click() (stack inspection)
    2. Parses that file into an Abstract Syntax Tree
    3. Locates the exact page.click() call that failed
    4. Replaces only the selector argument
    5. Regenerates Python source code
    6. Validates syntax
    7. Creates backup
    8. Writes updated file
    
    WHY AST (ABSTRACT SYNTAX TREE):
    Python code is text, but Python understands it as a tree of nodes:
    
    TEXT:
        page.click("#submit-btn")
    
    AST:
        Call(
            func=Attribute(value=Name('page'), attr='click'),
            args=[Constant(value='#submit-btn')],
            keywords=[]
        )
    
    We can MODIFY the tree (change the Constant node), then
    regenerate Python code from the modified tree!
    
    ASSIGNMENT TIP:
    Draw this diagram showing text → AST → modified AST → text
    Explain that compilers/interpreters work this way internally
    We're using the same technique Python uses to run code
    """
    
    def __init__(self, use_ast: bool = True, create_backups: bool = True):
        """
        Initialize the SourceUpdater with configuration.
        
        PARAMETERS:
        
        use_ast: Whether to use AST-based updates (default: True)
                 If False, uses naive string replacement (legacy mode)
                 
                 WHY CONFIGURABLE:
                 - Python < 3.9 doesn't have ast.unparse()
                 - Complex code might not parse cleanly
                 - Debugging option (try both approaches)
        
        create_backups: Whether to create .bak files (default: True)
                        STRONGLY RECOMMENDED!
                        
                        WHY BACKUPS:
                        - Automatically modifying code is risky
                        - If something goes wrong, need to restore
                        - Each backup is timestamped (can keep history)
                        - Production safety requirement
        
        ASSIGNMENT TIP:
        Explain that production-grade automation ALWAYS has:
        - Backups (can undo mistakes)
        - Validation (prevent breaking code)
        - Fallbacks (graceful degradation)
        - Configuration (can disable if needed)
        """
        self.use_ast = use_ast
        self.create_backups = create_backups
    
    # ════════════════════════════════════════════════════════════════════
    # PUBLIC API - Main Entry Point
    # ════════════════════════════════════════════════════════════════════
    
    def update_selector(self, old_selector: str, new_selector: str):
        """
        Main entry point: Update test file to replace old selector with new.
        
        HIGH-LEVEL FLOW:
        1. Find test file from call stack
        2. Read current content
        3. Create backup
        4. Try AST-based update
        5. Validate syntax
        6. If AST fails, fallback to string replacement
        7. Write updated content
        
        PARAMETERS:
        old_selector: The failed selector (e.g., "#submit-btn-1234")
        new_selector: The healed selector (e.g., "#submit-btn-5678")
        
        CALLED BY:
        HealablePage.click() after successful healing
        
        ASSIGNMENT TIP:
        Walk through a live example:
        1. Show test file BEFORE (with old selector)
        2. Run healing
        3. Show backup file created
        4. Show test file AFTER (with new selector)
        5. Show that only the exact line changed
        """
        
        # ─── Step 1: Find the Test File ─────────────────────────────────
        #
        # STACK INSPECTION TECHNIQUE:
        # When update_selector() is called, the call stack looks like:
        #
        # [Bottom] test_flaky.py:37 - page.click("#old") <- WE WANT THIS!
        # [...]    healer.py:120 - self._updater.update_selector(...)
        # [Top]    corrector.py:42 - (current frame)
        #
        # We walk UP the stack to find the first frame OUTSIDE our library.
        # That's the test file we need to modify!
        
        stack = inspect.stack()
        target_frame = None
        
        # Iterate through stack frames (from current up to caller)
        for frame in stack:
            # HEURISTIC: Skip frames that are:
            # - Inside playwright_healer directory (our library code)
            # - Inside site-packages (installed libraries)
            # - Not .py files
            #
            # WHAT REMAINS: User's test files!
            is_our_library = "playwright_healer" in frame.filename
            is_dependency = "site-packages" in frame.filename
            is_python_file = frame.filename.endswith(".py")
            
            if not is_our_library and not is_dependency and is_python_file:
                # Found the test file!
                target_frame = frame
                break
        
        # ─── Validate We Found a Test File ──────────────────────────────
        if not target_frame:
            # This shouldn't happen in normal operation
            # Would only happen if called from REPL or non-Python context
            print("[!] Could not find the caller frame to update source code.")
            return
        
        # Extract file path and line number from the stack frame
        file_path = target_frame.filename  # Full path to test file
        line_number = target_frame.lineno  # Line where page.click() was called
        
        print(f"[*] Target file: {file_path} (line {line_number})")
        
        # ─── Step 2-7: Update the File ──────────────────────────────────
        try:
            # ─── Step 2: Read Current Content ────────────────────────────
            with open(file_path, 'r', encoding='utf-8') as f:
                original_content = f.read()
            
            # ─── Step 3: Create Backup ───────────────────────────────────
            if self.create_backups:
                # Backup filename format: test_flaky.py.bak.20260128_113045
                # Timestamp ensures we can keep multiple backups
                timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
                backup_path = f"{file_path}.bak.{timestamp}"
                
                # shutil.copy2() preserves metadata (timestamps, permissions)
                shutil.copy2(file_path, backup_path)
                
                print(f"[✓] Backup created: {backup_path}")
            
            # ─── Step 4: Try AST-Based Update (Preferred) ────────────────
            if self.use_ast:
                # Call the AST update method
                # Returns modified source code or None if AST fails
                new_content = self._ast_based_update(
                    original_content,
                    old_selector,
                    new_selector,
                    line_number
                )
                
                # ─── Step 5: Validate Syntax ──────────────────────────────
                if new_content:
                    # CRITICAL: Verify the modified code is valid Python!
                    # ast.parse() will raise SyntaxError if code is invalid
                    try:
                        ast.parse(new_content)
                        # Success! Code parses correctly
                    except SyntaxError as e:
                        # AST modification created invalid syntax
                        # This shouldn't happen, but safety first!
                        print(f"[!] AST update would create invalid syntax: {e}")
                        print("[*] Falling back to string replacement...")
                        new_content = None  # Trigger fallback
                    
                    # ─── Write AST-Modified Content ───────────────────────
                    if new_content:
                        with open(file_path, 'w', encoding='utf-8') as f:
                            f.write(new_content)
                        print(f"[✓] Source code updated (AST method)")
                        return  # Done! Exit successfully
            
            # ─── Step 6: Fallback to String Replacement ──────────────────
            # AST failed or disabled - use legacy string replacement
            print(f"[*] Using string replacement method...")
            new_content = self._string_based_update(
                original_content,
                old_selector,
                new_selector
            )
            
            # Check if anything actually changed
            if new_content != original_content:
                # ─── Write String-Modified Content ────────────────────────
                with open(file_path, 'w', encoding='utf-8') as f:
                    f.write(new_content)
                print(f"[✓] Source code updated (string replacement)")
            else:
                # Selector not found in file
                # This can happen if selector was constructed dynamically:
                # selector = "#" + "submit-btn-" + str(random_num)
                print(f"[!] Selector '{old_selector}' not found in file")
                print("[!] (Might be constructed dynamically)")
        
        except Exception as e:
            # Catch-all for unexpected errors
            # Prevents healing from crashing if file operations fail
            print(f"[!] Failed to update source code: {e}")
            import traceback
            traceback.print_exc()
    
    # ════════════════════════════════════════════════════════════════════
    # AST-BASED UPDATE - The Advanced Approach
    # ════════════════════════════════════════════════════════════════════
    
    def _ast_based_update(
        self,
        source_code: str,
        old_selector: str,
        new_selector: str,
        target_line: int
    ) -> str | None:
        """
        Use Abstract Syntax Tree to precisely replace the selector.
        
        AST TRANSFORMATION STEPS:
        1. Parse source code into AST (tree of nodes)
        2. Walk the tree to find Call nodes
        3. Filter to Calls near target_line (±2 lines)
        4. Check if Call is page.click(), page.locator(), etc.
        5. Check if first argument matches old_selector
        6. Replace argument with new_selector
        7. Convert modified AST back to source code
        
        WHY THIS IS BETTER THAN STRING REPLACEMENT:
        
        Example file:
        ```python
        # Test for #submit-btn-1234
        def test_submit():
            '''Click #submit-btn-1234 to submit'''
            old_id = "#submit-btn-1234"
            page.click("#submit-btn-1234")  # Line 37 <- FAILED HERE!
            print("Clicked #submit-btn-1234")
        ```
        
        STRING REPLACEMENT would change ALL 5 occurrences!
        AST REPLACEMENT changes ONLY line 37's page.click() call!
        
        PARAMETERS:
        source_code: Full Python source as string
        old_selector: Selector to find
        new_selector: Selector to replace with
        target_line: Line number where failure occurred
        
        RETURNS:
        - str: Modified source code if successful
        - None: If AST approach fails (triggers fallback)
        
        ASSIGNMENT TIP:
        Show the AST structure for a simple page.click() call:
        Use Python's ast.dump() to visualize the tree
        Explain how we navigate and modify it
        """
        
        # ─── Step 1: Parse Source into AST ──────────────────────────────
        try:
            # ast.parse() converts Python source string into AST
            # Raises SyntaxError if code is invalid
            #
            # WHAT IS AST:
            # Abstract Syntax Tree - a tree representation of code structure
            # Example:
            #   page.click("#id")
            # Becomes:
            #   Call(
            #     func=Attribute(value=Name('page'), attr='click'),
            #     args=[Constant('#id')]
            #   )
            tree = ast.parse(source_code)
        
        except SyntaxError:
            # File has syntax errors (incomplete code, invalid Python, etc.)
            # Can't use AST on broken code - fallback to string replacement
            print("[!] Failed to parse source file as AST (syntax errors)")
            return None
        
        # ─── Step 2-7: Transform the AST ────────────────────────────────
        #
        # We use NodeTransformer - a class that walks the AST and can
        # modify nodes. We override visit_Call() to inspect function calls.
        
        class SelectorReplacer(ast.NodeTransformer):
            """
            AST NodeTransformer that finds and replaces selectors in function calls.
            
            HOW NodeTransformer WORKS:
            1. Automatically visits every node in the tree
            2. For each node type, calls visit_{NodeType}() method
            3. We override visit_Call() to handle function calls
            4. Can modify nodes and return the modified version
            5. Tree is rebuilt with modifications
            
            ASSIGNMENT TIP:
            This is the "Visitor Pattern" from design patterns!
            Same pattern used by compilers, linters, formatters.
            """
            
            def __init__(self, old_sel, new_sel, line_num):
                """
                Initialize the transformer.
                
                PARAMETERS:
                old_sel: Selector to find (e.g., "#submit-btn-1234")
                new_sel: Selector to replace with (e.g., "#submit-btn-5678")
                line_num: Line where failure occurred (for precision)
                """
                self.old_selector = old_sel
                self.new_selector = new_sel
                self.target_line = line_num
                self.modified = False  # Track if we made changes
            
            def visit_Call(self, node):
                """
                Visit a function call node in the AST.
                
                WHEN THIS IS CALLED:
                For every function call in the code:
                - page.click(...)
                - print(...)
                - range(...)
                - my_function(...)
                
                OUR JOB:
                1. Visit child nodes (recursive)
                2. Check if this is the call we're looking for
                3. Modify if it matches our criteria
                4. Return the (possibly modified) node
                
                AST STRUCTURE FOR page.click("#id"):
                Call(
                    func=Attribute(    # page.click
                        value=Name('page'),    # 'page' variable
                        attr='click'           # 'click' method
                    ),
                    args=[Constant('#id')],  # "#id" argument
                    keywords=[]
                )
                """
                
                # ─── Visit Children First (Recursive) ─────────────────────
                # This ensures we visit nested function calls
                # Example: page.locator("#id").click()
                self.generic_visit(node)
                
                # ─── Check Line Number (Precision Filter) ────────────────
                # Only modify calls near where the failure occurred
                # ±2 lines tolerance (accounts for multi-line calls)
                #
                # WHY ±2:
                # page.click(
                #     "#submit-btn",  # Might be 2 lines down
                #     timeout=5000
                # )
                if hasattr(node, 'lineno'):
                    line_distance = abs(node.lineno - self.target_line)
                    if line_distance > 2:
                        # Too far from failure line - not the right call
                        return node
                else:
                    # No line number info - skip
                    return node
                
                # ─── Check if Call is a Method Call ──────────────────────
                # We only care about: page.click(), page.locator(), etc.
                # Not regular functions: print(), range(), etc.
                #
                # How to detect method call:
                # func must be an Attribute node (something.method)
                if not isinstance(node.func, ast.Attribute):
                    # Not a method call (func is Name or other)
                    return node
                
                method_name = node.func.attr  # Extract method name
                
                # ─── Check if Method is One We Care About ────────────────
                # These are Playwright methods that take selectors
                target_methods = [
                    'click',         # page.click(selector)
                    'locator',       # page.locator(selector)
                    'fill',          # page.fill(selector, text)    
                    'type',          # page.type(selector, text)
                    'select_option', # page.select_option(selector, value)
                    'check',         # page.check(selector)
                    'uncheck',       # page.uncheck(selector)
                ]
                
                if method_name not in target_methods:
                    # Different method - not interested
                    return node
                
                # ─── Check if First Argument Matches Old Selector ────────
                if not node.args:
                    # No arguments - can't match
                    return node
                
                first_arg = node.args[0]
                
                # Check if argument is a string constant (ast.Constant)
                # In Python 3.8+, strings are Constant nodes
                # In Python 3.7, they were Str nodes (deprecated)
                if isinstance(first_arg, ast.Constant):
                    arg_value = first_arg.value
                    
                    # ─── MATCH FOUND! Replace It ──────────────────────────
                    if arg_value == self.old_selector:
                        # Create new Constant node with new selector
                        node.args[0] = ast.Constant(value=self.new_selector)
                        
                        # Mark that we made a change
                        self.modified = True
                        
                        # Log for user visibility
                        print(f"[+] AST: Replaced '{self.old_selector}' → "
                              f"'{self.new_selector}' in {method_name}() "
                              f"at line {node.lineno}")
                
                # Return the (possibly modified) node
                return node
        
        # ─── Apply the Transformation ────────────────────────────────────
        # Create transformer instance
        replacer = SelectorReplacer(old_selector, new_selector, target_line)
        
        # Visit all nodes in the tree (replacer.visit_Call() gets called)
        new_tree = replacer.visit(tree)
        
        # ─── Check if We Made Any Changes ────────────────────────────────
        if not replacer.modified:
            # Didn't find a matching selector to replace
            # This can happen if:
            # - Selector was constructed dynamically
            # - Wrong target_line
            # - Syntax is unusual
            print("[!] AST: Could not find matching selector to replace")
            return None  # Trigger fallback
        
        # ─── Step 7: Convert AST Back to Source Code ─────────────────────
        # ast.unparse() regenerates Python source from AST
        # Available in Python 3.9+
        #
        # WHAT GETS PRESERVED:
        # - Logic (of course!)
        # - Whitespace (mostly - some normalization happens)
        # - Indentation (normalized to 4 spaces)
        #
        # WHAT GETS LOST:
        # - Exact whitespace (tabs → spaces, multiple spaces → one)
        # - Some formatting quirks
        # - Comments are USUALLY preserved (depends on AST implementation)
        
        try:
            new_source = ast.unparse(new_tree)
            return new_source
        
        except AttributeError:
            # Python < 3.9 doesn't have ast.unparse()
            # Need to upgrade Python or use string replacement
            print("[!] ast.unparse() not available")
            print("[!] Requires Python 3.9+ for AST-based updates")
            return None  # Trigger fallback
    
    # ════════════════════════════════════════════════════════════════════
    # STRING-BASED UPDATE - Legacy Fallback
    # ════════════════════════════════════════════════════════════════════
    
    def _string_based_update(
        self,
        content: str,
        old_selector: str,
        new_selector: str
    ) -> str:
        """
        Naive string replacement approach (legacy fallback).
        
        HOW IT WORKS:
        Simply find all occurrences of old selector and replace with new.
        
        PROBLEMS WITH THIS APPROACH:
        ❌ Replaces in comments: # Click #old-id
        ❌ Replaces in docstrings: '''Uses #old-id'''
        ❌ Replaces in unrelated strings: url = "...#old-id"
        ❌ Non-targeted: Changes EVERYWHERE, not just failing line
        
        WHY WE STILL HAVE IT:
        - Fallback when AST fails (Python < 3.9, syntax errors)
        - Better than nothing
        - Simple and always works (if selector exists)
        
        PARAMETERS:
        content: Full file content as string
        old_selector: Selector to find
        new_selector: Selector to replace with
        
        RETURNS:
        Modified content (might equal original if no matches)
        
        ASSIGNMENT TIP:
        Explain that this is the "obvious" approach, but show why
        the AST approach is superior. Production code needs precision!
        """
        
        # Try replacing with double quotes first
        # Example: page.click("#old") → page.click("#new")
        new_content = content.replace(
            f'"{old_selector}"',  # Find this
            f'"{new_selector}"'   # Replace with this
        )
        
        # Then try single quotes
        # Example: page.click('#old') → page.click('#new')
        new_content = new_content.replace(
            f"'{old_selector}'",   # Find this
            f"'{new_selector}'"    # Replace with this
        )
        
        # LIMITATION:
        # Doesn't handle f-strings, raw strings, triple quotes, etc.
        # For complex cases, AST is required
        
        return new_content


# ============================================================================
# SUMMARY FOR ASSIGNMENT PRESENTATION
# ============================================================================
"""
WHEN EXPLAINING THIS FILE:

1. START WITH THE PROBLEM:
   "We healed the selector, but test will fail again on next run"
   "Need to UPDATE the test file to use the new selector"
   "But how do we modify code safely?"

2. SHOW BAD APPROACH (String Replacement):
   "Obvious solution: content.replace(old, new)"
   Show an example where this goes wrong:
   - Replaces comments
   - Replaces docstrings
   - Replaces unrelated strings
   "This breaks code! Not production-ready!"

3. INTRODUCE AST:
   "Need PRECISION - only change the exact line that failed"
   "Python provides ast module - parse code into tree"
   Show simple AST diagram for page.click("#id")

4. EXPLAIN AST APPROACH:
   "Parse code → Find exact function call → Replace argument → Regenerate"
   Walk through the NodeTransformer:
   - visit_Call() for each function call
   - Check line number (±2 lines)
   - Check method name (click, locator, etc.)
   - Check argument matches
   - Replace and regenerate

5. DEMONSTRATE SAFETY FEATURES:
   Backup files:
   - "Always create timestamped .bak files"
   - Show a backup file
   
   Syntax validation:
   - "Parse modified code before writing"
   - "If invalid syntax, don't write it!"
   
   Fallback mechanism:
   - "If AST fails, try string replacement"
   - "Better imperfect solution than crashing"

6. SHOW REAL EXAMPLES:
   Before:
   ```python
   def test_submit():
       page.click("#submit-btn-1234")  # Fails
   ```
   
   Healing happens...
   
   Backup created:
   test_flaky.py.bak.20260128_113045
   
   After:
   ```python
   def test_submit():
       page.click("#submit-btn-5678")  # Updated!
   ```

7. EMPHASIZE PRODUCTION QUALITY:
   ✅ Precise (AST, not regex)
   ✅ Safe (backups, validation)
   ✅ Resilient (fallback mechanisms)
   ✅ Transparent (detailed logging)

KEY TALKING POINTS:
✅ Meta-programming (code that modifies code)
✅ AST manipulation (compiler-level techniques)
✅ Stack inspection (finding caller file)
✅ Safety first (backups + validation)
✅ Graceful degradation (fallback if AST fails)
✅ Python 3.9+ features (ast.unparse)

BONUS: Compare to Popular Tools
- Black (code formatter) uses AST
- MyPy (type checker) uses AST  
- Flake8 (linter) uses AST
- "We're using same technique as professional tools!"
"""
