import os
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import StreamingResponse
from .models import Student, ChatRequest
from anyio import to_thread
from .tools import (
    add_student,
    get_student,
    update_student_tool,
    delete_student_tool,
    list_students,
    get_total_students,
    get_students_by_department,
    get_recent_onboarded_students,
    get_active_students_last_7_days,
    send_email
)
from .agent import call_tool, parse_tool_call
import anyio

from openai import OpenAI
import os

api_key = os.getenv("OPENROUTER_API_KEY")
client = OpenAI(base_url="https://openrouter.ai/api/v1", api_key=api_key)





# -------------------- Load Environment --------------------
dotenv_path = os.path.join(os.path.dirname(__file__), ".env")
load_dotenv(dotenv_path)
print("OPENROUTER_API_KEY:", os.getenv("OPENROUTER_API_KEY"))

app = FastAPI(title="AI Campus Admin Agent")

# -------------------- Student CRUD --------------------
@app.post("/students")
async def api_add_student(payload: Student):
    res = await add_student(payload.name, payload.department, payload.email, payload.id)
    return {"status": "ok", "student": res}

@app.get("/students/{student_id}")
async def api_get_student(student_id: str):
    s = await get_student(student_id)
    if not s:
        raise HTTPException(status_code=404, detail="Student not found")
    return s

@app.patch("/students/{student_id}")
async def api_update_student(student_id: str, payload: dict):
    student = await update_student_tool(student_id, payload.get("field"), payload.get("value"))
    if not student:
        raise HTTPException(status_code=404, detail="Student not found")
    return {"modified": student}

@app.delete("/students/{student_id}")
async def api_delete_student(student_id: str):
    cnt = await delete_student_tool(student_id)
    return {"deleted": cnt}

@app.get("/students")
async def api_list_students(limit: int = 100):
    students = await list_students(limit =int(limit))
    return {"students": students}

# -------------------- Analytics --------------------
@app.get("/analytics")
async def analytics():
    total = await get_total_students()
    by_dept = await get_students_by_department()
    recent = await get_recent_onboarded_students(limit=5)
    active_7d = await get_active_students_last_7_days()
    return {
        "total_students": total,
        "students_by_department": by_dept,
        "recent_onboardings": recent,
        "active_students_last_7_days": active_7d
    }

# -------------------- Chat Endpoint --------------------
@app.post("/chat")
async def chat(req: ChatRequest):
    from openai import OpenAI

    user_msg = req.message
    prompt = f"""
You are Campus Admin Agent. If you need to call a tool, output exactly:
TOOL_CALL: {{ "name": "<tool>", "args": [ ... ] }}
Otherwise reply in plain text.
Tools available: add_student, get_student, update_student, delete_student, list_students, get_total_students
User: {user_msg}
"""

    api_key = os.getenv("OPENROUTER_API_KEY")
    if not api_key:
        raise HTTPException(status_code=500, detail="Missing OPENROUTER_API_KEY")

    client = OpenAI(base_url="https://openrouter.ai/api/v1", api_key=api_key)

    try:
        resp = client.chat.completions.create(
            model="deepseek/deepseek-chat",
            messages=[{"role": "user", "content": prompt}]
        )
        text = resp.choices[0].message.content
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"OpenRouter error: {str(e)}")

    tc = parse_tool_call(text)
    if tc:
        toolname = tc.get("name")
        args = tc.get("args", [])
        result = await call_tool(toolname, *args)
        return {"tool_result": result, "raw_model_reply": text}

    return {"reply": text}

# -------------------- Streaming Chat --------------------
@app.post("/chat/stream")
async def chat_stream(request: Request):
    data = await request.json()
    prompt = data.get("message", "")

    async def event_stream():
        def sync_stream():
            # OpenRouter streaming call
            for chunk in client.chat.completions.create(
                model="deepseek/deepseek-chat",
                messages=[{"role": "user", "content": prompt}],
                stream=True
            ):
                # OpenRouter chunks usually have 'message' -> 'content'
                content = chunk.message.get("content") if hasattr(chunk, "message") else None
                yield content

        # Run generator in thread
        for delta_text in await anyio.to_thread.run_sync(lambda: list(sync_stream())):
            if delta_text:
                yield f"data: {delta_text}\n\n"

    return StreamingResponse(event_stream(), media_type="text/event-stream")