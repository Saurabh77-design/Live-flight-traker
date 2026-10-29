
"use strict";

// 1. Initialize the Leaflet map
const map = L.map("map").setView([22.5, 79], 4);

// 2. Load OpenStreetMap tiles
L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
    attribution: "&copy; OpenStreetMap contributors",
    maxZoom: 19
}).addTo(map);

// 3. Get HTML elements
const flightInput = document.getElementById("flightInput");
const searchBtn = document.getElementById("searchBtn");
const statusElement = document.getElementById("status");

const detailMessage = document.getElementById("detailMessage");
const detailContent = document.getElementById("detailContent");

function showAircraftDetails(plane) {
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


// 4. Store aircraft markers and details
const aircraftMarkers = new Map();
const aircraftData = new Map();

// 5. Load aircraft from the Flask backend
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
                   marker.setPopupContent(popup);

                    marker.off("click");
                   marker.on("click", function () {
                        showAircraftDetails(aircraftData.get(key));
                  });

            } else {
                
                   const marker = L.marker([lat, lon])
                     .addTo(map)
                     .bindPopup(popup);

                     marker.on("click", function () {
    showAircraftDetails(aircraftData.get(key));
                   });

                    aircraftMarkers.set(key, marker);

            }

            updated++;
        });

        // Remove aircraft no longer in the latest response
        for (const [id, marker] of aircraftMarkers) {
            if (!seen.has(id)) {
                map.removeLayer(marker);
                aircraftMarkers.delete(id);
                aircraftData.delete(id);
            }
        }

        statusElement.textContent =
            `Live aircraft displayed: ${updated}`;

        console.log("Aircraft received:", aircraft.length);
        console.log("Aircraft displayed:", updated);

    } catch (error) {
        console.error("Aircraft loading error:", error);

        statusElement.textContent =
            "Could not load aircraft. Check the backend and API.";
    }
}

// 6. Search aircraft by callsign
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
        map.setView([found.latitude, found.longitude], 7);
        aircraftMarkers.get(found.id).openPopup();
        showAircraftDetails(found);

        statusElement.textContent =
            `Live aircraft found: ${found.callsign || found.id}`;
    } else {
        statusElement.textContent =
            `No matching live callsign found for ${number}. Try a callsign shown on the map.`;
    }
}

// 7. Connect the search button and Enter key
searchBtn.addEventListener("click", searchFlight);

flightInput.addEventListener("keydown", function (event) {
    if (event.key === "Enter") {
        searchFlight();
    }
});

// 8. Load aircraft and refresh every 15 seconds
statusElement.textContent = "Loading live aircraft...";

loadAircraft();
setInterval(loadAircraft, 15000);
