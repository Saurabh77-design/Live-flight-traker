
import os
import time

import requests
from dotenv import load_dotenv
from flask import Flask, jsonify, send_from_directory

# Load API credentials from backend/.env
load_dotenv()

# The frontend files are one folder above backend/
BASE_DIR = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..")
)

app = Flask(__name__)

API_URL = "https://opensky-network.org/api/states/all"
TOKEN_URL = (
    "https://auth.opensky-network.org/auth/realms/opensky-network/"
    "protocol/openid-connect/token"
)

# Limit requests to northern India
BOUNDS = {
    "lamin": 22,
    "lomin": 74,
    "lamax": 30,
    "lomax": 84,
}

client_id = os.getenv("OPENSKY_CLIENT_ID")
client_secret = os.getenv("OPENSKY_CLIENT_SECRET")

access_token = None
token_expiry = 0


def get_access_token():
    """Obtain an OAuth2 token when API credentials are configured."""
    global access_token, token_expiry

    if not client_id or not client_secret:
        return None

    if access_token and time.time() < token_expiry:
        return access_token

    response = requests.post(
        TOKEN_URL,
        data={
            "grant_type": "client_credentials",
            "client_id": client_id,
            "client_secret": client_secret,
        },
        timeout=15,
    )
    response.raise_for_status()

    result = response.json()
    access_token = result["access_token"]
    token_expiry = time.time() + result.get("expires_in", 1800) - 60

    return access_token


@app.route("/")
def home():
    return send_from_directory(BASE_DIR, "index.html")


@app.route("/<path:filename>")
def frontend_files(filename):
    if filename in ("style.css", "script.js"):
        return send_from_directory(BASE_DIR, filename)

    return jsonify({"error": "File not found"}), 404


@app.route("/api/aircraft")
def aircraft():
    """Fetch aircraft with known positions inside our selected region."""
    try:
        headers = {}
        token = get_access_token()

        if token:
            headers["Authorization"] = f"Bearer {token}"

        response = requests.get(
            API_URL,
            params=BOUNDS,
            headers=headers,
            timeout=20,
        )
        response.raise_for_status()

        data = response.json()
        aircraft_list = []

        for state in data.get("states") or []:
            # OpenSky state-vector field positions
            longitude = state[5]
            latitude = state[6]

            if latitude is None or longitude is None:
                continue

            aircraft_list.append({
                "id": state[0],
                "callsign": (state[1] or "").strip() or "Unknown",
                "country": state[2],
                "longitude": longitude,
                "latitude": latitude,
                "altitude_m": state[7],
                "on_ground": state[8],
                "velocity_mps": state[9],
                "heading": state[10],
            })

        return jsonify({
            "source": "OpenSky Network",
            "count": len(aircraft_list),
            "aircraft": aircraft_list,
            "time": data.get("time"),
        })

    except requests.HTTPError as error:
        code = error.response.status_code

        if code == 401:
            message = "Authentication failed. Check OpenSky credentials."
        elif code == 403:
            message = "OpenSky denied access to this request."
        elif code == 429:
            message = "API rate limit reached. Please wait and retry."
        else:
            message = f"OpenSky returned HTTP {code}."

        return jsonify({"error": message}), 502

    except requests.RequestException:
        return jsonify({
            "error": "Could not connect to OpenSky. Check your internet."
        }), 502

    except (ValueError, KeyError, IndexError, TypeError):
        return jsonify({
            "error": "Could not process the aircraft data response."
        }), 502


if __name__ == "__main__":
    app.run(debug=True, port=5000)
