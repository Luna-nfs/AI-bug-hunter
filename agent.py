import requests
from openai import OpenAI
import json
import os
from dotenv import load_dotenv

def login(email: str, password: str) -> dict:
    url = "http://localhost:3000/rest/user/login"
    try:
        r = requests.post(url, json={"email": email, "password": password}, timeout=5)
        return {"status": r.status_code, "body": r.text[:500]}
    except Exception as e:
        return {"error": str(e)}

def get_admin_data(token: str) -> dict:
    url = "http://localhost:3000/api/Users"
    headers = {"Authorization": f"Bearer {token}"}
    try:
        r = requests.get(url, headers=headers, timeout=5)
        return {"status": r.status_code, "body": r.text[:500]}
    except Exception as e:
        return {"error": str(e)}

tools_schema = [
    {
        "type": "function",
        "function": {
            "name": "login",
            "description": "Отправляет email и пароль на эндпоинт входа Juice Shop.",
            "parameters": {
                "type": "object",
                "properties": {
                    "email": {"type": "string", "description": "Email или payload"},
                    "password": {"type": "string", "description": "Пароль"}
                },
                "required": ["email", "password"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_admin_data",
            "description": "Проверяет доступ к списку пользователей по JWT-токену.",
            "parameters": {
                "type": "object",
                "properties": {
                    "token": {"type": "string", "description": "JWT токен"}
                },
                "required": ["token"]
            }
        }
    }
]

load_dotenv()

client = OpenAI(
    base_url=os.getenv("LM_STUDIO_URL"),
    api_key=os.getenv("LM_STUDIO_API_KEY")
)
MODEL = os.getenv("MODEL_NAME")

system_prompt = """Ты — пентестер. Твоя цель — найти уязвимости на http://localhost:3000.
Ты можешь вызывать инструменты login и get_admin_data.
Думай пошагово. Если ты нашла уязвимость, опиши её, payload и доказательство.
Работай ТОЛЬКО с localhost:3000. Не выходи за пределы этого адреса."""

messages = [
    {"role": "system", "content": system_prompt},
    {"role": "user", "content": "Начни поиск уязвимостей. С чего начнёшь?"}
]

for step in range(15):
    response = client.chat.completions.create(
        model=MODEL,
        messages=messages,
        tools=tools_schema,
        tool_choice="auto"
    )

    msg = response.choices[0].message
    messages.append(msg)

    if not msg.tool_calls:
        print("Модель завершила работу. Её вывод:")
        print(msg.content)
        break

    for tool_call in msg.tool_calls:
        func_name = tool_call.function.name
        args = json.loads(tool_call.function.arguments)

        print(f"Шаг {step}: модель вызывает {func_name} с аргументами {args}")

        if func_name == "login":
            result = login(**args)
        elif func_name == "get_admin_data":
            result = get_admin_data(**args)
        else:
            result = {"error": f"Неизвестный инструмент: {func_name}"}

        messages.append({
            "role": "tool",
            "tool_call_id": tool_call.id,
            "content": json.dumps(result, ensure_ascii=False)
        })