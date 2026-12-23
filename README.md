# ✈️ Real-Time Flight Tracker & Delay Predictor

A web-based flight tracking application that displays live aircraft positions on an interactive map and incorporates machine learning for flight delay classification.

## 📌 Project Overview

The Real-Time Flight Tracker & Delay Predictor is designed to provide an interactive platform for monitoring aircraft movements and exploring flight delay prediction using machine learning.

The application integrates live aircraft data from the OpenSky Network API, processes it through a Python Flask backend, and visualizes aircraft positions using Leaflet.js and OpenStreetMap.

## 🚀 Features

- **Live Aircraft Tracking:** Displays aircraft positions on an interactive map.
- **Real-Time Data Integration:** Fetches aircraft information using the OpenSky Network API.
- **Interactive Map:** Uses Leaflet.js and OpenStreetMap.
- **Flight Information:** Displays aircraft callsign, country and altitude.
- **Flask Backend:** Provides REST API endpoints for aircraft data.
- **API Caching:** Reduces repeated API requests and helps manage API rate limits.
- **Machine Learning:** Includes a Logistic Regression-based flight delay classification model.

## 🛠️ Technologies Used

| Technology | Purpose |
|---|---|
| Python | Backend programming |
| Flask | Backend framework |
| JavaScript | Frontend functionality |
| HTML5 & CSS3 | User interface |
| Leaflet.js | Interactive mapping |
| OpenStreetMap | Map tiles |
| OpenSky Network API | Live aircraft data |
| Scikit-learn | Machine learning |
| Pandas | Data processing |
| Joblib | Model serialization |
| Git & GitHub | Version control |

## 🏗️ System Architecture

1. OpenSky Network API provides aircraft state information.
2. Flask backend fetches and processes the API response.
3. API caching helps reduce unnecessary external requests.
4. Frontend JavaScript requests aircraft data from the Flask backend.
5. Leaflet.js displays aircraft locations on the map.
6. The machine learning component uses a trained Logistic Regression pipeline for flight delay classification.

## 📂 Project Structure

```text
Live-flight-traker/
│
├── backend/
│   ├── app.py
│   ├── .env
│   └── ml/
│       └── delay_model.joblib
│
├── frontend/
│   ├── index.html
│   ├── style.css
│   └── script.js
│
├── ml/
│   └── data/
│       └── flight_delays.csv
│
└── README.md
```

*Note: Adjust this example structure to match the actual folders and filenames in your repository.*

## ⚙️ Installation and Setup

### 1. Clone the repository

```bash
git clone https://github.com/Saurabh77-design/Live-flight-traker.git
```

### 2. Navigate to the project

```bash
cd Live-flight-traker
```

### 3. Create a Python virtual environment

```bash
python -m venv venv
```

Activate it:

Windows:

```bash
venv\Scripts\activate
```

### 4. Install dependencies

If your repository contains a requirements.txt file:

```bash
pip install -r requirements.txt
```

Otherwise, install the required packages used by the backend:

```bash
pip install flask requests python-dotenv pandas joblib scikit-learn
```

### 5. Configure API credentials

Create a `.env` file in the backend directory and configure your OpenSky API credentials:

```env
OPENSKY_CLIENT_ID=your_client_id
OPENSKY_CLIENT_SECRET=your_client_secret
```

Never upload your real API credentials or `.env` file to GitHub.

### 6. Run the application

Start the Flask backend using the actual entry-point filename in your project:

```bash
python app.py
```

Open the frontend through the Flask-served application URL.

## 🧠 Machine Learning Component

The project includes a flight delay classification model developed using Scikit-learn.

The training pipeline uses:

- Data preprocessing
- Missing-value imputation
- Categorical feature encoding
- Feature scaling
- Logistic Regression classification
- Model evaluation

The trained model is serialized using Joblib.

## 🎯 Project Objectives

- Explore real-time flight data integration.
- Develop a full-stack web application.
- Understand REST API development and integration.
- Implement API caching techniques.
- Apply machine learning to flight delay classification.
- Gain practical experience in software development.

## 🔮 Future Enhancements

- Expand live tracking coverage beyond the currently configured geographical region.
- Add flight-number-based search.
- Integrate weather information.
- Improve delay prediction using additional flight features.
- Add historical flight analysis.
- Develop a more comprehensive flight analytics dashboard.

## 👨‍💻 Developer

**Saurabh Yadav**

B.Tech – Computer Science and Engineering

Dr. Ambedkar Institute of Technology for Divyangjan, Kanpur, Uttar Pradesh

- GitHub: https://github.com/Saurabh77-design
- LinkedIn: https://www.linkedin.com/in/saurabh-yadav-3a258b387/
- Email: saura8280@gmail.com

---

*Developed as an academic project to explore real-time data processing, web development, API integration and machine learning.*
