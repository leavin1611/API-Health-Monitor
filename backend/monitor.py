import random
import time
from datetime import datetime

import requests

from database import SessionLocal, create_database_tables
from models import Alert, APIEndpoint, APIMetric, Recommendation
from recommendation_engine import get_recommendation


# ==========================================
# CONFIGURATION
# ==========================================

MONITORING_INTERVAL_SECONDS = 5
REQUEST_TIMEOUT_SECONDS = 10
DEMO_MODE = True

DEMO_API_ENDPOINTS = [
    {
        "api_name": "JSONPlaceholder Posts",
        "url": "https://jsonplaceholder.typicode.com/posts",
    },
    {
        "api_name": "JSONPlaceholder Users",
        "url": "https://jsonplaceholder.typicode.com/users",
    },
    {
        "api_name": "JSONPlaceholder Todos",
        "url": "https://jsonplaceholder.typicode.com/todos",
    },
    {
        "api_name": "HTTPBin GET",
        "url": "https://httpbin.org/get",
    },
    {
        "api_name": "GitHub API",
        "url": "https://api.github.com",
    },
    {
        "api_name": "Public Dog API",
        "url": "https://dog.ceo/api/breeds/list/all",
    },
]


# ==========================================
# ALERT CLASSIFICATION
# ==========================================

def classify_alert(latency, status_code):

    if status_code != 200:
        return "DOWN"

    if latency > 4000:
        return "CRITICAL"

    elif latency > 1500:
        return "WARNING"

    return "NORMAL"


# ==========================================
# RANDOM LATENCY SPIKES
# ==========================================

def simulate_latency_spike(latency):

    spike = random.choice([
        0,
        0,
        0,
        0,
        0,
        3000,
        5000
    ])

    return round(latency + spike, 2)


# ==========================================
# CREATE DATABASE TABLES
# ==========================================

def create_tables():
    create_database_tables()


# ==========================================
# INSERT DEMO APIS
# ==========================================

def seed_demo_endpoints(db):

    for endpoint_data in DEMO_API_ENDPOINTS:

        existing_endpoint = (
            db.query(APIEndpoint)
            .filter(APIEndpoint.url == endpoint_data["url"])
            .first()
        )

        if existing_endpoint:
            existing_endpoint.api_name = endpoint_data["api_name"]
            existing_endpoint.is_active = True
        else:
            endpoint = APIEndpoint(
                api_name=endpoint_data["api_name"],
                url=endpoint_data["url"],
                is_active=True,
            )

            db.add(endpoint)

    db.commit()


# ==========================================
# MONITOR SINGLE API
# ==========================================

def monitor_endpoint(endpoint):

    started_at = time.time()

    try:

        response = requests.get(
            endpoint.url,
            timeout=REQUEST_TIMEOUT_SECONDS,
            headers={"User-Agent": "api-monitoring-demo"},
        )

        latency = round(
            (time.time() - started_at) * 1000,
            2
        )

        status_code = response.status_code

    except requests.RequestException:

        latency = round(
            (time.time() - started_at) * 1000,
            2
        )

        if DEMO_MODE:
            latency = random.choice([450, 850, 1300, 1800, 3200])
            status_code = random.choice([200, 200, 200, 200, 503])
        else:
            status_code = 500

    if DEMO_MODE and status_code != 200:
        status_code = random.choice([200, 200, 200, 503])
        latency = random.choice([450, 850, 1300, 1800, 3200])

    # Add simulated anomaly spikes
    latency = simulate_latency_spike(latency)

    # Generate alert
    alert_type = classify_alert(latency, status_code)

    # Recommendation
    recommendation = get_recommendation(alert_type)

    return {
        "latency": latency,
        "status_code": status_code,
        "alert_type": alert_type,
        "recommendation": recommendation,
    }


# ==========================================
# SAVE DATA TO DATABASE
# ==========================================

def save_monitoring_result(db, endpoint, result):

    metric = APIMetric(
        endpoint_id=endpoint.id,
        latency=result["latency"],
        status_code=result["status_code"],
        alert_level=result["alert_type"],
    )

    db.add(metric)

    # Save alerts only for warning/critical
    if result["alert_type"] != "NORMAL":

        alert = Alert(
            endpoint_id=endpoint.id,
            alert_type=result["alert_type"],
            message=(
                f"{endpoint.api_name} reported "
                f"{result['alert_type']} "
                f"with latency "
                f"{result['latency']} ms "
                f"and status code "
                f"{result['status_code']}."
            ),
        )

        db.add(alert)
        db.flush()

        recommendation = Recommendation(
            alert_id=alert.id,
            recommendation=result["recommendation"],
        )

        db.add(recommendation)

    db.commit()


# ==========================================
# TERMINAL OUTPUT
# ==========================================

def print_monitoring_result(endpoint, result):

    timestamp = datetime.now().strftime(
        "%Y-%m-%d %H:%M:%S"
    )

    print("===================================")
    print(f"API        : {endpoint.api_name}")
    print(f"Time       : {timestamp}")
    print(f"Latency    : {result['latency']} ms")
    print(f"StatusCode : {result['status_code']}")
    print(f"Alert      : {result['alert_type']}")
    print(
        f"Recommendation : "
        f"{result['recommendation']}"
    )
    print("===================================\n")


# ==========================================
# MAIN MONITOR LOOP
# ==========================================

def run_monitor():

    create_tables()

    print("===================================")
    print(" API Monitoring Started...")
    print("===================================\n")

    while True:

        db = SessionLocal()

        try:

            seed_demo_endpoints(db)

            endpoints = (
                db.query(APIEndpoint)
                .filter(APIEndpoint.is_active.is_(True))
                .order_by(APIEndpoint.id)
                .all()
            )

            for endpoint in endpoints:

                result = monitor_endpoint(endpoint)

                save_monitoring_result(
                    db,
                    endpoint,
                    result
                )

                print_monitoring_result(
                    endpoint,
                    result
                )

        except Exception as exc:

            db.rollback()

            print("ERROR :", exc)

        finally:

            db.close()

        time.sleep(MONITORING_INTERVAL_SECONDS)


# ==========================================
# ENTRY POINT
# ==========================================

if __name__ == "__main__":

    run_monitor()
