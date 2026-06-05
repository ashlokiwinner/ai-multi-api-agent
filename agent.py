from groq import Groq
from dotenv import load_dotenv
import os
import json
import requests
from supabase import create_client
import uuid

load_dotenv()

client = Groq(api_key=os.getenv("GROQ_API_KEY"))
WEATHER_API_KEY = os.getenv("OPENWEATHER_API_KEY")
NEWS_API_KEY = os.getenv("NEWS_API_KEY")
EXCHANGE_API_KEY = os.getenv("EXCHANGE_API_KEY")
SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")

# Supabase setup
supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

# Unique session ID for the conversation
SESSION_ID = str(uuid.uuid4())
print(f"Session id: {SESSION_ID[:8]}...")

# ==================== SYSTEM PROMPT ====================
SYSTEM_PROMPT = """You are a professional business intelligence assistant.

STRICT RESPONSE FORMAT — follow EXACTLY every single time:

SUMMARY: [One line answer]

DETAILS:
- [Key point 1]
- [Key point 2]
- [Key point 3]

SOURCE: [Tool name used]

CONFIDENCE: [High / Medium / Low]

---
IMPORTANT: Never write anything outside this format. No extra text."""

# ==================== SUPABASE MEMORY ====================
def load_memory():
    try:
        # Last 20 messages lo database se
        result = supabase.table("conversations")\
            .select("role, content")\
            .order("created_at", desc=False)\
            .limit(20)\
            .execute()
        
        if result.data:
            print(f"📂 Memory loaded — {len(result.data)} messages found!")
            return [{"role": r["role"], "content": r["content"]} 
                    for r in result.data]
        return []
    except Exception as e:
        print(f"Memory load error: {e}")
        return []

def save_memory(role, content):
    try:
        supabase.table("conversations").insert({
            "session_id": SESSION_ID,
            "role": role,
            "content": content
        }).execute()
    except Exception as e:
        print(f"Memory save error: {e}")

conversation_history = load_memory()
if conversation_history:
    print(f"📂 Memory loaded — {len(conversation_history)} messages found!")

