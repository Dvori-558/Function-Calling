import os
import logging
from todo_service import TodoService
from typing import Any, Dict, Optional
import re
todo_service = TodoService()
logger = logging.getLogger(__name__)

# JSON-style tool/function schemas
FUNCTIONS_SCHEMA = [
    {
        "name": "get_tasks",
        "description": "Retrieve tasks, optionally filtered by status or type.",
        "parameters": {
            "type": "object",
            "properties": {
                "status": {"type": "string", "description": "Optional status filter (e.g., pending, done)"},
                "type": {"type": "string", "description": "Optional type filter (e.g., work, personal)"},
            },
            "required": []
        },
    },
    {
        "name": "add_task",
        "description": "Add a new task with extended fields.",
        "parameters": {
            "type": "object",
            "properties": {
                "title": {"type": "string"},
                "description": {"type": "string"},
                "type": {"type": "string"},
                "start_date": {"type": "string", "description": "ISO date or free-form date"},
                "end_date": {"type": "string", "description": "ISO date or free-form date"},
                "status": {"type": "string"},
            },
            "required": ["title"]
        }
    },
    {
        "name": "update_task",
        "description": "Update an existing task by id with extended fields.",
        "parameters": {
            "type": "object",
            "properties": {
                "task_id": {"type": "integer"},
                "title": {"type": "string"},
                "description": {"type": "string"},
                "type": {"type": "string"},
                "start_date": {"type": "string"},
                "end_date": {"type": "string"},
                "status": {"type": "string"},
            },
            "required": ["task_id"]
        }
    },
    {
        "name": "delete_task",
        "description": "Delete a task by id.",
        "parameters": {
            "type": "object",
            "properties": {
                "task_id": {"type": "integer"}
            },
            "required": ["task_id"]
        }
    }
]


def _coerce_args(func_name: str, raw: Dict[str, Any]) -> Dict[str, Any]:
    if not raw:
        return {}
    args: Dict[str, Any] = {}
    if func_name == "get_tasks":
        # accept optional filters: status and type
        if "status" in raw:
            args["filter_status"] = raw.get("status")
        if "type" in raw:
            args["filter_type"] = raw.get("type")
        return args

    if func_name == "add_task":
        args["title"] = raw.get("title")
        args["description"] = raw.get("description", "")
        args["type"] = raw.get("type", "general")
        args["start_date"] = raw.get("start_date", "")
        args["end_date"] = raw.get("end_date", "")
        args["status"] = raw.get("status", "pending")
        return args

    if func_name == "update_task":
        if "task_id" not in raw:
            raise ValueError("task_id is required for update_task")
        args["task_id"] = int(raw.get("task_id"))
        for key in ("title", "description", "type", "start_date", "end_date", "status"):
            if key in raw:
                args[key] = raw.get(key)
        return args

    if func_name == "delete_task":
        if "task_id" not in raw:
            raise ValueError("task_id is required for delete_task")
        args["task_id"] = int(raw.get("task_id"))
        return args

    return raw


def _execute_function(name: str, args: Dict[str, Any]) -> Any:
    if name == "get_tasks":
        return todo_service.get_tasks()
    if name == "add_task":
        return todo_service.add_task(title=args.get("title"), description=args.get("description", ""), type=args.get("type", "general"), start_date=args.get("start_date", ""), end_date=args.get("end_date", ""), status=args.get("status", "pending"))
    if name == "update_task":
        return todo_service.update_task(task_id=args.get("task_id"), title=args.get("title"), description=args.get("description"), type=args.get("type"), start_date=args.get("start_date"), end_date=args.get("end_date"), status=args.get("status"))
    if name == "delete_task":
        return todo_service.delete_task(args.get("task_id"))
    raise ValueError(f"Unknown function: {name}")


def _init_gemini_client() -> Optional[Any]:
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key: return None
    try:
        import google.generativeai as genai
        genai.configure(api_key=api_key)
        return genai
    except Exception:
        return None


