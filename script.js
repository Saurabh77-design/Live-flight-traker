
"use strict";

// ==========================================
// 1. INITIALIZE LEAFLET MAP
// ==========================================

const map = L.map("map").setView([22.5, 79], 4);

// Load OpenStreetMap tiles
L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
    attribution: "&copy; OpenStreetMap contributors",
    maxZoom: 19
}).addTo(map);


// ==========================================
// 2. GET HTML ELEMENTS
// ==========================================

// Flight search elements
const flightInput = document.getElementById("flightInput");
const searchBtn = document.getElementById("searchBtn");
const statusElement = document.getElementById("status");

// Aircraft details elements
const detailMessage = document.getElementById("detailMessage");
const detailContent = document.getElementById("detailContent");

// Dashboard statistics elements
const totalAircraftElement =
    document.getElementById("totalAircraft");

const airborneAircraftElement =
    document.getElementById("airborneAircraft");

const groundAircraftElement =
    document.getElementById("groundAircraft");

const apiStatusElement =
    document.getElementById("apiStatus");


// ==========================================
// 3. SHOW AIRCRAFT DETAILS
// ==========================================

function showAircraftDetails(plane) {

    selectedAircraftId = plane.id;

    detailMessage.hidden = true;
    detailContent.hidden = false;

    document.getElementById("detailCallsign").textContent =
        plane.callsign || "Unknown";

    document.getElementById("detailCountry").textContent =
        plane.country || "Unknown";

    document.getElementById("detailAltitude").textContent =
        plane.altitude == null
            ? "Unknown"
            : Math.round(plane.altitude) + " m";

    document.getElementById("detailSpeed").textContent =
        plane.speed == null
            ? "Unknown"
            : (plane.speed * 3.6).toFixed(1) + " km/h";

    document.getElementById("detailHeading").textContent =
        plane.heading == null
            ? "Unknown"
            : Math.round(plane.heading) + "°";

    document.getElementById("detailLatitude").textContent =
        plane.latitude.toFixed(5);

    document.getElementById("detailLongitude").textContent =
        plane.longitude.toFixed(5);
}


// ==========================================
// 4. STORE AIRCRAFT MARKERS AND DATA
// ==========================================

const aircraftMarkers = new Map();
const aircraftData = new Map();
let selectedAircraftId = null;

// Create an aircraft icon that rotates according to its heading
function createAircraftIcon(heading, selected = false)  {

    const direction = Number.isFinite(Number(heading))
        ? Number(heading)
        : 0;

    return L.divIcon({

        className: "aircraft-div-icon",

        html: `
            <div class="aircraft-marker"
                 style="transform: rotate(${direction}deg);">

                <svg viewBox="0 0 24 24"
                    width="${selected ? 42 : 32}"
                    height="${selected ? 42 : 32}">

                    <path
                        d="M12 2 L15 10 L22 14 L22 17
                           L15 15 L15 21 L18 23 L18 25
                           L12 23 L6 25 L6 23 L9 21
                           L9 15 L2 17 L2 14 L9 10 Z"
                        fill="${selected ? '#ff7a00' : '#0878e8'}"
                        stroke="white"
                        stroke-width="1"
                    />

                </svg>
            </div>
        `,

       iconSize: selected ? [42, 42] : [32, 32],
       iconAnchor: selected ? [21, 21] : [16, 16]

    });
 }


// ==========================================
// 5. LOAD AIRCRAFT FROM FLASK BACKEND
// ==========================================

