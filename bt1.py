from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from typing import Optional, List
from enum import Enum

app = FastAPI()

class CarrierStatus(str, Enum):
    ACTIVE = "ACTIVE"
    INACTIVE = "INACTIVE"
    SUSPENDED = "SUSPENDED"

class Shift(str, Enum):
    MORNING = "MORNING"
    AFTERNOON = "AFTERNOON"
    NIGHT = "NIGHT"

class CarrierCreate(BaseModel):
    code: str
    name: str = Field(min_length=3)
    max_weight_capacity: int = Field(gt=0)
    status: CarrierStatus

class CarrierUpdate(BaseModel):
    code: str
    name: str = Field(min_length=3)
    max_weight_capacity: int = Field(gt=0)
    status: CarrierStatus

class Carrier(CarrierCreate):
    id: int

class ShipmentCreate(BaseModel):
    carrier_id: int
    order_reference: str
    total_weight: int = Field(gt=0)
    dispatch_date: str
    shift: Shift

class Shipment(ShipmentCreate):
    id: int

carriers: List[dict] = [
    {"id": 1, "code": "GHN", "name": "Giao Hang Nhanh", "max_weight_capacity": 5000, "status": "ACTIVE"},
    {"id": 2, "code": "GHTK", "name": "Giao Hang Tiet Kiem", "max_weight_capacity": 3000, "status": "ACTIVE"},
    {"id": 3, "code": "VTP", "name": "Viettel Post", "max_weight_capacity": 10000, "status": "SUSPENDED"}
]

shipments: List[dict] = [
    {
        "id": 1,
        "carrier_id": 1,
        "order_reference": "ORD-2026-001",
        "total_weight": 4200,
        "dispatch_date": "2026-07-01",
        "shift": "MORNING"
    }
]


def get_carrier_or_404(carrier_id: int):
    for c in carriers:
        if c["id"] == carrier_id:
            return c
    raise HTTPException(status_code=404, detail="Carrier not found")


@app.post("/carriers", response_model=Carrier, status_code=201)
def create_carrier(payload: CarrierCreate):
    for c in carriers:
        if c["code"] == payload.code:
            raise HTTPException(status_code=400, detail="Code already exists")
    new_id = max([c["id"] for c in carriers], default=0) + 1
    new_carrier = {"id": new_id, **payload.dict()}
    carriers.append(new_carrier)
    return new_carrier


@app.get("/carriers", response_model=List[Carrier])
def list_carriers(
    keyword: Optional[str] = None,
    status: Optional[CarrierStatus] = None,
    min_weight: Optional[int] = None
):
    result = carriers
    if keyword:
        kw = keyword.lower()
        result = [c for c in result if kw in c["code"].lower() or kw in c["name"].lower()]
    if status:
        result = [c for c in result if c["status"] == status]
    if min_weight is not None:
        result = [c for c in result if c["max_weight_capacity"] >= min_weight]
    return result


@app.get("/carriers/{carrier_id}", response_model=Carrier)
def get_carrier(carrier_id: int):
    return get_carrier_or_404(carrier_id)


@app.put("/carriers/{carrier_id}", response_model=Carrier)
def update_carrier(carrier_id: int, payload: CarrierUpdate):
    carrier = get_carrier_or_404(carrier_id)
    for c in carriers:
        if c["code"] == payload.code and c["id"] != carrier_id:
            raise HTTPException(status_code=400, detail="Code already exists")
    carrier.update(payload.dict())
    return carrier


@app.delete("/carriers/{carrier_id}", status_code=204)
def delete_carrier(carrier_id: int):
    carrier = get_carrier_or_404(carrier_id)
    carriers.remove(carrier)
    return None


@app.post("/shipments", response_model=Shipment, status_code=201)
def create_shipment(payload: ShipmentCreate):
    carrier = None
    for c in carriers:
        if c["id"] == payload.carrier_id:
            carrier = c
            break
    if carrier is None:
        raise HTTPException(status_code=400, detail="Carrier not found")
    if carrier["status"] != "ACTIVE":
        raise HTTPException(status_code=400, detail="Carrier is not active")
    if payload.total_weight > carrier["max_weight_capacity"]:
        raise HTTPException(status_code=400, detail="Total weight exceeds carrier max capacity")
    for s in shipments:
        if s["carrier_id"] == payload.carrier_id and s["dispatch_date"] == payload.dispatch_date and s["shift"] == payload.shift:
            raise HTTPException(status_code=400, detail="Carrier already has a shipment scheduled for this date and shift")
    new_id = max([s["id"] for s in shipments], default=0) + 1
    new_shipment = {"id": new_id, **payload.dict()}
    shipments.append(new_shipment)
    return new_shipment


@app.get("/shipments", response_model=List[Shipment])
def list_shipments():
    return shipments