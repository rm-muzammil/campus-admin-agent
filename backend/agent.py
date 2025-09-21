import json
from typing import Any
from .tools import (
    add_student,
    get_student,
    list_students,
    get_total_students,
    update_student_tool,
    delete_student_tool
)

TOOLS = {
    "add_student": add_student,
    "get_student": get_student,
    "list_students": list_students,
    "get_total_students": get_total_students,
    "update_student": update_student_tool,
    "delete_student": delete_student_tool
}

async def call_tool(tool_name: str, *args, **kwargs) -> Any:
    """
    Safely call a tool with both args and kwargs.
    Converts limit to int for list_students if necessary.
    """
    tool = TOOLS.get(tool_name)
    if not tool:
        raise ValueError(f"Tool {tool_name} not found")

    # Special handling for list_students
    if tool_name == "list_students":
        # Support department filtering from kwargs or positional args
        if args:
            # if first arg is a string, treat as department
            if isinstance(args[0], str):
                kwargs["department"] = args[0]
                args = args[1:]
        # ensure limit is int
        if "limit" in kwargs:
            try:
                kwargs["limit"] = int(kwargs["limit"])
            except Exception:
                kwargs["limit"] = 100
        elif args:
            try:
                kwargs["limit"] = int(args[0])
                args = args[1:]
            except Exception:
                kwargs["limit"] = 100

    return await tool(*args, **kwargs)


def parse_tool_call(text: str):
    """
    Parse TOOL_CALL JSON from LLM response.
    Example:
    TOOL_CALL: {"name":"add_student","args":["John","CS","john@example.com","st0001"], "kwargs":{"limit":10}}
    """
    if "TOOL_CALL:" in text:
        js = text.split("TOOL_CALL:", 1)[1].strip()
        try:
            return json.loads(js)
        except Exception:
            return None
    return None
