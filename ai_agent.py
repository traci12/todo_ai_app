import os
from dotenv import load_dotenv
import openai
import json

load_dotenv()
openai.api_key = os.getenv("OPENAI_API_KEY")

class TaskMaster:
    def __init__(self):
        self.name = "TaskMaster"

    def chat(self, user_message, tasks):
        """
        Returns AI response with actionable JSON AND human-readable message.
        Handles create, update, delete, display tasks, and normal chat.
        """
        tasks_json = json.dumps(tasks)

        messages = [
            {
                "role": "system",
                "content": f"""
You are TaskMaster, an AI assistant managing tasks.
When creating, updating, deleting, or displaying tasks, respond in JSON including a "message" field explaining the action in plain English.

JSON format examples:

- Create task:
{{
    "action": "create",
    "task": {{
        "title": "...",
        "description": "...",
        "priority": "Medium",
        "deadline": "YYYY-MM-DDTHH:MM",
        "status": "Pending"
    }},
    "list_name": "...",
    "category": "...",
    "message": "Task '...' created in list '...' under category '...'."
}}

- Update task:
{{
    "action": "update",
    "task": {{
        "id": 1,
        "status": "Complete"
    }},
    "message": "Task 1 has been marked as Complete."
}}

- Delete task:
{{
    "action": "delete",
    "task": {{
        "id": 1
    }},
    "message": "Task 1 has been deleted."
}}

- Display tasks:
{{
    "action": "display",
    "tasks": [...],
    "message": "Here are your current tasks:"
}}

For regular chat not related to tasks, respond in plain text.

Current tasks: {tasks_json}
"""
            },
            {"role": "user", "content": user_message}
        ]

        response = openai.chat.completions.create(
            model="gpt-4",
            messages=messages,
            temperature=0.2
        )

        return response.choices[0].message.content
