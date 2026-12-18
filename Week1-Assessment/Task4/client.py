import time
import httpx
from dotenv import load_dotenv
import os

load_dotenv()

CLIENT_ID = os.getenv("OAUTH_CLIENT_ID")
CLIENT_SECRET = os.getenv("OAUTH_CLIENT_SECRET")


def refresh_token(auth_url):
    response = httpx.post(
        auth_url,
        json={
            "grant_type": "client_credentials",
            "client_id": CLIENT_ID,
            "client_secret": CLIENT_SECRET
        },
        timeout=10
    )

    response.raise_for_status()
    return response.json()["access_token"]


def fetch_all(url, auth_url=None, initial_token=None):

    if auth_url is None:
        auth_url = "http://127.0.0.1:8001/token"

    token = initial_token
    page = 1
    per_page = 5
    all_customers = []

    with httpx.Client(timeout=10) as client:

        while True:

            if not token:
                token = refresh_token(auth_url)

            response = client.get(
                url,
                params={"page": page, "per_page": per_page},
                headers={"X-API-Key": token}
            )

            if response.status_code == 401:
                token = refresh_token(auth_url)
                continue

            response.raise_for_status()

            remaining = response.headers.get("X-RateLimit-Remaining")

            if remaining == "0":
                retry_after = float(
                    response.headers.get("Retry-After", "1")
                )
                time.sleep(retry_after)

            data = response.json()
            customers = data["customers"]

            all_customers.extend(customers)

            if len(all_customers) >= data["total"]:
                break

            if not customers:
                break

            page += 1

    return all_customers
