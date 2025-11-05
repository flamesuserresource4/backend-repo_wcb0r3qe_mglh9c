import os
from datetime import datetime
from typing import List, Optional

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from bson import ObjectId

from database import db, create_document, get_documents
from schemas import Event as EventSchema, Registration as RegistrationSchema

app = FastAPI(title="Event Management API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def serialize_doc(doc: dict) -> dict:
    d = {**doc}
    _id = d.pop("_id", None)
    if _id is not None:
        d["id"] = str(_id)
    # Convert datetimes to isoformat
    for k, v in list(d.items()):
        if isinstance(v, datetime):
            d[k] = v.isoformat()
    return d


@app.get("/")
def read_root():
    return {"message": "Event Management Backend Running"}


@app.get("/test")
def test_database():
    response = {
        "backend": "✅ Running",
        "database": "❌ Not Available",
        "database_url": None,
        "database_name": None,
        "connection_status": "Not Connected",
        "collections": []
    }
    try:
        if db is not None:
            response["database"] = "✅ Connected & Working"
            response["database_url"] = "✅ Set" if os.getenv("DATABASE_URL") else "❌ Not Set"
            response["database_name"] = db.name
            response["connection_status"] = "Connected"
            response["collections"] = db.list_collection_names()
        else:
            response["database"] = "⚠️ Available but not initialized"
    except Exception as e:
        response["database"] = f"❌ Error: {str(e)[:80]}"
    return response


# -------------------------
# Event Management Endpoints
# -------------------------

class CreateEventBody(BaseModel):
    title: str
    description: Optional[str] = None
    date: Optional[datetime] = None
    location: Optional[str] = None
    capacity: Optional[int] = None
    tags: Optional[List[str]] = []


@app.post("/events")
def create_event(body: CreateEventBody):
    event = EventSchema(
        title=body.title,
        description=body.description,
        date=body.date,
        location=body.location,
        capacity=body.capacity,
        tags=body.tags or [],
        registrations_count=0,
    )
    event_id = create_document("event", event)
    doc = db["event"].find_one({"_id": ObjectId(event_id)})
    return serialize_doc(doc)


@app.get("/events")
def list_events():
    docs = get_documents("event")
    # sort by date ascending, then title
    docs_sorted = sorted(
        docs,
        key=lambda d: (
            d.get("date") if isinstance(d.get("date"), datetime) else datetime.max,
            d.get("title", "")
        )
    )
    return [serialize_doc(d) for d in docs_sorted]


@app.get("/events/most-popular")
def most_popular_event():
    docs = list(db["event"].find())
    if not docs:
        return {"message": "No events yet"}
    most = max(docs, key=lambda d: d.get("registrations_count", 0))
    return serialize_doc(most)


class RegisterBody(BaseModel):
    name: str
    email: str
    role: str = "participant"


@app.post("/events/{event_id}/register")
def register_for_event(event_id: str, body: RegisterBody):
    # validate event exists
    try:
        oid = ObjectId(event_id)
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid event id")
    event = db["event"].find_one({"_id": oid})
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")

    reg = RegistrationSchema(event_id=event_id, name=body.name, email=body.email, role=body.role)
    create_document("registration", reg)

    db["event"].update_one({"_id": oid}, {"$inc": {"registrations_count": 1}, "$set": {"updated_at": datetime.utcnow()}})

    updated = db["event"].find_one({"_id": oid})
    return {"status": "ok", "event": serialize_doc(updated)}


@app.get("/events/{event_id}")
def get_event(event_id: str):
    try:
        oid = ObjectId(event_id)
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid event id")
    event = db["event"].find_one({"_id": oid})
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    return serialize_doc(event)


if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("PORT", 8000))
    uvicorn.run(app, host="0.0.0.0", port=port)
