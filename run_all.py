"""
run_all.py — Master launcher
Purpose:
- Convenience script to start both the Simulation Lab (`dummy_app/server.py`) and the Healing Dashboard (`dashboard/server.py`)
  in background processes, making quick manual testing easier.
- Prints server URLs and instructs the user to run tests in a new terminal.

Notes:
- Uses `sys.executable` to ensure the same Python interpreter/venv is used.
- Press Ctrl+C to terminate both servers.
"""
import subprocess
import time
import sys
import os

def start_process(name, cmd):
    print(f"🚀 Starting {name}...")
    # Use subprocess.Popen to run in background
    # Using sys.executable to ensure we use the same python/venv
    process = subprocess.Popen([sys.executable] + cmd, 
                               stdout=subprocess.PIPE, 
                               stderr=subprocess.STDOUT,
                               text=True,
                               bufsize=1)
    return process

def main():
    # 1. Start Simulation App
    app_proc = start_process("Simulation Lab (Port 5000)", ["dummy_app/server.py"])
    
    # 2. Start Dashboard
    dash_proc = start_process("Healing Dashboard (Port 5001)", ["dashboard/server.py"])
    
    print("\n✅ Environment is warming up...")
    time.sleep(3) # Give them a moment to bind ports
    
    print("\nURLs:")
    print("📍 Simulation Lab: http://127.0.0.1:5000")
    print("📊 Dashboard:      http://127.0.0.1:5001")
    print("\n👉 Now run your tests in a new terminal:")
    print("   pytest tests/test_flaky.py -s")
    print("\nPress Ctrl+C to stop both servers.\n")
    
    try:
        while True:
            # Optionally print output or just wait
            time.sleep(1)
    except KeyboardInterrupt:
        print("\n🛑 Stopping servers...")
        app_proc.terminate()
        dash_proc.terminate()
        print("Done.")

if __name__ == "__main__":
    main()
