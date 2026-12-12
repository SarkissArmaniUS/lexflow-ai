"""One message for "database not running", used by /health and the request error handler."""


def main_db_hint() -> str:
    return ("Database is not reachable. Start PostgreSQL first: "
            "docker compose -f infrastructure/docker/docker-compose.yml up -d")
