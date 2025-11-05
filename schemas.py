"""
Database Schemas for Event Management

Each Pydantic model represents a collection in your database.
Model name is converted to lowercase for the collection name:
- Event -> "event"
- Registration -> "registration"

Use these schemas for validation in API endpoints.
"""

from pydantic import BaseModel, Field, EmailStr
from typing import Optional, List
from datetime import datetime

class Event(BaseModel):
    """
    Events collection schema
    Collection name: "event" (lowercase of class name)
    """
    title: str = Field(..., description="Event title")
    description: Optional[str] = Field(None, description="Short description")
    date: Optional[datetime] = Field(None, description="Event date and time")
    location: Optional[str] = Field(None, description="Event location")
    capacity: Optional[int] = Field(None, ge=1, description="Maximum participants")
    tags: Optional[List[str]] = Field(default_factory=list, description="Event tags")
    registrations_count: int = Field(0, ge=0, description="Number of registrations")

class Registration(BaseModel):
    """
    Registrations collection schema
    Collection name: "registration"
    """
    event_id: str = Field(..., description="ID of the event")
    name: str = Field(..., description="Participant name")
    email: EmailStr = Field(..., description="Participant email")
    role: str = Field("participant", description="Role of registrant")