async def agent(query: str) -> str:
    client = _init_gemini_client()
    system_instruction = "אתה מנהל משימות מועיל. תמיד תגיב בעברית."

    if client is None:
        text = query.lower()

        # List tasks
        if any(k in text for k in ("list", "show", "get", "תציג", "רשימה", "משימות")):
            tasks = todo_service.get_tasks()
            if not tasks: return "רשימת המשימות שלך ריקה."
            lines = [f"{t.get('id')}. {'✅' if t.get('completed') else '⏳'} {t.get('title')}" for t in tasks]
            return "הנה המשימות שלך:\n" + "\n".join(lines)

        # Add task
        if any(k in text for k in ("add", "create", "תוסיף", "הוסף", "הוספת")):
            title = query
            for token in ("add", "create", "תוסיף", "הוסף", "הוספת", "משימה", "את"):
                title = title.replace(token, "")
            title = title.strip(", ").strip()
            if not title: title = "משימה חדשה"
            new = todo_service.add_task(title=title)
            return f"הוספתי את המשימה: {new.get('title')} (מזהה: {new.get('id')})"

        # Update task
        if any(k in text for k in ("update", "edit", "change", "עדכן", "שנה")):
            # מחפש את המספר הראשון שמופיע בטקסט (זה יהיה מזהה המשימה)
            match = re.search(r'\d+', query)
            if not match:
                return "אנא ציין את מספר המשימה שברצונך לעדכן. לדוגמה: 'עדכן משימה 1 לקנות חלב'."

            task_id = int(match.group())
            new_title = query

            # ניקוי מילות המפתח והמספר מתוך המשפט כדי לקבל רק את הכותרת החדשה
            for token in ("update", "edit", "change", "עדכן", "שנה", "את", "משימה", "מספר", "ל", str(task_id)):
                new_title = new_title.replace(token, "")

            new_title = new_title.strip(", ").strip()
            if not new_title:
                return "אנא ציין למה לעדכן את המשימה. לדוגמה: 'עדכן משימה 1 לקנות לחם'."

            result = todo_service.update_task(task_id, new_title)

            # בדיקה האם הפונקציה החזירה שהמשימה לא נמצאה (באנגלית)
            if "not found" in result.lower():
                return f"לא מצאתי משימה מספר {task_id}. אנא בדוק את רשימת המשימות שלך."

            return f"משימה {task_id} עודכנה בהצלחה ל-'{new_title}'."

        # Delete task
        if any(k in text for k in ("delete", "remove", "מחק", "הסר", "למחוק")):
            # מחפש את המספר הראשון שמופיע בטקסט
            match = re.search(r'\d+', query)
            if not match:
                return "אנא ציין את מספר המשימה שברצונך למחוק. לדוגמה: 'מחק את משימה 2'."

            task_id = int(match.group())
            result = todo_service.delete_task(task_id)

            if "not found" in result.lower():
                return f"לא מצאתי משימה מספר {task_id}. ייתכן שהיא כבר נמחקה."

            return f"משימה מספר {task_id} נמחקה בהצלחה!"

        return "לא הצלחתי להבין את הפעולה. נסה 'רשימת משימות' או 'הוסף משימה להכין עוגה'."
    # GEMINI LOGIC
    try:
        model = client.GenerativeModel(
            model_name="llama-3.3-70b-versatile",
            tools=FUNCTIONS_SCHEMA,
            system_instruction=system_instruction
        )

        chat = model.start_chat(history=[])
        response = chat.send_message(query)

        part = response.candidates[0].content.parts[0]

        # Check if model wants to call a function
        if fn := part.function_call:
            args = dict(fn.args)
            cleaned = _coerce_args(fn.name, args)
            result = _execute_function(fn.name, cleaned)

            # Send result back to model for natural language summary
            response = chat.send_message(
                client.protos.Content(
                    parts=[client.protos.Part(
                        function_response=client.protos.FunctionResponse(
                            name=fn.name,
                            response={'result': result}
                        )
                    )]
                )
            )
            return response.text

        return response.text

    except Exception as e:
        logger.exception("Agent error")
        return f"שגיאת סוכן: {e}"
