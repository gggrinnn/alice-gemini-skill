import os
from flask import Flask, request, jsonify
from google import genai

app = Flask(__name__)
client = genai.Client(api_key=os.environ.get("GEMINI_API_KEY"))

SYSTEM_PROMPT = (
    "Ты голосовой помощник внутри умной колонки. Отвечай кратко, емко и по делу, "
    "без длинных списков, сложных символов, таблиц и разметки Markdown, "
    "так как твой текст будет озвучен синтезатором речи."
)

sessions = {}

@app.route("/", methods=["GET"])
@app.route("/webhook", methods=["GET"])
def index():
    return "Alice Gemini Bridge on Vercel is running!"

@app.route("/webhook", methods=["POST"])
def webhook():
    data = request.json
    session_id = data["session"]["session_id"]
    user_text = data["request"].get("original_utterance", "").strip()

    if data["session"]["new"] or not user_text:
        sessions[session_id] = []
        return build_response("Привет! Я на связи. О чем спросишь?")

    if user_text.lower() in ["хватит", "выход", "пока", "стоп"]:
        sessions.pop(session_id, None)
        return build_response("До связи!", end_session=True)

    history = sessions.get(session_id, [])
    history.append(f"Пользователь: {user_text}")
    prompt = f"{SYSTEM_PROMPT}\n\n" + "\n".join(history[-6:]) + "\nАссистент:"

    try:
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt,
        )
        answer = response.text.replace("*", "").replace("#", "").strip()
        
        if len(answer) > 1000:
            answer = answer[:997] + "..."
            
        history.append(f"Ассистент: {answer}")
        sessions[session_id] = history
    except Exception as e:
        answer = f"Ошибка нейросети: {str(e)[:100]}"

    return build_response(answer)

def build_response(text, end_session=False):
    return jsonify({
        "response": {
            "text": text,
            "tts": text,
            "end_session": end_session
        },
        "version": "1.0"
    })
