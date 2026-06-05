from groq import Groq
from dotenv import load_dotenv
import os
import json
import requests

load_dotenv()

client = Groq(api_key=os.getenv("GROQ_API_KEY"))
MENU_FILE = "menu.json"
RULES = "rules.json"
MEMORY_FILE = "conversation_memory.json"

# ==================== MEMORY ====================
def load_memory():
    if os.path.exists(MEMORY_FILE):
        with open(MEMORY_FILE, "r") as f:
            return json.load(f)
    return []

def save_memory(history):
    with open(MEMORY_FILE, "w") as f:
        json.dump(history, f, indent=2, ensure_ascii=False)

# ==================== LOAD MENU ITEMS ====================
def load_menu():
    if os.path.exists(MENU_FILE):
        with open(MENU_FILE, "r") as f:
            return json.load(f)
    return []

# ==================== LOAD BUSINESS RULES ====================
def load_business_rules():
    if os.path.exists(RULES):
        with open(RULES, "r") as f:
            return json.load(f)
    return []

conversation_history = load_memory()
if conversation_history:
    print(f"📂 Memory loaded — {len(conversation_history)} messages found!")

# ==================== SYSTEM PROMPT ====================
SYSTEM_PROMPT = """You are the AI assistant for Cafe Jodhpur restaurant ONLY.

            YOU CAN ONLY HELP WITH:
            - Menu information — use get_menu tool
            - Dish availability — use check_menu tool  
            - Table booking — use book_table tool
            - Reservation check — use check_availability tool
            - Food recommendations — use get_recommendation tool

            YOU CANNOT HELP WITH:
            - Weather information
            - News or politics
            - Currency or finance
            - Anything not related to Cafe Jodhpur

            If asked anything outside restaurant — respond EXACTLY:
            "Main sirf Cafe Jodhpur ke baare mein madad kar sakta hoon. 
            Kya aap menu, booking, ya recommendations chahte hain?"

            STRICT RESPONSE FORMAT:
            ORDER SUMMARY: [One line answer]
            AVAILABILITY: [Yes / No / Maybe]
            PRICE: [Rs. amount or N/A]
            ACTION: [What will happen next]

            NEVER write outside this format."""



