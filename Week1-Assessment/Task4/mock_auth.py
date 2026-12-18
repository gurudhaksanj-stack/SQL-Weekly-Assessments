import os
import secrets
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from dotenv import load_dotenv

load_dotenv()

app = FastAPI(title="Mock OAuth Server")


class TokenRequest(BaseModel):
    grant_type: str
    client_id: str
    client_secret: str


@app.post("/token")
def create_token(data: TokenRequest):

    if data.grant_type != "client_credentials":
        raise HTTPException(status_code=400, detail="Invalid grant type")

    if data.client_id != os.getenv("OAUTH_CLIENT_ID"):
        raise HTTPException(status_code=401, detail="Invalid client ID")

    if data.client_secret != os.getenv("OAUTH_CLIENT_SECRET"):
        raise HTTPException(status_code=401, detail="Invalid client secret")

    return {
        "access_token": os.getenv("API_KEY"),
        "token_type": "bearer",
        "expires_in": 3600
    }
