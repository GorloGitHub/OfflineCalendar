from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import date
from uuid import UUID, uuid4
import json
import os

# --- Pydantic Models ---
class EventCreate(BaseModel):
    title: str
    event_date: date
    description: str

class Event(EventCreate):
    id: UUID = Field(default_factory=uuid4)

class EventUpdate(BaseModel):
    title: Optional[str] = None
    event_date: Optional[date] = None
    description: Optional[str] = None

# --- Database Functions ---
DB_FILE = "events.json"

def load_database() -> List[Event]:
    if not os.path.exists(DB_FILE):
        initial_event = Event(title="Team Meeting", event_date=date(2024, 1, 1), description="Weekly sync-up.")
        save_database([initial_event])
        return [initial_event]
    with open(DB_FILE, "r") as f:
        try:
            events_raw = json.load(f)
            return [Event(**event) for event in events_raw]
        except json.JSONDecodeError:
            return [] # Return empty list if JSON is invalid

def save_database(events: List[Event]):
    with open(DB_FILE, "w") as f:
        json.dump([event.model_dump(mode="json") for event in events], f, indent=4)

# --- FastAPI App ---
app = FastAPI()

# Load the database on startup
events_db = load_database()

# --- API Endpoints ---
@app.get("/events", response_model=List[Event])
async def get_events():
    """Retrieve all events."""
    return events_db

@app.post("/events", response_model=Event)
async def create_event(event_data: EventCreate):
    """Add a new event."""
    new_event = Event(**event_data.model_dump())
    events_db.append(new_event)
    events_db.sort(key=lambda x: x.event_date)
    save_database(events_db)
    return new_event

@app.put("/events/{event_id}", response_model=Event)
async def update_event(event_id: UUID, event_update: EventUpdate):
    """Update an event."""
    for i, event in enumerate(events_db):
        if event.id == event_id:
            update_data = event_update.model_dump(exclude_unset=True)
            updated_event = event.copy(update=update_data)
            events_db[i] = updated_event
            events_db.sort(key=lambda x: x.event_date)
            save_database(events_db)
            return updated_event
    raise HTTPException(status_code=404, detail="Event not found")

@app.delete("/events/{event_id}", response_model=dict)
async def delete_event(event_id: UUID):
    """Delete an event."""
    global events_db
    events_db = [event for event in events_db if event.id != event_id]
    save_database(events_db)
    return {"message": "Event deleted successfully"}

# --- Static Files and Root Endpoint ---
if not os.path.exists("static"):
    os.makedirs("static")

if not os.path.exists("static/index.html"):
    with open("static/index.html", "w") as f:
        f.write("<!DOCTYPE html><html><head><title>Calendar</title></head><body>Loading...</body></html>")

app.mount("/static", StaticFiles(directory="static"), name="static")

@app.get("/")
async def read_root():
    """Serve the index.html file."""
    return FileResponse('static/index.html')
