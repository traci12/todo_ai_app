from flask import Flask, render_template, request, jsonify
from flask_sqlalchemy import SQLAlchemy
from models import db, Category, List, Task
from ai_agent import TaskMaster
from datetime import datetime
import json
from dotenv import load_dotenv
import openai
import io

load_dotenv()

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///tasks.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db.init_app(app)

ai = TaskMaster()

with app.app_context():
    db.create_all()

conversation_history = []

@app.route("/stt", methods=["POST"])
def stt():
    audio_file = request.files["audio"]  # FileStorage
    # Wrap in BytesIO
    audio_bytes = io.BytesIO(audio_file.read())

    # Pass as a tuple: (filename, fileobj, content_type)
    transcript = openai.audio.transcriptions.create(
        model="whisper-1",
        file=("recording.wav", audio_bytes, "audio/wav")
    )

    return jsonify({"transcript": transcript.text})

@app.route("/")
def index():
    tasks = Task.query.all()
    table_tasks = [
        {"id": t.id, "title": t.title, "description": t.description,
         "priority": t.priority, "deadline": t.deadline.isoformat() if t.deadline else None,
         "status": t.status, "list": t.list.name, "category": t.list.category.name}
        for t in tasks
    ]
    return render_template("chat.html", conversation=conversation_history, table_tasks=table_tasks)

@app.route("/send", methods=["POST"])
def send_message():
    user_message = request.json.get("message")
    global conversation_history

    tasks = Task.query.all()
    tasks_list = [
        {"id": t.id, "title": t.title, "priority": t.priority,
         "deadline": t.deadline.isoformat() if t.deadline else None,
         "status": t.status, "list": t.list.name, "category": t.list.category.name}
        for t in tasks
    ]

    ai_response_raw = ai.chat(user_message, tasks_list)
    conversation_history.append({"role": "user", "content": user_message})

    ai_response_text = ai_response_raw
    try:
        start = ai_response_raw.find("{")
        end = ai_response_raw.rfind("}") + 1
        action_json = ai_response_raw[start:end]
        action = json.loads(action_json)

        if isinstance(action, dict) and "action" in action:
            act_type = action["action"]

            if act_type == "create":
                category_name = action.get("category", "Default")
                category = Category.query.filter_by(name=category_name).first()
                if not category:
                    category = Category(name=category_name)
                    db.session.add(category)
                    db.session.commit()

                list_name = action.get("list_name", "Default")
                task_list_db = List.query.filter_by(name=list_name, category_id=category.id).first()
                if not task_list_db:
                    task_list_db = List(name=list_name, category_id=category.id)
                    db.session.add(task_list_db)
                    db.session.commit()

                task_data = action["task"]
                deadline = None
                if task_data.get("deadline"):
                    try:
                        deadline = datetime.fromisoformat(task_data["deadline"])
                    except:
                        pass

                task = Task(
                    title=task_data["title"],
                    description=task_data.get("description"),
                    priority=task_data.get("priority", "Medium"),
                    deadline=deadline,
                    status=task_data.get("status", "Pending"),
                    list_id=task_list_db.id
                )
                db.session.add(task)
                db.session.commit()

            elif act_type == "update":
                task_data = action["task"]
                task = Task.query.get(task_data["id"])
                if task:
                    # Update all fields
                    if "title" in task_data:
                        task.title = task_data["title"]
                    if "description" in task_data:
                        task.description = task_data["description"]
                    if "priority" in task_data:
                        task.priority = task_data["priority"]
                    if "deadline" in task_data and task_data["deadline"]:
                        try:
                            task.deadline = datetime.fromisoformat(task_data["deadline"])
                        except:
                            pass
                    if "status" in task_data:
                        task.status = task_data["status"]

                    if "list" in task_data or "category" in task_data:
                        category_name = task_data.get("category", task.list.category.name)
                        category = Category.query.filter_by(name=category_name).first()
                        if not category:
                            category = Category(name=category_name)
                            db.session.add(category)
                            db.session.commit()

                        list_name = task_data.get("list", task.list.name)
                        task_list_db = List.query.filter_by(name=list_name, category_id=category.id).first()
                        if not task_list_db:
                            task_list_db = List(name=list_name, category_id=category.id)
                            db.session.add(task_list_db)
                            db.session.commit()

                        task.list_id = task_list_db.id

                    db.session.commit()

            elif act_type == "delete":
                task_data = action["task"]
                task = Task.query.get(task_data["id"])
                if task:
                    db.session.delete(task)
                    db.session.commit()

            ai_response_text = action.get("message", ai_response_raw)

    except (json.JSONDecodeError, ValueError):
        pass

    conversation_history.append({"role": "ai", "content": ai_response_text})

    tasks = Task.query.all()
    table_tasks = [
        {"id": t.id, "title": t.title, "description": t.description,
         "priority": t.priority, "deadline": t.deadline.isoformat() if t.deadline else None,
         "status": t.status, "list": t.list.name, "category": t.list.category.name}
        for t in tasks
    ]

    return jsonify({"ai_message": ai_response_text, "tasks": table_tasks, "conversation": conversation_history})

if __name__ == "__main__":
    app.run(debug=True)
