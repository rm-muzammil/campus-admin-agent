# backend/models.py
from pydantic import BaseModel, EmailStr, Field
from typing import Optional, List
from datetime import datetime

class Student(BaseModel):
    id: Optional[str] = Field(None, alias="_id")  # ✅ Safe name, still maps to MongoDB's `_id`
    name: str
    student_id: str = Field(..., alias="id")      # This stays the same
    department: str
    email: EmailStr
    joined_at: Optional[datetime] = None
    last_active: Optional[datetime] = None

    class Config:
        populate_by_name = True  # ✅ allows using both "id" and "_id"
        json_encoders = {
            datetime: lambda v: v.isoformat() if v else None  # ISO format for dates
        }

class UpdateField(BaseModel):
    field: str
    value: str

class ChatRequest(BaseModel):
    user_id: Optional[str] = None
    message: str

class AnalyticsResponse(BaseModel):
    total_students: int
    students_by_department: dict
    recent_onboardings: List[dict]