async function loadAircraft() {

    try {

        const response = await fetch("/api/aircraft");

        if (!response.ok) {
            throw new Error("API returned HTTP " + response.status);
        }

        const data = await response.json();

        if (data.error) {
            throw new Error(data.error);
        }

        const aircraft = Array.isArray(data)
            ? data
            : (data.aircraft || []);

        let updated = 0;
        let airborneCount = 0;
        let groundCount = 0;

        const seen = new Set();

        aircraft.forEach(function (plane) {

            const lat = plane.latitude;
            const lon = plane.longitude;
            const id = plane.id || plane.icao24;

            if (
                !id ||
                typeof lat !== "number" ||
                typeof lon !== "number" ||
                !Number.isFinite(lat) ||
                !Number.isFinite(lon) ||
                lat < -90 || lat > 90 ||
                lon < -180 || lon > 180
            ) {
                return;
            }

            const key = String(id);

            seen.add(key);
            // Count aircraft by flight status
            if (plane.on_ground === true) {
                groundCount++;
            } else if (plane.on_ground === false) {
                 airborneCount++;
            }

            const callsign = (plane.callsign || "").trim();

            const details = {
                id: key,
                callsign: callsign,
                country: plane.country || "Unknown",
                latitude: lat,
                longitude: lon,
                altitude: plane.altitude_m ?? plane.altitude,
                speed: plane.velocity_mps ?? plane.velocity,
                heading: plane.heading
            };

            aircraftData.set(key, details);

            const popup = `
                <b>Flight:</b> ${details.callsign || "Unknown"}<br>
                <b>Country:</b> ${details.country}<br>
                <b>Altitude:</b> ${
                    details.altitude == null
                        ? "Unknown"
                        : Math.round(details.altitude) + " m"
                }<br>
                <b>Speed:</b> ${
                    details.speed == null
                        ? "Unknown"
                        : Math.round(details.speed) + " m/s"
                }<br>
                <b>Status:</b> Live aircraft feed
            `;

            if (aircraftMarkers.has(key)) {

                const marker = aircraftMarkers.get(key);

                marker.setLatLng([lat, lon]);

                // Update aircraft direction
                marker.setIcon(
                    createAircraftIcon(
                        details.heading,
                        key === selectedAircraftId
                    )
                );

                marker.setPopupContent(popup);

               marker.off("click");

                marker.on("click", function () {

                    selectedAircraftId = key;

                    aircraftMarkers.forEach((aircraftMarker, id) => {

                        const aircraft = aircraftData.get(id);

                        if (aircraft) {
                            aircraftMarker.setIcon(
                                createAircraftIcon(
                                    aircraft.heading,
                                    id === selectedAircraftId
                                )
                            );
                        }
                    });

                    showAircraftDetails(aircraftData.get(key));
                });

            } else {

                const marker = L.marker([lat, lon], {
                    icon: createAircraftIcon(details.heading)
                })
                .addTo(map)
                .bindPopup(popup);

               marker.on("click", function () {

                // Remember the selected aircraft
                selectedAircraftId = key;

                // Highlight selected aircraft and reset other markers
                aircraftMarkers.forEach((aircraftMarker, id) => {

                    const aircraft = aircraftData.get(id);

                    if (aircraft) {
                        aircraftMarker.setIcon(
                            createAircraftIcon(
                                aircraft.heading,
                                id === selectedAircraftId
                            )
                        );
                    }
                });

                // Display aircraft details
                showAircraftDetails(aircraftData.get(key));
            });

                aircraftMarkers.set(key, marker);
            }

            updated++;

        });


        // Remove aircraft missing from the latest response
        for (const [id, marker] of aircraftMarkers) {

            if (!seen.has(id)) {

                map.removeLayer(marker);

                aircraftMarkers.delete(id);
                aircraftData.delete(id);
            }
        }


        // Update aircraft status
        const cacheMessage = data.cached
            ? " (cached data)"
            : " (fresh data)";

        const staleMessage = data.stale
            ? " - OpenSky temporarily unavailable"
            : "";

        statusElement.textContent =
            `Aircraft displayed: ${updated}${cacheMessage}${staleMessage}`;

        console.log("Aircraft received:", aircraft.length);
        console.log("Aircraft displayed:", updated);
        console.log("Aircraft cache status:", data.cached);

                // Update dashboard statistics
        totalAircraftElement.textContent = updated;

        airborneAircraftElement.textContent = airborneCount;

        groundAircraftElement.textContent = groundCount;

        apiStatusElement.textContent = data.stale
            ? "Offline"
            : "Connected";

        apiStatusElement.style.color = data.stale
            ? "#dc2626"
            : "#15803d";


    } catch (error) {

        console.error("Aircraft loading error:", error);

        statusElement.textContent =
            "Could not load aircraft. Check the backend and API.";
        apiStatusElement.textContent = "Unavailable";
        apiStatusElement.style.color = "#dc2626";
    }
}


// ==========================================
// 6. SEARCH AIRCRAFT BY CALLSIGN
// ==========================================

function searchFlight() {

    const number = flightInput.value.trim().toUpperCase();

    if (!number) {

        statusElement.textContent =
            "Please enter a flight number or callsign.";

        return;
    }

    let found = null;

    for (const plane of aircraftData.values()) {

        if (plane.callsign.toUpperCase() === number) {

            found = plane;
            break;
        }
    }

    if (found) {

        map.setView(
            [found.latitude, found.longitude],
            7
        );

        aircraftMarkers.get(found.id).openPopup();

        showAircraftDetails(found);

        statusElement.textContent =
            `Live aircraft found: ${found.callsign || found.id}`;

    } else {

        statusElement.textContent =
            `No matching live callsign found for ${number}. Try a callsign shown on the map.`;
    }
}


