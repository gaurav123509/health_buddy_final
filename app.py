from flask import Flask, request, jsonify, render_template
from groq import Groq
import requests
import json
from datetime import datetime
from dotenv import load_dotenv
import os

# Load environment variables
load_dotenv()
API_KEY = os.getenv("GROQ_API_KEY")

app = Flask(__name__)

# Groq API client
client = Groq(api_key=API_KEY)

# Health data cache
health_data_cache = {
    'data': None,
    'timestamp': None,
    'expiry': 3600  # 1 hour in seconds
}

def fetch_health_data():
    """Fetch health data from WHO/Govt APIs with caching"""
    current_time = datetime.now()

    if (health_data_cache['data'] is not None and
        health_data_cache['timestamp'] is not None and
        (current_time - health_data_cache['timestamp']).total_seconds() < health_data_cache['expiry']):
        return health_data_cache['data']
    
    try:
        who_url = "https://covid19.who.int/WHO-COVID-19-global-data.csv"
        response = requests.get(who_url, timeout=10)

        if response.status_code == 200:
            csv_data = response.text
            lines = csv_data.split('\n')[:10]

            health_data = {
                'source': 'WHO COVID-19 Data',
                'last_updated': current_time.isoformat(),
                'data_type': 'COVID-19 Global Data',
                'summary': f"Latest WHO COVID-19 data with {len(lines)} data points",
                'raw_data': lines[:5]
            }
        else:
            health_data = {
                'source': 'WHO Guidelines (Cached)',
                'last_updated': current_time.isoformat(),
                'data_type': 'Health Guidelines',
                'summary': 'General health guidelines and vaccination schedules',
                'guidelines': [
                    'Regular hand washing with soap and water',
                    'Maintain physical distance of at least 1 meter',
                    'Wear masks in crowded places',
                    'Get vaccinated as per local health authority recommendations',
                    'Stay home if feeling unwell'
                ]
            }

        health_data_cache['data'] = health_data
        health_data_cache['timestamp'] = current_time
        return health_data

    except Exception:
        return {
            'source': 'Health Buddy Default',
            'last_updated': current_time.isoformat(),
            'data_type': 'General Health Information',
            'summary': 'General health and wellness information',
            'note': 'Official health data temporarily unavailable'
        }

@app.route("/")
def home():
    return render_template("index.html")

@app.route("/api/health-data", methods=["GET"])
def get_health_data():
    try:
        health_data = fetch_health_data()
        return jsonify({"status": "success", "data": health_data})
    except Exception as e:
        return jsonify({
            "status": "error",
            "message": f"Failed to fetch health data: {str(e)}",
            "data": None
        }), 500

@app.route("/chat", methods=["POST"])
def chat():
    chat_history = request.json.get("chat_history", [])
    user_message = request.json.get("message", "")

    try:
        response = client.chat.completions.create(
            model="llama-3.1-8b-instant",
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are **Health Buddy**, a friendly AI health assistant. "
                        "Default responses in English. Only switch to Hindi if user requests. "
                        "Use simple words, short sentences, and WHO guidelines for accuracy."
                    )
                },
                *chat_history,
                {"role": "user", "content": user_message}
            ]
        )

        bot_reply = response.choices[0].message.content

    except Exception as e:
        bot_reply = f"Error: {str(e)}"

    return jsonify({"reply": bot_reply})

@app.route("/chat-ui")
def chat_ui():
    return render_template("chat_dashboard.html")

@app.route("/profile")
def profile():
    return render_template("profile.html")

if __name__ == "__main__":
    app.run(debug=True)
