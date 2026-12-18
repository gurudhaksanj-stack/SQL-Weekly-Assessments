import os
import hmac
import hashlib
import json
from typing import Optional

from fastapi import FastAPI, Depends, HTTPException, Header, Query, Request, BackgroundTasks
from pydantic import BaseModel, EmailStr, ConfigDict
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from database import Base, engine, get_db
from models import Customer

from dotenv import load_dotenv

load_dotenv()

API_KEY = os.getenv("API_KEY")
WEBHOOK_SECRET = os.getenv("WEBHOOK_SECRET")

app = FastAPI(title="Task 4 Secured Customer API")

Base.metadata.create_all(bind=engine)


# API KEY AUTHENTICATION
def verify_api_key(x_api_key: Optional[str] = Header(default=None)):
    if not x_api_key:
        raise HTTPException(status_code=401, detail="API key missing")

    if not hmac.compare_digest(x_api_key, API_KEY or ""):
        raise HTTPException(status_code=403, detail="Invalid API key")

    return True


# REQUEST SCHEMAS
class CustomerCreate(BaseModel):
    name: str
    email: EmailStr


class CustomerUpdate(BaseModel):
    name: str
    email: EmailStr


class CustomerResponse(BaseModel):
    id: int
    name: str
    email: str

    model_config = ConfigDict(from_attributes=True)


# CREATE CUSTOMER
@app.post(
    "/customers",
    response_model=CustomerResponse,
    status_code=201,
    dependencies=[Depends(verify_api_key)]
)
def create_customer(data: CustomerCreate, db: Session = Depends(get_db)):

    existing = db.query(Customer).filter(
        Customer.email == str(data.email)
    ).first()

    if existing:
        raise HTTPException(status_code=409, detail="Customer already exists")

    customer = Customer(
        name=data.name,
        email=str(data.email)
    )

    db.add(customer)

    try:
        db.commit()
        db.refresh(customer)
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Customer already exists")

    return customer


# GET ALL CUSTOMERS WITH PAGINATION
@app.get(
    "/customers",
    dependencies=[Depends(verify_api_key)]
)
def get_customers(
    page: int = Query(default=1, ge=1),
    per_page: int = Query(default=5, ge=1, le=100),
    db: Session = Depends(get_db)
):

    offset = (page - 1) * per_page

    total = db.query(Customer).count()

    customers = (
        db.query(Customer)
        .order_by(Customer.id)
        .offset(offset)
        .limit(per_page)
        .all()
    )

    return {
        "page": page,
        "per_page": per_page,
        "total": total,
        "customers": customers
    }


# GET CUSTOMER BY ID
@app.get(
    "/customers/{customer_id}",
    response_model=CustomerResponse,
    dependencies=[Depends(verify_api_key)]
)
def get_customer(customer_id: int, db: Session = Depends(get_db)):

    customer = db.query(Customer).filter(
        Customer.id == customer_id
    ).first()

    if not customer:
        raise HTTPException(status_code=404, detail="Customer not found")

    return customer


# UPDATE CUSTOMER
@app.put(
    "/customers/{customer_id}",
    response_model=CustomerResponse,
    dependencies=[Depends(verify_api_key)]
)
def update_customer(
    customer_id: int,
    data: CustomerUpdate,
    db: Session = Depends(get_db)
):

    customer = db.query(Customer).filter(
        Customer.id == customer_id
    ).first()

    if not customer:
        raise HTTPException(status_code=404, detail="Customer not found")

    duplicate = db.query(Customer).filter(
        Customer.email == str(data.email),
        Customer.id != customer_id
    ).first()

    if duplicate:
        raise HTTPException(status_code=409, detail="Email already exists")

    customer.name = data.name
    customer.email = str(data.email)

    try:
        db.commit()
        db.refresh(customer)
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Email already exists")

    return customer


# DELETE CUSTOMER
@app.delete(
    "/customers/{customer_id}",
    dependencies=[Depends(verify_api_key)]
)
def delete_customer(customer_id: int, db: Session = Depends(get_db)):

    customer = db.query(Customer).filter(
        Customer.id == customer_id
    ).first()

    if not customer:
        raise HTTPException(status_code=404, detail="Customer not found")

    db.delete(customer)
    db.commit()

    return {"message": "Customer deleted successfully"}


# WEBHOOK
@app.post("/webhooks/order-events")
async def order_webhook(
    request: Request,
    background_tasks: BackgroundTasks,
    x_signature: Optional[str] = Header(default=None)
):

    body = await request.body()

    if not x_signature:
        raise HTTPException(status_code=401, detail="Missing signature")

    expected = hmac.new(
        WEBHOOK_SECRET.encode(),
        body,
        hashlib.sha256
    ).hexdigest()

    if not hmac.compare_digest(expected, x_signature):
        raise HTTPException(status_code=401, detail="Invalid signature")

    background_tasks.add_task(process_webhook, body)

    return {"message": "Webhook accepted"}


def process_webhook(body: bytes):
    try:
        event = json.loads(body.decode())
        print("Webhook event processed:", event)
    except Exception:
        pass


@app.get("/")
def root():
    return {"message": "Task 4 API is running"}
