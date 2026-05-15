RECOMMENDATION_MAPPING = {
    "NORMAL": "System operating normally",
    "WARNING": "Retry request with exponential backoff",
    "CRITICAL": "Enable cache fallback or circuit breaker",
    "DOWN": "Switch to backup provider immediately",
}


def get_recommendation(alert_type):
    return RECOMMENDATION_MAPPING.get(alert_type, "Monitor system health")
