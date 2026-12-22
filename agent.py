import requests
from openai import OpenAI
import json
import os
from dotenv import load_dotenv

def login(email: str, password: str) -> dict: # return: dict, input: email and password 
    url = "http://localhost:3000/rest/user/login"
    try: 
        r = requests.post(url, json={"email": email, "password": password}, timeout=5) # site url rest/user/login F12 Network, dict email password, time in seconds of max silence. 
        return {"status": r.status_code, "body": r.text[:500]} #output dict: {(keys: index): status: st_code and body: first 500 symbols to don't overload context}
    except Exception as e: # if any of errors, then:
        return {"error": str(e)} # then return this error
    '''
    expected output, like:
    {
    "status": 200,
    "body": '{"authentication":{"token":"eyJhbGciOi...'
    }
    '''

def get_admin_data(token: str) -> dict: # the same, but function have only one attribute token
    url = "http://localhost:3000/api/Users" #api/Users for admin in the most cases
    headers = {"Authorization": f"Bearer {token}"} # The brave knight “Bearer” delivered the token to Sir “Verification” at the “Authorization” post, and his token must be verified to see if it is suitable for proceeding further into the castle to the beautiful princess “users’s API”.
    try:
        r = requests.get(url, headers=headers, timeout=5) # I'm an admin with my token, get me what on this page with users api
        return {"status": r.status_code, "body": r.text[:500]} # return dict with st_code and first 500 symbols
    except Exception as e:
        return {"error": str(e)} # same like in login()

tools_schema = [ # what AI can use
    {
        "type": "function", # AI, I told you, what this is function
        "function": {
            "name": "login", # name is login
            "description": "Отправляет email и пароль на эндпоинт входа Juice Shop.", # and what this do
            "parameters": {
                "type": "object", # AI, I told you, what this is object
                "properties": {
                    "email": {"type": "string", "description": "Email или payload"}, # and you should write str email or payload like "'OR 1=1--"
                    "password": {"type": "string", "description": "Пароль"} # the same, but in password rule
                },
                "required": ["email", "password"] # email and password to work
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
                    "token": {"type": "string", "description": "JWT токен"} # If the AI was worthy of passing the sing in page with login(), it can, of its own accord, take the user’s API.
                },
                "required": ["token"] # token to work
            }
        }
    }
]

load_dotenv()

client = OpenAI( # method to get AI to interact to us
    base_url=os.getenv("LM_STUDIO_URL"),
    api_key=os.getenv("LM_STUDIO_API_KEY")
)
MODEL = os.getenv("MODEL_NAME") # what AI we use

system_prompt = """Ты — пентестер. Твоя цель — найти уязвимости на http://localhost:3000.
Ты можешь вызывать инструменты login и get_admin_data.
Думай пошагово. Если ты нашла уязвимость, опиши её, payload и доказательство.
Работай ТОЛЬКО с localhost:3000. Не выходи за пределы этого адреса.""" # just prompt

messages = [
    {"role": "system", "content": system_prompt}, # system prompt
    {"role": "user", "content": "Начни поиск уязвимостей. С чего начнёшь?"} # our prompt
] # combined prompts

#    --- BRAIN ---
for step in range(15):
    response = client.chat.completions.create(
        model=MODEL, 
        messages=messages, # what send to AI
        tools=tools_schema, # what tools AI can use
        tool_choice="auto" # AI decide
    ) 
    '''
    expected output from AI, like:
    {
  "choices": [
    {
      "message": {
        "role": "assistant",
        "content": null,
        "tool_calls": [
          {
            "id": "call_98765",
            "type": "function",
            "function": {
              "name": "login",
              "arguments": "{\"email\": \"admin@gmail.com\", \"password\": \"1234\"}"
            }
          }
        ]
      }
    }
  ]
}
    '''
#     ---END BRAIN---

    msg = response.choices[0].message # get response from model, first in position(there's only one), message is answer from our AI
    messages.append(msg) # append for our context, to don't repeat the same 

    if not msg.tool_calls: # if tool_calls empty then
        print("Модель завершила работу. Её вывод:")
        print(msg.content) #Access to the user list has been obtained, status 200, vulnerability confirmed.
        break 

    for tool_call in msg.tool_calls: # watch what in tool_calls
        func_name = tool_call.function.name # get what function model decide to use
        args = json.loads(tool_call.function.arguments) # load and save our arguments from json, to code, exactly as a dict 

        print(f"Шаг {step}: модель вызывает {func_name} с аргументами {args}")

        if func_name == "login": # if AI ask us to use function login()
            result = login(**args) # save result of our result, can we sign in or not, ** unpacks a dictionary into named arguments by keys.
        elif func_name == "get_admin_data": # if AI ask us to use function get_admin_data()
            result = get_admin_data(**args) # the same what in login if
        else:
            result = {"error": f"Неизвестный инструмент: {func_name}"} # if AI fool us and type an non‑existent function name

        messages.append({ 
            "role": "tool",
            "tool_call_id": tool_call.id, 
            "content": json.dumps(result, ensure_ascii=False) # result from dict in a json string, ensure_ascii=False keeps Russian readable instead of \uXXXX
        })