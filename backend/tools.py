from datetime import datetime, timedelta
from bson import ObjectId
from .db import get_db
import logging

db = get_db()
students_coll = db.students
activity_coll = db.activity_logs

# -------------------- Helpers --------------------
def serialize_student(student: dict) -> dict:
    if not student:
        return None
    student["_id"] = str(student["_id"])
    return student

# -------------------- Student CRUD --------------------
async def add_student(name, department, email="", student_id=None):
    now = datetime.utcnow()
    if not student_id:
        last_student = await students_coll.find({}).sort("id", -1).limit(1).to_list(length=1)
        if last_student:
            last_id = last_student[0]["id"]  # e.g., "st0012"
            num = int(last_id[2:]) + 1
        else:
            num = 1
        student_id = f"st{num:04d}"

    doc = {
        "name": name,
        "id": student_id,
        "department": department,
        "email": email,
        "joined_at": now,
        "last_active": now
    }
    result = await students_coll.insert_one(doc)
    doc["_id"] = result.inserted_id
    await activity_coll.insert_one({"id": student_id, "ts": now, "action": "created"})
    return serialize_student(doc)

async def get_student(student_id):
    student = await students_coll.find_one({"id": student_id})
    return serialize_student(student)

async def update_student_tool(student_id: str, field: str, value: str):
    update_data = {field: value, "last_active": datetime.utcnow()}
    result = await students_coll.update_one({"id": student_id}, {"$set": update_data})
    if result.modified_count == 0:
        return None
    student = await get_student(student_id)
    return student

async def delete_student_tool(student_id: str):
    result = await students_coll.delete_one({"id": student_id})
    return result.deleted_count

async def list_students(limit=100, department: str = None):
    # Ensure limit is integer
    limit = int(limit)

    query = {}
    if department:
        query["department"] = department

    cursor = students_coll.find(query).sort("joined_at", -1).limit(limit)
    students = [serialize_student(s) async for s in cursor]
    return students

# -------------------- Analytics --------------------
async def get_total_students():
    return await students_coll.count_documents({})

async def get_students_by_department():
    pipeline = [
        {"$group": {"_id": "$department", "count": {"$sum": 1}}},
        {"$project": {"department": "$_id", "count": 1, "_id": 0}}
    ]
    res = await students_coll.aggregate(pipeline).to_list(length=100)
    return {r["department"]: r["count"] for r in res}

async def get_recent_onboarded_students(limit=5):
    cursor = students_coll.find({}).sort("joined_at", -1).limit(limit)
    return [serialize_student(s) async for s in cursor]

async def get_active_students_last_7_days():
    since = datetime.utcnow() - timedelta(days=7)
    pipeline = [
        {"$match": {"ts": {"$gte": since}}},
        {"$group": {"_id": "$id", "last_seen": {"$max": "$ts"}}},
        {"$count": "active_count"}
    ]
    res = await activity_coll.aggregate(pipeline).to_list(length=1)
    if res:
        return res[0].get("active_count", 0)
    return 0

# -------------------- Mock Notification --------------------
async def send_email(student_id, message):
    student = await get_student(student_id)
    logging.info(f"[MOCK EMAIL] To {student.get('email') if student else student_id}: {message}")
    return {"status": "mock_sent", "to": student.get("email") if student else None}