# ==================== TOOLS DEFINITION ====================
tools = [
    {
        "type": "function",
        "function": {
            "name": "get_menu",
            "description": "Get the current menu items available at the restaurant.",
            "parameters": {
                "type": "object",
                "properties": {}
            }
        },
        
    },
    {
        "type": "function",
        "function": {
            "name": "check_availability",
            "description": "Check the availability of the restaurant for a given date and time.",
            "parameters": {
                "type": "object",
                "properties": {
                    "date": {"type": "string", "description": "Date to check availability (YYYY-MM-DD)."},
                    "time": {"type": "string", "description": "Time to check availability (HH:MM)."}
                },
                "required": ["date", "time"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "book_table",
            "description": "Make a reservation at the restaurant.",
            "parameters": {
            "type": "object",
            "properties": {
                "name": {"type": "string", "description": "Name of the person making the reservation."},
                "date": {"type": "string", "description": "Date of the reservation (YYYY-MM-DD)."},
                "time": {"type": "string", "description": "Time of the reservation (HH:MM)."},
                "party_size": {"type": "integer", "description": "Number of people for the reservation."}
                },
            "required": ["name", "date", "time", "party_size"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "check_menu",
            "description": "Check if a specific dish is available in the menu.",
            "parameters": {
                "type": "object",
            "properties": {
                "dish_name": {"type": "string", "description": "Name of the dish to check."}
            },
            "required": ["dish_name"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_recommendation",
            "description": "Get a restaurant recommendation based on user preferences.",
        "parameters": {
            "type": "object",
            "properties": {
                "cuisine": {"type": "string", "description": "Preferred cuisine type."},
                "price_range": {"type": "string", "description": "Preferred price range (e.g., $, $$, $$$)."},
                "location": {"type": "string", "description": "Preferred location or neighborhood."}
            },
            "required": []
            }
        }
    }
]

# ==================== TOOL FUNCTIONS ====================
def get_menu():
    menu = load_menu()
    if not menu:
        return "The menu is currently unavailable."
    available = [item for item in menu if item["available"]]
    unavailable = [item for item in menu if not item["available"]]
    result = "🍽️ Cafe Jodhpur — Today's Menu:\n\n"
    result += "AVAILABLE:\n"
    for item in available:
        result += f"  ✅ {item['name']} — Rs.{item['price']}\n"
    if unavailable:
        result += "\nUNAVAILABLE TODAY:\n"
        for item in unavailable:
            result += f"  ❌ {item['name']}\n"
    return result

def check_menu(dish_name):
    menu = load_menu()
    for item in menu:
        if item["name"].lower() == dish_name.lower():
            status = "available" if item["available"] else "not available today"
            return (
                f"Dish: {item['name']}\n"
                f"Price: Rs.{item['price']}\n"
                f"Status: {status}\n"
                f"Description: {item['description']}"
            )
    return f"Sorry, '{dish_name}' is not on our menu."

def check_availability(date, time):
    # Simulate availability check (for demo purposes, we assume the restaurant is available)
    return f"The restaurant is available on {date} at {time}."  

def book_table(name, date, time, party_size):
    # Simulate booking (for demo purposes, we assume the booking is successful)
    return f"Table booked successfully for {name} on {date} at {time} for {party_size} people."

def get_recommendation(cuisine=None, price_range=None, location=None):
    # Simulate recommendation (for demo purposes, we return a static recommendation)
    recommendation = "I recommend trying our signature dish, the Jodhpur Special Thali, which offers a variety of flavors and is priced at $$."
    if cuisine:
        recommendation += f" It features {cuisine} cuisine."
    if price_range:
        recommendation += f" It falls within your preferred price range of {price_range}."
    if location:
        recommendation += f" It's located in the heart of {location}."
    return recommendation



# ==================== BUSINESS RULES ====================
BLOCKED_TOPICS = load_business_rules()[0]["blocked_topics"] if load_business_rules() else []
TIMING_RESTRICTIONS = load_business_rules()[0]["timing_restrictions"] if load_business_rules() else {}
MAX_MESSAGE_LENGTH = load_business_rules()[0]["max_message_length"] if load_business_rules() else 500
MAX_GUESTS_PER_DAY = load_business_rules()[0]["max_guests_per_day"] if load_business_rules() else 100

def check_business_rules(message):
    message_lower = message.lower()

    # Blocked topics check
    for topic in BLOCKED_TOPICS:
        if topic in message_lower:
            return f"SUMMARY: Request blocked by business rules.\n\nDETAILS:\n- Topic '{topic}' is not allowed\n- Please ask about restaurant services\n- Contact admin to unlock topics\n\nSOURCE: Business Rules Filter\n\nCONFIDENCE: High"

    # Message length check
    if len(message) > 500:
        return f"SUMMARY: Message too long.\n\nDETAILS:\n- Maximum {MAX_MESSAGE_LENGTH} characters allowed\n- Please shorten your message\n\nSOURCE: Business Rules Filter\n\nCONFIDENCE: High"

    return None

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

    print("🤖 Agent thinking...\n")

    # User message enhanced karo
    enhanced_message = user_message
    if any(word in user_message.lower() for word in ["menu", "food", "items", "dishes"]):
        enhanced_message = f"{user_message} (Use get_menu tool to fetch real menu data)"
    elif any(word in user_message.lower() for word in ["available", "availability", "book", "reserve", "table"]):
        enhanced_message = f"{user_message} (Use appropriate restaurant tool)"

    conversation_history.append({
        "role": "user",
        "content": enhanced_message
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

            if func_name == "get_menu":
                result = get_menu()
            elif func_name == "check_availability":
                result = check_availability(args["date"], args["time"])
            elif func_name == "book_table":
                result = book_table(args["name"], args["date"], args["time"], args["party_size"])
            elif func_name == "check_menu":
                result = check_menu(args["dish_name"])
            elif func_name == "get_recommendation":
                result = get_recommendation(
                    args.get("cuisine"), 
                    args.get("price_range"), 
                    args.get("location"))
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
    save_memory(conversation_history)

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
                save_memory(conversation_history)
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





