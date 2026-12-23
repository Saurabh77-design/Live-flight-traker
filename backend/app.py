
import os
import time
import requests
import joblib
import pandas as pd

from datetime import datetime
from dotenv import load_dotenv
from flask import Flask, jsonify, send_from_directory, request


# ==========================================
# 1. ENVIRONMENT CONFIGURATION
# ==========================================

# Load API credentials from backend/.env
load_dotenv(os.path.join(os.path.dirname(__file__), ".env"))

# Frontend files are one folder above backend/
BASE_DIR = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..")
)

app = Flask(__name__)


# ==========================================
# 2. LOAD MACHINE LEARNING MODEL
# ==========================================

MODEL_FILE = os.path.join(
    os.path.dirname(__file__),
    "ml",
    "delay_model.joblib"
)

trained_model = joblib.load(MODEL_FILE)

print("Delay prediction model loaded successfully!")


# ==========================================
# 3. OPENSKY API CONFIGURATION
# ==========================================

API_URL = "https://opensky-network.org/api/states/all"

TOKEN_URL = (
    "https://auth.opensky-network.org/auth/realms/opensky-network/"
    "protocol/openid-connect/token"
)

# Northern India geographical boundaries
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


# ==========================================
# 4. AIRCRAFT API CACHE CONFIGURATION
# ==========================================

CACHE_TTL = 120  # Cache duration: 120 seconds

aircraft_cache = {
    "data": None,
    "timestamp": 0
}


# ==========================================
# 5. OPENSKY AUTHENTICATION
# ==========================================

def get_access_token():
    """Obtain an OAuth2 token when credentials are configured."""

    global access_token, token_expiry

    if not client_id or not client_secret:
        return None

    # Reuse token if it has not expired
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

    token_expiry = (
        time.time() + result.get("expires_in", 1800) - 60
    )

    return access_token


# ==========================================
# 6. FRONTEND ROUTES
# ==========================================

@app.route("/")
def home():
    return send_from_directory(BASE_DIR, "index.html")


@app.route("/<path:filename>")
def frontend_files(filename):

    if filename in ("style.css", "script.js"):
        return send_from_directory(BASE_DIR, filename)

    return jsonify({"error": "File not found"}), 404


# ==========================================
# 7. AIRCRAFT API WITH CACHING
# ==========================================

@app.route("/api/aircraft")
def aircraft():

    global aircraft_cache

    current_time = time.time()

    # --------------------------------------
    # CHECK WHETHER CACHE IS STILL FRESH
    # --------------------------------------

    if (
        aircraft_cache["data"] is not None
        and current_time - aircraft_cache["timestamp"] < CACHE_TTL
    ):

        cached_data = aircraft_cache["data"].copy()

        cached_data["cached"] = True

        cached_data["cache_age_seconds"] = int(
            current_time - aircraft_cache["timestamp"]
        )

        return jsonify(cached_data)

    # --------------------------------------
    # FETCH NEW DATA FROM OPENSKY
    # --------------------------------------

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

            longitude = state[5]
            latitude = state[6]

            # Ignore aircraft without known positions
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

        result = {
            "source": "OpenSky Network",
            "count": len(aircraft_list),
            "aircraft": aircraft_list,
            "time": data.get("time"),
            "cached": False,
            "cache_age_seconds": 0
        }

        # ----------------------------------
        # SAVE SUCCESSFUL RESPONSE IN CACHE
        # ----------------------------------

        aircraft_cache["data"] = result.copy()

        aircraft_cache["timestamp"] = time.time()

        return jsonify(result)

    # --------------------------------------
    # HANDLE OPENSKY REQUEST ERRORS
    # --------------------------------------

    except requests.RequestException as error:

        print("OpenSky request error:", error)

        # Return previous cached data if available
        if aircraft_cache["data"] is not None:

            fallback_data = aircraft_cache["data"].copy()

            fallback_data["cached"] = True
            fallback_data["stale"] = True

            fallback_data["cache_age_seconds"] = int(
                time.time() - aircraft_cache["timestamp"]
            )

            return jsonify(fallback_data)

        return jsonify({
            "error": "Could not connect to OpenSky. Check your internet."
        }), 502

    except (ValueError, KeyError, IndexError, TypeError) as error:

        print("Aircraft processing error:", error)

        return jsonify({
            "error": "Could not process the aircraft data response."
        }), 502


# ==========================================
# 8. FLIGHT DELAY PREDICTION API
# ==========================================

@app.route("/api/predict-delay", methods=["POST"])
def predict_delay():

    try:

        data = request.get_json()

        if not data:
            return jsonify({
                "error": "Missing JSON data"
            }), 400

        airline = data.get("airline")
        origin = data.get("origin")
        destination = data.get("destination")
        flight_date = data.get("date")
        departure_time = data.get("departure_time")
        distance = data.get("distance")

        # Validate required fields
        if not all([
            airline,
            origin,
            destination,
            flight_date,
            departure_time is not None,
            distance is not None
        ]):

            return jsonify({
                "error": "All flight details are required."
            }), 400

        # Parse flight date
        date_obj = datetime.strptime(
            flight_date,
            "%Y-%m-%d"
        )

        # Parse departure time
        hhmm = int(departure_time)

        if not (0 <= hhmm <= 2359 and hhmm % 100 < 60):

            return jsonify({
                "error": "Invalid departure time."
            }), 400

        # Validate distance
        distance_value = float(distance)

        if not (distance_value > 0 and distance_value < float("inf")):

            return jsonify({
                "error": "Distance must be a positive finite number."
            }), 400

        # Prepare input for ML model
        input_data = pd.DataFrame([{
            "Reporting_Airline": airline,
            "Origin": origin.upper(),
            "Dest": destination.upper(),
            "Month": date_obj.month,
            "DayOfWeek": date_obj.weekday(),
            "ScheduledHour": hhmm // 100,
            "ScheduledMinute": hhmm % 100,
            "Distance": distance_value,
        }])

        # Generate prediction
        model = trained_model["model"]

        probability = model.predict_proba(input_data)[0][1]

        prediction = int(probability >= 0.5)

        return jsonify({

            "flight": f"{origin.upper()} → {destination.upper()}",

            "delay_probability": round(
                float(probability), 4
            ),

            "delay_probability_percent": round(
                float(probability) * 100, 2
            ),

            "predicted_delayed": bool(prediction),

            "threshold_minutes": 15,

            "prediction": (
                "Likely delayed"
                if prediction
                else "Likely on time"
            )

        })

    except ValueError as error:

        return jsonify({
            "error": f"Invalid input: {str(error)}"
        }), 400

    except Exception as error:

        print("Prediction error:", error)

        return jsonify({
            "error": "Prediction failed."
        }), 500


# ==========================================
# 9. START FLASK SERVER
# ==========================================

if __name__ == "__main__":

    app.run(
        debug=True,
        port=5000
    )
