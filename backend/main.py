from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from sqlalchemy.orm import Session

from database import create_database_tables, get_db
from models import Alert, APIEndpoint, APIMetric, Recommendation


app = FastAPI(title="AI-Powered API Monitoring System")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class EndpointCreate(BaseModel):
    api_name: str
    url: str


@app.on_event("startup")
def startup():
    create_database_tables()


def calculate_health_score(metrics):
    if not metrics:
        return 100

    score = 100
    for metric in metrics:
        if metric.alert_level == "WARNING":
            score -= 5
        elif metric.alert_level == "CRITICAL":
            score -= 15
        elif metric.alert_level == "DOWN":
            score -= 25

    return max(score, 0)


@app.get("/health")
def health():
    return {
        "status": "healthy",
        "service": "api-monitoring-backend",
    }


@app.get("/metrics")
def get_metrics(db: Session = Depends(get_db)):
    metrics = (
        db.query(APIMetric, APIEndpoint)
        .join(APIEndpoint, APIMetric.endpoint_id == APIEndpoint.id)
        .order_by(APIMetric.created_at.desc())
        .limit(100)
        .all()
    )

    return [
        {
            "id": metric.id,
            "endpoint_id": endpoint.id,
            "api_name": endpoint.api_name,
            "url": endpoint.url,
            "latency": metric.latency,
            "status_code": metric.status_code,
            "alert_level": metric.alert_level,
            "created_at": metric.created_at,
        }
        for metric, endpoint in metrics
    ]


@app.get("/alerts")
def get_alerts(db: Session = Depends(get_db)):
    alerts = (
        db.query(Alert, APIEndpoint)
        .join(APIEndpoint, Alert.endpoint_id == APIEndpoint.id)
        .order_by(Alert.created_at.desc())
        .limit(100)
        .all()
    )

    return [
        {
            "id": alert.id,
            "endpoint_id": endpoint.id,
            "api_name": endpoint.api_name,
            "alert_type": alert.alert_type,
            "severity": alert.alert_type,
            "message": alert.message,
            "created_at": alert.created_at,
        }
        for alert, endpoint in alerts
    ]


@app.get("/recommendations")
def get_recommendations(db: Session = Depends(get_db)):
    recommendations = (
        db.query(Recommendation, Alert, APIEndpoint)
        .join(Alert, Recommendation.alert_id == Alert.id)
        .join(APIEndpoint, Alert.endpoint_id == APIEndpoint.id)
        .order_by(Recommendation.created_at.desc())
        .limit(100)
        .all()
    )

    return [
        {
            "id": recommendation.id,
            "alert_id": alert.id,
            "endpoint_id": endpoint.id,
            "api_name": endpoint.api_name,
            "alert_type": alert.alert_type,
            "recommendation": recommendation.recommendation,
            "created_at": recommendation.created_at,
        }
        for recommendation, alert, endpoint in recommendations
    ]


@app.get("/endpoints")
def get_endpoints(db: Session = Depends(get_db)):
    endpoints = db.query(APIEndpoint).order_by(APIEndpoint.id).all()

    return [
        {
            "id": endpoint.id,
            "api_name": endpoint.api_name,
            "url": endpoint.url,
            "is_active": endpoint.is_active,
            "created_at": endpoint.created_at,
        }
        for endpoint in endpoints
    ]


@app.get("/health-score")
def get_health_score(db: Session = Depends(get_db)):
    endpoints = db.query(APIEndpoint).order_by(APIEndpoint.id).all()
    response = []

    for endpoint in endpoints:
        recent_metrics = (
            db.query(APIMetric)
            .filter(APIMetric.endpoint_id == endpoint.id)
            .order_by(APIMetric.created_at.desc())
            .limit(20)
            .all()
        )

        response.append(
            {
                "endpoint_id": endpoint.id,
                "api_name": endpoint.api_name,
                "health_score": calculate_health_score(recent_metrics),
                "samples": len(recent_metrics),
            }
        )

    return response


@app.get("/incidents")
def get_incident_timeline(db: Session = Depends(get_db)):
    incidents = (
        db.query(Alert, APIEndpoint, Recommendation)
        .join(APIEndpoint, Alert.endpoint_id == APIEndpoint.id)
        .outerjoin(Recommendation, Recommendation.alert_id == Alert.id)
        .order_by(Alert.created_at.desc())
        .limit(100)
        .all()
    )

    return [
        {
            "alert_id": alert.id,
            "endpoint_id": endpoint.id,
            "api_name": endpoint.api_name,
            "alert_type": alert.alert_type,
            "message": alert.message,
            "recommendation": (
                recommendation.recommendation if recommendation else None
            ),
            "created_at": alert.created_at,
        }
        for alert, endpoint, recommendation in incidents
    ]


@app.post("/endpoints")
def create_endpoint(payload: EndpointCreate, db: Session = Depends(get_db)):
    endpoint = APIEndpoint(
        api_name=payload.api_name,
        url=payload.url,
        is_active=True,
    )
    db.add(endpoint)
    db.commit()
    db.refresh(endpoint)

    return {
        "id": endpoint.id,
        "api_name": endpoint.api_name,
        "url": endpoint.url,
        "is_active": endpoint.is_active,
        "created_at": endpoint.created_at,
    }
