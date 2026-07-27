"""
Flask app for the Sanjeevani triage copilot UI.

Deliberately minimal: one page, one API route. No build step, no
frontend framework -- for a solo build this close to the deadline, the
thing to avoid is a broken bundler or import path on demo day.
"""
from flask import Flask, render_template, request, jsonify
from pipeline import triage

app = Flask(__name__)


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/triage", methods=["POST"])
def api_triage():
    data = request.get_json(silent=True) or {}
    user_text = (data.get("text") or "").strip()

    if not user_text:
        return jsonify({"error": "Please describe the symptoms."}), 400

    result = triage(user_text)
    return jsonify(result)


if __name__ == "__main__":
    # host="0.0.0.0" so you can open this from a phone on the same WiFi
    # network (use your laptop's LAN IP, not 127.0.0.1, from the phone).
    # debug=True + 0.0.0.0 exposes the Werkzeug debugger to your local
    # network -- fine for testing at home, but turn debug=False off
    # before any public deployment or demo on unfamiliar/venue WiFi.
    app.run(debug=True, host="0.0.0.0", port=5000)