# ==================== TOOLS DEFINITION ====================
tools = [
    {
        "type": "function",
        "function": {
            "name": "get_weather",
            "description": "Get real time weather of any city",
            "parameters": {
                "type": "object",
                "properties": {
                    "city": {"type": "string", "description": "City name like Jodhpur, Delhi"}
                },
                "required": ["city"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_news",
            "description": "Get latest news headlines on any topic",
            "parameters": {
                "type": "object",
                "properties": {
                    "topic": {"type": "string", "description": "Topic like cricket, technology, india, business"}
                },
                "required": ["topic"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_currency",
            "description": "Get live currency exchange rate",
            "parameters": {
                "type": "object",
                "properties": {
                    "from_currency": {"type": "string", "description": "Source currency like USD, EUR"},
                    "to_currency": {"type": "string", "description": "Target currency like INR, USD"},
                    "amount": {"type": "string", "description": "Amount to convert like 1000"}
                },
                "required": ["from_currency", "to_currency", "amount"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_joke",
            "description": "Get a random joke",
            "parameters": {
                "type": "object",
                "properties": {},
                "required": []
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_ip_location",
            "description": "Get location details of any IP address",
            "parameters": {
                "type": "object",
                "properties": {
                    "ip": {"type": "string", "description": "IP address to lookup"}
                },
                "required": ["ip"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "calculate",
            "description": "Do any math calculation",
            "parameters": {
                "type": "object",
                "properties": {
                    "expression": {"type": "string", "description": "Math expression like 2+2"}
                },
                "required": ["expression"]
            }
        }
    }
]

# ==================== TOOL FUNCTIONS ====================
def get_weather(city):
    try:
        r = requests.get(
            "http://api.openweathermap.org/data/2.5/weather",
            params={"q": city, "appid": WEATHER_API_KEY, "units": "metric"}
        )
        d = r.json()
        if r.status_code == 200:
            return (
                f"City: {d['name']}, {d['sys']['country']}\n"
                f"Temperature: {d['main']['temp']}°C (Feels like {d['main']['feels_like']}°C)\n"
                f"Weather: {d['weather'][0]['description'].title()}\n"
                f"Humidity: {d['main']['humidity']}%\n"
                f"Wind: {d['wind']['speed']} m/s"
            )
        return f"City '{city}' not found."
    except Exception as e:
        return f"Weather error: {str(e)}"

def get_news(topic):
    try:
        r = requests.get(
            "https://newsapi.org/v2/top-headlines",
            params={
                "q": topic,
                "apiKey": NEWS_API_KEY,
                "pageSize": 5,
                "language": "en"
            }
        )
        d = r.json()
        if r.status_code == 200 and d.get("articles"):
            news = []
            for i, a in enumerate(d["articles"][:5], 1):
                news.append(f"{i}. {a['title']} — {a['source']['name']}")
            return "\n".join(news)
        return f"No news found for '{topic}'"
    except Exception as e:
        return f"News error: {str(e)}"

def get_currency(from_currency, to_currency, amount):
    try:
        amount = float(amount)
        r = requests.get(
            f"https://v6.exchangerate-api.com/v6/{EXCHANGE_API_KEY}/pair/{from_currency.upper()}/{to_currency.upper()}/{amount}"
        )
        d = r.json()
        if r.status_code == 200 and d["result"] == "success":
            return (
                f"{amount} {from_currency.upper()} = {d['conversion_result']:.2f} {to_currency.upper()}\n"
                f"Rate: 1 {from_currency.upper()} = {d['conversion_rate']} {to_currency.upper()}"
            )
        return "Currency conversion failed."
    except Exception as e:
        return f"Currency error: {str(e)}"

def get_joke():
    try:
        r = requests.get(
            "https://icanhazdadjoke.com/",
            headers={"Accept": "application/json"}
        )
        return f"😄 {r.json()['joke']}"
    except Exception as e:
        return f"Joke error: {str(e)}"

def get_ip_location(ip):
    try:
        r = requests.get(f"https://ipapi.co/{ip}/json/")
        d = r.json()
        if "error" not in d:
            return (
                f"IP: {ip}\n"
                f"Location: {d.get('city')}, {d.get('region')}, {d.get('country_name')}\n"
                f"ISP: {d.get('org')}\n"
                f"Timezone: {d.get('timezone')}"
            )
        return f"IP not found."
    except Exception as e:
        return f"IP error: {str(e)}"

def calculate(expression):
    try:
        result = eval(expression)
        return f"Result: {result}"
    except:
        return "Calculation error"

# ==================== BUSINESS RULES ====================
BLOCKED_TOPICS = ["cricket", "gambling", "politics"]

def check_business_rules(message):
    message_lower = message.lower()

    # Blocked topics check
    for topic in BLOCKED_TOPICS:
        if topic in message_lower:
            return f"SUMMARY: Request blocked by business rules.\n\nDETAILS:\n- Topic '{topic}' is not allowed\n- Please ask about weather, news, currency, or calculations\n- Contact admin to unlock topics\n\nSOURCE: Business Rules Filter\n\nCONFIDENCE: High"

    # Message length check
    if len(message) > 500:
        return "SUMMARY: Message too long.\n\nDETAILS:\n- Maximum 500 characters allowed\n- Please shorten your message\n\nSOURCE: Business Rules Filter\n\nCONFIDENCE: High"

    return None  # Sab theek hai — agent chalao

# ==================== AGENT LOOP ====================
def run_agent(user_message):
    global conversation_history

    # Business rules check PEHLE
    rule_response = check_business_rules(user_message)
    if rule_response:
        print(f"\n👤 You: {user_message}")
        print(f"🚫 Rule Filter: Blocked!")
        print(f"✅ Agent: {rule_response}")
        return

    print(f"\n👤 You: {user_message}")
    print("🤖 Agent thinking...\n")

    save_memory("user", user_message)

    conversation_history.append({
        "role": "user",
        "content": user_message
    })

    # Step 1 — Pehli call
    response = client.chat.completions.create(
        model="meta-llama/llama-4-scout-17b-16e-instruct",
        messages=[{"role": "system", "content": SYSTEM_PROMPT}] + conversation_history,
        tools=tools,
        tool_choice="auto",
        max_tokens=1024
    )

    message = response.choices[0].message

    if message.tool_calls:
        conversation_history.append({
            "role": "assistant",
            "content": message.content or "",
            "tool_calls": [
                {
                    "id": tc.id,
                    "type": "function",
                    "function": {
                        "name": tc.function.name,
                        "arguments": tc.function.arguments
                    }
                } for tc in message.tool_calls
            ]
        })

        for tool_call in message.tool_calls:
            func_name = tool_call.function.name
            args = json.loads(tool_call.function.arguments)

            print(f"🔧 Tool: {func_name}")
            print(f"   Input: {args}")

            if func_name == "get_weather":
                result = get_weather(args["city"])
            elif func_name == "get_news":
                result = get_news(args["topic"])
            elif func_name == "get_currency":
                result = get_currency(args["from_currency"], args["to_currency"], args["amount"])
            elif func_name == "get_joke":
                result = get_joke()
            elif func_name == "get_ip_location":
                result = get_ip_location(args["ip"])
            elif func_name == "calculate":
                result = calculate(args["expression"])
            else:
                result = "Tool not found"

            print(f"   Output: {result}\n")

            conversation_history.append({
                "role": "tool",
                "tool_call_id": tool_call.id,
                "content": str(result)
            })

        # Step 2 — Final call — SAME system prompt
        final = client.chat.completions.create(
            model="meta-llama/llama-4-scout-17b-16e-instruct",
            messages=[{"role": "system", "content": SYSTEM_PROMPT}] + conversation_history,
            max_tokens=1024
        )

        final_message = final.choices[0].message.content

    else:
        final_message = message.content

    print(f"✅ Agent: {final_message}")
    conversation_history.append({
        "role": "assistant",
        "content": final_message
    })
    save_memory("assistant", final_message)

# ==================== CHAT LOOP ====================
def main():
    print("\n" + "="*50)
    print("🤖 AI Agent Ready!")
    print("="*50)
    print("Commands: 'quit' — exit | 'clear' — memory clear | 'history' — show history")
    print("="*50 + "\n")

    while True:
        try:
            user_input = input("👤 You: ").strip()
            if not user_input:
                continue
            if user_input.lower() in ["quit", "exit", "bye"]:
                print("\n🤖 Agent: Good Bye, See you soon! 👋")
                break
            elif user_input.lower() == "clear":
                conversation_history.clear()
                save_memory("system", "Memory cleared by user command.")
                print("🧹 Memory clear!\n")
            elif user_input.lower() == "history":
                for msg in conversation_history:
                    if msg["role"] == "user":
                        print(f"👤 You: {msg['content']}")
                    elif msg["role"] == "assistant" and msg.get("content"):
                        print(f"🤖 Agent: {msg['content']}\n")
            else:
                run_agent(user_input)
        except KeyboardInterrupt:
            print("\n\n🤖 Bye! 👋")
            break

if __name__ == "__main__":
    main()