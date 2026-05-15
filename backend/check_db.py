import sqlite3
from pathlib import Path


DB_PATH = Path(__file__).resolve().parent / "api_monitoring.db"
TABLES = [
    "api_endpoints",
    "api_metrics",
    "alerts",
    "recommendations",
]


def main():
    if not DB_PATH.exists():
        print(f"Database file not found: {DB_PATH}")
        return

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    tables = cursor.execute(
        "SELECT name FROM sqlite_master WHERE type = 'table' ORDER BY name"
    ).fetchall()

    print(f"Database connected: {DB_PATH}")
    print("Tables:", ", ".join(table[0] for table in tables))
    print("\nRow counts:")

    for table in TABLES:
        count = cursor.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
        print(f"- {table}: {count}")

    print("\nDemo endpoints:")
    endpoints = cursor.execute(
        "SELECT id, api_name, url, is_active FROM api_endpoints ORDER BY id"
    ).fetchall()

    for endpoint in endpoints:
        active_label = "active" if endpoint[3] else "inactive"
        print(f"- {endpoint[0]} | {endpoint[1]} | {active_label} | {endpoint[2]}")

    print("\nLatest metrics:")
    metrics = cursor.execute(
        """
        SELECT e.api_name, m.latency, m.status_code, m.alert_level, m.created_at
        FROM api_metrics m
        JOIN api_endpoints e ON e.id = m.endpoint_id
        ORDER BY m.created_at DESC
        LIMIT 10
        """
    ).fetchall()

    for metric in metrics:
        print(
            f"- {metric[4]} | {metric[0]} | "
            f"{metric[1]} ms | {metric[2]} | {metric[3]}"
        )

    conn.close()


if __name__ == "__main__":
    main()