// ==========================================
// 7. CONNECT FLIGHT SEARCH BUTTON
// ==========================================

searchBtn.addEventListener("click", searchFlight);

flightInput.addEventListener("keydown", function (event) {

    if (event.key === "Enter") {
        searchFlight();
    }
});


// ==========================================
// 8. FLIGHT DELAY PREDICTION ELEMENTS
// ==========================================

const predictionForm = document.getElementById("predictionForm");

const airlineInput = document.getElementById("airline");
const originInput = document.getElementById("origin");
const destinationInput = document.getElementById("destination");
const flightDateInput = document.getElementById("flightDate");
const departureTimeInput = document.getElementById("departureTime");
const distanceInput = document.getElementById("distance");

const predictBtn = document.getElementById("predictBtn");

const predictionStatus = document.getElementById("predictionStatus");
const predictionResult = document.getElementById("predictionResult");

const resultFlight = document.getElementById("resultFlight");
const resultProbability = document.getElementById("resultProbability");
const resultPrediction = document.getElementById("resultPrediction");
const resultThreshold = document.getElementById("resultThreshold");

const probabilityBar = document.getElementById("probabilityBar");


// ==========================================
// 9. HANDLE FLIGHT DELAY PREDICTION
// ==========================================

predictionForm.addEventListener("submit", async function (event) {

    event.preventDefault();

    // Get form values
    const airline = airlineInput.value.trim().toUpperCase();

    const origin = originInput.value.trim().toUpperCase();

    const destination = destinationInput.value.trim().toUpperCase();

    const flightDate = flightDateInput.value;

    const departureTime = departureTimeInput.value;

    const distance = Number(distanceInput.value);


    // Validate values
    if (
        !airline ||
        !origin ||
        !destination ||
        !flightDate ||
        !departureTime ||
        !Number.isFinite(distance) ||
        distance <= 0
    ) {

        predictionStatus.textContent =
            "Please enter all valid flight details.";

        return;
    }


    // Convert HH:MM into HHMM integer
    // Example: 14:30 becomes 1430

    const timeParts = departureTime.split(":");

    const departureTimeNumber =
        Number(timeParts[0]) * 100 + Number(timeParts[1]);


    // Prepare JSON data for Flask
    const flightData = {

        airline: airline,

        origin: origin,

        destination: destination,

        date: flightDate,

        departure_time: departureTimeNumber,

        distance: distance
    };


    // Show loading status
    predictBtn.disabled = true;

    predictBtn.textContent = "Predicting...";

    predictionStatus.textContent =
        "Analyzing flight details with the ML model...";

    predictionResult.hidden = true;


    try {

        // Send request to Flask prediction API
        const response = await fetch("/api/predict-delay", {

            method: "POST",

            headers: {
                "Content-Type": "application/json"
            },

            body: JSON.stringify(flightData)
        });


        const result = await response.json();


        if (!response.ok) {

            throw new Error(
                result.error || "Flight prediction failed."
            );
        }


        // Display prediction results
        resultFlight.textContent = result.flight;

        resultProbability.textContent =
            result.delay_probability_percent + "%";

        resultPrediction.textContent = result.prediction;

        resultThreshold.textContent =
            result.threshold_minutes + " minutes";


        // Update probability bar
        const probability = Math.max(
            0,
            Math.min(100, Number(result.delay_probability_percent))
        );

        probabilityBar.style.width = probability + "%";


        // Update result styling
        resultPrediction.classList.remove(
            "delayed",
            "on-time"
        );

        resultPrediction.classList.add(
            result.predicted_delayed
                ? "delayed"
                : "on-time"
        );


        // Show result
        predictionResult.hidden = false;

        predictionStatus.textContent =
            "Flight delay prediction completed successfully!";


        console.log("ML Prediction Result:", result);


    } catch (error) {

        console.error("Prediction error:", error);

        predictionStatus.textContent =
            error.message || "Could not predict flight delay.";

        predictionResult.hidden = true;

    } finally {

        // Restore button
        predictBtn.disabled = false;

        predictBtn.textContent = "Predict Flight Delay";
    }

});


// ==========================================
// 10. LOAD AIRCRAFT AND AUTO REFRESH
// ==========================================

statusElement.textContent = "Loading live aircraft...";

loadAircraft();

// Refresh aircraft data every 120 seconds
setInterval(loadAircraft, 120000);
