"""
dashboard/server.py — Healing Dashboard server
Purpose:
- Serves a dashboard UI (`index.html`) and an API endpoint `/api/history` that returns
  the contents of `healing_history.json` for visualization.
Notes:
- The dashboard polls `/api/history` every few seconds to show recent heals, success rate,
  and an estimated time-saved metric.
"""
from flask import Flask, render_template, jsonify
import json
import os

app = Flask(__name__)
HISTORY_FILE = os.path.join(os.path.dirname(os.path.dirname(__file__)), "healing_history.json")

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/history')
def get_history():
    if os.path.exists(HISTORY_FILE):
        try:
            with open(HISTORY_FILE, 'r') as f:
                data = json.load(f)
                return jsonify(data)
        except:
            return jsonify([])
    return jsonify([])

if __name__ == '__main__':
    app.run(port=5001, debug=True)
