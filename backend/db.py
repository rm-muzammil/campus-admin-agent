# backend/db.py
from motor.motor_asyncio import AsyncIOMotorClient
import os
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    MONGODB_URI: str = "mongodb+srv://rm:rm@campusadminagent.hmojcsl.mongodb.net/?retryWrites=true&w=majority&appName=campusAdminAgent"
    DB_NAME: str = "campus_admin"
    class Config:
        env_file = ".env"

settings = Settings()

_client = None
def get_client():
    global _client
    if _client is None:
        _client = AsyncIOMotorClient(settings.MONGODB_URI)
    return _client

def get_db():
    return get_client()[settings.DB_NAME]
