import os
import json
import random
import string
import logging
import datetime
import hashlib
from flask import Flask, request
from telegram import Bot, Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Dispatcher, CommandHandler, MessageHandler, Filters, CallbackQueryHandler
import openai
from langdetect import detect
import io

# Enable logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Get environment variables
BOT_TOKEN = os.environ.get("BOT_TOKEN")
OPENAI_KEY = os.environ.get("OPENAI_KEY")

if not BOT_TOKEN or not OPENAI_KEY:
    raise ValueError("BOT_TOKEN and OPENAI_KEY must be set in environment variables")

# Initialize bot and Flask
bot = Bot(token=BOT_TOKEN)
dp = Dispatcher(bot, None, workers=4)
app = Flask(__name__)

# Configure OpenAI
openai.api_key = OPENAI_KEY

# Store user data
user_sessions = {}

# ========== AI CODE GENERATOR ==========

def generate_code(prompt, language="python"):
    """Generate code using AI"""
    try:
        response = openai.ChatCompletion.create(
            model="gpt-3.5-turbo",
            messages=[
                {"role": "system", "content": f"You are an expert {language} developer. Generate clean, working code with comments."},
                {"role": "user", "content": f"Write {language} code for: {prompt}"}
            ],
            max_tokens=1500,
            temperature=0.7
        )
        return response.choices[0].message.content
    except Exception as e:
        logger.error(f"Code generation error: {e}")
        return f"// Error generating code\n// {str(e)}"

def generate_explanation(topic):
    """Generate detailed explanation"""
    try:
        response = openai.ChatCompletion.create(
            model="gpt-3.5-turbo",
            messages=[
                {"role": "system", "content": "You are a teacher. Explain topics in simple words."},
                {"role": "user", "content": f"Explain: {topic}"}
            ],
            max_tokens=800
        )
        return response.choices[0].message.content
    except:
        return f"Explanation for: {topic}"

# ========== PANEL GENERATOR ==========

def generate_panel(panel_type, game=None):
    """Generate panel/mod menu details"""
    
    panels = {
        "bgmi": {
            "name": "🎮 BGMI MOD MENU v3.2",
            "features": [
                "✅ Aimbot + ESP + Wallhack",
                "✅ No Recoil + Magic Bullet",
                "✅ Speed Hack + Fly Hack",
                "✅ Anti-Ban Protection",
                "✅ HWID Spoofer Included"
            ],
            "key": "BGMI-" + "-".join([''.join(random.choices(string.ascii_uppercase + string.digits, k=4)) for _ in range(4)]),
            "status": "🟢 Working 100%",
            "antiban": "✅ Undetected"
        },
        "pubg": {
            "name": "🔫 PUBG MOD MENU v2.8",
            "features": [
                "✅ Aimbot with Prediction",
                "✅ Wallhack + ESP",
                "✅ No Grass + Anti-Recoil",
                "✅ Teleport Kill",
                "✅ 100% Safe"
            ],
            "key": "PUBG-" + "-".join([''.join(random.choices(string.ascii_uppercase + string.digits, k=4)) for _ in range(4)]),
            "status": "🟢 Working",
            "antiban": "✅ Undetected"
        },
        "loader": {
            "name": "🚀 PREMIUM LOADER v1.5",
            "features": [
                "✅ HWID Spoofer",
                "✅ DLL Injector",
                "✅ Memory Bypass",
                "✅ Anti-Debug",
                "✅ Custom Protection"
            ],
            "key": "LOADER-" + "-".join([''.join(random.choices(string.ascii_uppercase + string.digits, k=4)) for _ in range(4)]),
            "status": "🟢 Active",
            "antiban": "✅ Fully Protected"
        },
        "freefire": {
            "name": "🔥 FREE FIRE MOD v4.0",
            "features": [
                "✅ Aimbot + Headshot",
                "✅ Wallhack + ESP",
                "✅ Unlimited Diamonds (Visual)",
                "✅ Speed Hack",
                "✅ Anti-Ban"
            ],
            "key": "FF-" + "-".join([''.join(random.choices(string.ascii_uppercase + string.digits, k=4)) for _ in range(3)]),
            "status": "🟢 Working",
            "antiban": "✅ Safe"
        },
        "codm": {
            "name": "⚡ CODM MOD MENU v1.9",
            "features": [
                "✅ Aimbot + No Recoil",
                "✅ Wallhack + ESP",
                "✅ Speed Hack",
                "✅ Unlock All Camos",
                "✅ Anti-Ban"
            ],
            "key": "CODM-" + "-".join([''.join(random.choices(string.ascii_uppercase + string.digits, k=4)) for _ in range(3)]),
            "status": "🟢 Working",
            "antiban": "✅ Undetected"
        }
    }
    
    if game and game in panels:
        return panels[game]
    elif panel_type in panels:
        return panels[panel_type]
    else:
        return panels["loader"]

# ========== KEY GENERATOR ==========

def generate_key(prefix="VIP", length=16):
    """Generate random key"""
    chars = string.ascii_uppercase + string.digits
    segments = []
    for i in range(4):
        segments.append(''.join(random.choices(chars, k=4)))
    return f"{prefix}-" + "-".join(segments)

# ========== FILE GENERATOR ==========

def create_text_file(content, filename):
    """Create text file for download"""
    file_obj = io.BytesIO()
    file_obj.write(content.encode())
    file_obj.seek(0)
    return file_obj, f"{filename}.txt"

# ========== GREETING ==========

def get_greeting(name, text):
    t = text.lower()
    if any(w in t for w in ["salam", "assalamualaikum"]):
        return f"Assalamualaikum {name} bhai 🌙"
    if any(w in t for w in ["namaste", "pranam"]):
        return f"Namaste {name} ji 🙏"
    return f"Hello {name}! 👋"

# ========== COMMAND HANDLERS ==========

def start(update, context):
    """Handle /start command"""
    name = update.effective_user.first_name
    
    keyboard = [
        [InlineKeyboardButton("🎮 BGMI MOD", callback_data='bgmi'),
         InlineKeyboardButton("🔫 PUBG MOD", callback_data='pubg')],
        [InlineKeyboardButton("🔥 FREE FIRE", callback_data='freefire'),
         InlineKeyboardButton("⚡ CODM", callback_data='codm')],
        [InlineKeyboardButton("🚀 LOADER", callback_data='loader'),
         InlineKeyboardButton("🔑 KEY GEN", callback_data='key')],
        [InlineKeyboardButton("🤖 AI CODE", callback_data='ai_code'),
         InlineKeyboardButton("📝 EXPLAIN", callback_data='explain')]
    ]
    
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    welcome = f"""
╔══════════════════════╗
║  🤖 SUPER AI BOT v3  ║
╚══════════════════════╝

Hello {name}! 👋

━━━━━━━━━━━━━━━━
🔥 **FREE FEATURES**
━━━━━━━━━━━━━━━━

🎮 **GAME MODS**
• BGMI Mod Menu (Aimbot + ESP)
• PUBG Mod Menu (Wallhack)
• Free Fire Hacks
• CODM Mods

🚀 **LOADERS**
• HWID Spoofer
• DLL Injector
• Anti-Ban Tools

🔑 **KEY GENERATOR**
• Premium Keys
• Loader Keys
• VIP Access

🤖 **AI TOOLS**
• Code Generator
• Explanation
• Chat Assistant

━━━━━━━━━━━━━━━━
✅ **100% FREE** | 24/7 Online
    """
    
    update.message.reply_text(welcome, parse_mode='Markdown', reply_markup=reply_markup)

def button_callback(update, context):
    """Handle button clicks"""
    query = update.callback_query
    query.answer()
    
    data = query.data
    
    if data in ['bgmi', 'pubg', 'freefire', 'codm', 'loader']:
        panel = generate_panel(data)
        key = generate_key(data.upper())
        
        features_text = "\n".join([f"  {f}" for f in panel['features']])
        
        msg = f"""
{panel['name']}
━━━━━━━━━━━━━━━━

📌 **FEATURES:**
{features_text}

🔑 **ACCESS KEY:**
`{key}`

📊 **STATUS:** {panel['status']}
🛡️ **ANTI-BAN:** {panel['antiban']}

📥 **DOWNLOAD:** https://t.me/+{random.randint(100000, 999999)}

━━━━━━━━━━━━━━━━
✅ Use /start for more options
        """
        query.edit_message_text(msg, parse_mode='Markdown')
    
    elif data == 'key':
        key = generate_key("VIP")
        msg = f"""
🔑 **YOUR PREMIUM KEY**
━━━━━━━━━━━━━━━━

`{key}`

📌 **TYPE:** VIP Access
✅ **STATUS:** Active
⏰ **EXPIRY:** Lifetime

━━━━━━━━━━━━━━━━
✨ Use this key for premium features
        """
        query.edit_message_text(msg, parse_mode='Markdown')
    
    elif data == 'ai_code':
        msg = """
🤖 **AI CODE GENERATOR**
━━━━━━━━━━━━━━━━

Send me code requests like:

• `/code python calculator`
• `/code html website`
• `/code javascript game`
• `/code cpp login system`

━━━━━━━━━━━━━━━━
📝 Example: /code python calculator app
        """
        query.edit_message_text(msg, parse_mode='Markdown')
    
    elif data == 'explain':
        msg = """
📝 **EXPLANATION GENERATOR**
━━━━━━━━━━━━━━━━

Send me topics to explain:

• `/explain how AI works`
• `/explain photosynthesis`
• `/explain blockchain`
• `/explain black holes`

━━━━━━━━━━━━━━━━
📝 Example: /explain how computer works
        """
        query.edit_message_text(msg, parse_mode='Markdown')

def handle_code(update, context):
    """Handle /code command"""
    text = update.message.text
    
    if text.startswith('/code'):
        parts = text.replace('/code', '', 1).strip().split(' ', 1)
        
        if len(parts) < 2:
            update.message.reply_text("Usage: /code [language] [prompt]\nExample: /code python calculator")
            return
        
        language = parts[0]
        prompt = parts[1]
        
        update.message.reply_text(f"🤖 Generating {language} code... Please wait...")
        
        code = generate_code(prompt, language)
        
        # Send as file
        file_obj, filename = create_text_file(code, f"{language}_code")
        update.message.reply_document(
            document=file_obj,
            filename=filename,
            caption=f"✅ Generated {language} code for: {prompt[:50]}..."
        )

def handle_explain(update, context):
    """Handle /explain command"""
    text = update.message.text
    
    if text.startswith('/explain'):
        topic = text.replace('/explain', '', 1).strip()
        
        if not topic:
            update.message.reply_text("Usage: /explain [topic]\nExample: /explain how AI works")
            return
        
        update.message.reply_text(f"📝 Explaining {topic}...")
        explanation = generate_explanation(topic)
        update.message.reply_text(explanation)

def handle_message(update, context):
    """Handle regular messages"""
    user = update.effective_user
    name = user.first_name
    text = update.message.text
    text_lower = text.lower()
    
    # Send greeting
    greeting = get_greeting(name, text)
    update.message.reply_text(greeting)
    
    # Check for mod requests in message
    if 'bgmi mod' in text_lower or 'bgmi hack' in text_lower:
        panel = generate_panel('bgmi')
        key = generate_key('BGMI')
        msg = f"""
🎮 **BGMI MOD MENU**
━━━━━━━━━━━━━━━━

✅ Aimbot + ESP + Wallhack
✅ No Recoil + Magic Bullet
✅ Anti-Ban Protection

🔑 **KEY:** `{key}`

📥 Download: https://t.me/+{random.randint(100000, 999999)}
        """
        update.message.reply_text(msg, parse_mode='Markdown')
        return
    
    elif 'pubg mod' in text_lower or 'pubg hack' in text_lower:
        panel = generate_panel('pubg')
        key = generate_key('PUBG')
        msg = f"""
🔫 **PUBG MOD MENU**
━━━━━━━━━━━━━━━━

✅ Aimbot + Wallhack + ESP
✅ No Recoil + Teleport
✅ 100% Undetected

🔑 **KEY:** `{key}`

📥 Download: https://t.me/+{random.randint(100000, 999999)}
        """
        update.message.reply_text(msg, parse_mode='Markdown')
        return
    
    elif 'key' in text_lower and ('generate' in text_lower or 'chahiye' in text_lower):
        key = generate_key()
        msg = f"""
🔑 **YOUR KEY**
━━━━━━━━━━━━━━━━
`{key}`

✅ Status: Active
⏰ Expiry: Lifetime
        """
        update.message.reply_text(msg, parse_mode='Markdown')
        return
    
    # Default AI response for other messages
    try:
        response = openai.ChatCompletion.create(
            model="gpt-3.5-turbo",
            messages=[{"role": "user", "content": text}],
            max_tokens=500
        )
        ai_response = response.choices[0].message.content
        update.message.reply_text(ai_response)
    except:
        update.message.reply_text("🤖 I'm here to help! Use /start to see all features.")

# Add handlers
dp.add_handler(CommandHandler("start", start))
dp.add_handler(CommandHandler("code", handle_code))
dp.add_handler(CommandHandler("explain", handle_explain))
dp.add_handler(CallbackQueryHandler(button_callback))
dp.add_handler(MessageHandler(Filters.text & ~Filters.command, handle_message))

# ========== WEBHOOK ==========

@app.route(f"/{BOT_TOKEN}", methods=["POST"])
def webhook():
    try:
        update = Update.de_json(request.get_json(force=True), bot)
        dp.process_update(update)
        return "OK", 200
    except Exception as e:
        logger.error(f"Webhook error: {e}")
        return "Error", 500

@app.route("/")
def index():
    return {
        "status": "running",
        "bot": "Super AI Bot",
        "version": "3.0",
        "features": ["Game Mods", "Key Gen", "AI Code", "Free"]
    }

@app.route("/health")
def health():
    return "OK", 200

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)import os
import json
import random
import string
import logging
import datetime
import hashlib
from flask import Flask, request
from telegram import Bot, Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Dispatcher, CommandHandler, MessageHandler, Filters, CallbackQueryHandler
import openai
from langdetect import detect
import io

# Enable logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Get environment variables
BOT_TOKEN = os.environ.get("BOT_TOKEN")
OPENAI_KEY = os.environ.get("OPENAI_KEY")

if not BOT_TOKEN or not OPENAI_KEY:
    raise ValueError("BOT_TOKEN and OPENAI_KEY must be set in environment variables")

# Initialize bot and Flask
bot = Bot(token=BOT_TOKEN)
dp = Dispatcher(bot, None, workers=4)
app = Flask(__name__)

# Configure OpenAI
openai.api_key = OPENAI_KEY

# Store user data
user_sessions = {}

# ========== AI CODE GENERATOR ==========

def generate_code(prompt, language="python"):
    """Generate code using AI"""
    try:
        response = openai.ChatCompletion.create(
            model="gpt-3.5-turbo",
            messages=[
                {"role": "system", "content": f"You are an expert {language} developer. Generate clean, working code with comments."},
                {"role": "user", "content": f"Write {language} code for: {prompt}"}
            ],
            max_tokens=1500,
            temperature=0.7
        )
        return response.choices[0].message.content
    except Exception as e:
        logger.error(f"Code generation error: {e}")
        return f"// Error generating code\n// {str(e)}"

def generate_explanation(topic):
    """Generate detailed explanation"""
    try:
        response = openai.ChatCompletion.create(
            model="gpt-3.5-turbo",
            messages=[
                {"role": "system", "content": "You are a teacher. Explain topics in simple words."},
                {"role": "user", "content": f"Explain: {topic}"}
            ],
            max_tokens=800
        )
        return response.choices[0].message.content
    except:
        return f"Explanation for: {topic}"

# ========== PANEL GENERATOR ==========

def generate_panel(panel_type, game=None):
    """Generate panel/mod menu details"""
    
    panels = {
        "bgmi": {
            "name": "🎮 BGMI MOD MENU v3.2",
            "features": [
                "✅ Aimbot + ESP + Wallhack",
                "✅ No Recoil + Magic Bullet",
                "✅ Speed Hack + Fly Hack",
                "✅ Anti-Ban Protection",
                "✅ HWID Spoofer Included"
            ],
            "key": "BGMI-" + "-".join([''.join(random.choices(string.ascii_uppercase + string.digits, k=4)) for _ in range(4)]),
            "status": "🟢 Working 100%",
            "antiban": "✅ Undetected"
        },
        "pubg": {
            "name": "🔫 PUBG MOD MENU v2.8",
            "features": [
                "✅ Aimbot with Prediction",
                "✅ Wallhack + ESP",
                "✅ No Grass + Anti-Recoil",
                "✅ Teleport Kill",
                "✅ 100% Safe"
            ],
            "key": "PUBG-" + "-".join([''.join(random.choices(string.ascii_uppercase + string.digits, k=4)) for _ in range(4)]),
            "status": "🟢 Working",
            "antiban": "✅ Undetected"
        },
        "loader": {
            "name": "🚀 PREMIUM LOADER v1.5",
            "features": [
                "✅ HWID Spoofer",
                "✅ DLL Injector",
                "✅ Memory Bypass",
                "✅ Anti-Debug",
                "✅ Custom Protection"
            ],
            "key": "LOADER-" + "-".join([''.join(random.choices(string.ascii_uppercase + string.digits, k=4)) for _ in range(4)]),
            "status": "🟢 Active",
            "antiban": "✅ Fully Protected"
        },
        "freefire": {
            "name": "🔥 FREE FIRE MOD v4.0",
            "features": [
                "✅ Aimbot + Headshot",
                "✅ Wallhack + ESP",
                "✅ Unlimited Diamonds (Visual)",
                "✅ Speed Hack",
                "✅ Anti-Ban"
            ],
            "key": "FF-" + "-".join([''.join(random.choices(string.ascii_uppercase + string.digits, k=4)) for _ in range(3)]),
            "status": "🟢 Working",
            "antiban": "✅ Safe"
        },
        "codm": {
            "name": "⚡ CODM MOD MENU v1.9",
            "features": [
                "✅ Aimbot + No Recoil",
                "✅ Wallhack + ESP",
                "✅ Speed Hack",
                "✅ Unlock All Camos",
                "✅ Anti-Ban"
            ],
            "key": "CODM-" + "-".join([''.join(random.choices(string.ascii_uppercase + string.digits, k=4)) for _ in range(3)]),
            "status": "🟢 Working",
            "antiban": "✅ Undetected"
        }
    }
    
    if game and game in panels:
        return panels[game]
    elif panel_type in panels:
        return panels[panel_type]
    else:
        return panels["loader"]

# ========== KEY GENERATOR ==========

def generate_key(prefix="VIP", length=16):
    """Generate random key"""
    chars = string.ascii_uppercase + string.digits
    segments = []
    for i in range(4):
        segments.append(''.join(random.choices(chars, k=4)))
    return f"{prefix}-" + "-".join(segments)

# ========== FILE GENERATOR ==========

def create_text_file(content, filename):
    """Create text file for download"""
    file_obj = io.BytesIO()
    file_obj.write(content.encode())
    file_obj.seek(0)
    return file_obj, f"{filename}.txt"

# ========== GREETING ==========

def get_greeting(name, text):
    t = text.lower()
    if any(w in t for w in ["salam", "assalamualaikum"]):
        return f"Assalamualaikum {name} bhai 🌙"
    if any(w in t for w in ["namaste", "pranam"]):
        return f"Namaste {name} ji 🙏"
    return f"Hello {name}! 👋"

# ========== COMMAND HANDLERS ==========

def start(update, context):
    """Handle /start command"""
    name = update.effective_user.first_name
    
    keyboard = [
        [InlineKeyboardButton("🎮 BGMI MOD", callback_data='bgmi'),
         InlineKeyboardButton("🔫 PUBG MOD", callback_data='pubg')],
        [InlineKeyboardButton("🔥 FREE FIRE", callback_data='freefire'),
         InlineKeyboardButton("⚡ CODM", callback_data='codm')],
        [InlineKeyboardButton("🚀 LOADER", callback_data='loader'),
         InlineKeyboardButton("🔑 KEY GEN", callback_data='key')],
        [InlineKeyboardButton("🤖 AI CODE", callback_data='ai_code'),
         InlineKeyboardButton("📝 EXPLAIN", callback_data='explain')]
    ]
    
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    welcome = f"""
╔══════════════════════╗
║  🤖 SUPER AI BOT v3  ║
╚══════════════════════╝

Hello {name}! 👋

━━━━━━━━━━━━━━━━
🔥 **FREE FEATURES**
━━━━━━━━━━━━━━━━

🎮 **GAME MODS**
• BGMI Mod Menu (Aimbot + ESP)
• PUBG Mod Menu (Wallhack)
• Free Fire Hacks
• CODM Mods

🚀 **LOADERS**
• HWID Spoofer
• DLL Injector
• Anti-Ban Tools

🔑 **KEY GENERATOR**
• Premium Keys
• Loader Keys
• VIP Access

🤖 **AI TOOLS**
• Code Generator
• Explanation
• Chat Assistant

━━━━━━━━━━━━━━━━
✅ **100% FREE** | 24/7 Online
    """
    
    update.message.reply_text(welcome, parse_mode='Markdown', reply_markup=reply_markup)

def button_callback(update, context):
    """Handle button clicks"""
    query = update.callback_query
    query.answer()
    
    data = query.data
    
    if data in ['bgmi', 'pubg', 'freefire', 'codm', 'loader']:
        panel = generate_panel(data)
        key = generate_key(data.upper())
        
        features_text = "\n".join([f"  {f}" for f in panel['features']])
        
        msg = f"""
{panel['name']}
━━━━━━━━━━━━━━━━

📌 **FEATURES:**
{features_text}

🔑 **ACCESS KEY:**
`{key}`

📊 **STATUS:** {panel['status']}
🛡️ **ANTI-BAN:** {panel['antiban']}

📥 **DOWNLOAD:** https://t.me/+{random.randint(100000, 999999)}

━━━━━━━━━━━━━━━━
✅ Use /start for more options
        """
        query.edit_message_text(msg, parse_mode='Markdown')
    
    elif data == 'key':
        key = generate_key("VIP")
        msg = f"""
🔑 **YOUR PREMIUM KEY**
━━━━━━━━━━━━━━━━

`{key}`

📌 **TYPE:** VIP Access
✅ **STATUS:** Active
⏰ **EXPIRY:** Lifetime

━━━━━━━━━━━━━━━━
✨ Use this key for premium features
        """
        query.edit_message_text(msg, parse_mode='Markdown')
    
    elif data == 'ai_code':
        msg = """
🤖 **AI CODE GENERATOR**
━━━━━━━━━━━━━━━━

Send me code requests like:

• `/code python calculator`
• `/code html website`
• `/code javascript game`
• `/code cpp login system`

━━━━━━━━━━━━━━━━
📝 Example: /code python calculator app
        """
        query.edit_message_text(msg, parse_mode='Markdown')
    
    elif data == 'explain':
        msg = """
📝 **EXPLANATION GENERATOR**
━━━━━━━━━━━━━━━━

Send me topics to explain:

• `/explain how AI works`
• `/explain photosynthesis`
• `/explain blockchain`
• `/explain black holes`

━━━━━━━━━━━━━━━━
📝 Example: /explain how computer works
        """
        query.edit_message_text(msg, parse_mode='Markdown')

def handle_code(update, context):
    """Handle /code command"""
    text = update.message.text
    
    if text.startswith('/code'):
        parts = text.replace('/code', '', 1).strip().split(' ', 1)
        
        if len(parts) < 2:
            update.message.reply_text("Usage: /code [language] [prompt]\nExample: /code python calculator")
            return
        
        language = parts[0]
        prompt = parts[1]
        
        update.message.reply_text(f"🤖 Generating {language} code... Please wait...")
        
        code = generate_code(prompt, language)
        
        # Send as file
        file_obj, filename = create_text_file(code, f"{language}_code")
        update.message.reply_document(
            document=file_obj,
            filename=filename,
            caption=f"✅ Generated {language} code for: {prompt[:50]}..."
        )

def handle_explain(update, context):
    """Handle /explain command"""
    text = update.message.text
    
    if text.startswith('/explain'):
        topic = text.replace('/explain', '', 1).strip()
        
        if not topic:
            update.message.reply_text("Usage: /explain [topic]\nExample: /explain how AI works")
            return
        
        update.message.reply_text(f"📝 Explaining {topic}...")
        explanation = generate_explanation(topic)
        update.message.reply_text(explanation)

def handle_message(update, context):
    """Handle regular messages"""
    user = update.effective_user
    name = user.first_name
    text = update.message.text
    text_lower = text.lower()
    
    # Send greeting
    greeting = get_greeting(name, text)
    update.message.reply_text(greeting)
    
    # Check for mod requests in message
    if 'bgmi mod' in text_lower or 'bgmi hack' in text_lower:
        panel = generate_panel('bgmi')
        key = generate_key('BGMI')
        msg = f"""
🎮 **BGMI MOD MENU**
━━━━━━━━━━━━━━━━

✅ Aimbot + ESP + Wallhack
✅ No Recoil + Magic Bullet
✅ Anti-Ban Protection

🔑 **KEY:** `{key}`

📥 Download: https://t.me/+{random.randint(100000, 999999)}
        """
        update.message.reply_text(msg, parse_mode='Markdown')
        return
    
    elif 'pubg mod' in text_lower or 'pubg hack' in text_lower:
        panel = generate_panel('pubg')
        key = generate_key('PUBG')
        msg = f"""
🔫 **PUBG MOD MENU**
━━━━━━━━━━━━━━━━

✅ Aimbot + Wallhack + ESP
✅ No Recoil + Teleport
✅ 100% Undetected

🔑 **KEY:** `{key}`

📥 Download: https://t.me/+{random.randint(100000, 999999)}
        """
        update.message.reply_text(msg, parse_mode='Markdown')
        return
    
    elif 'key' in text_lower and ('generate' in text_lower or 'chahiye' in text_lower):
        key = generate_key()
        msg = f"""
🔑 **YOUR KEY**
━━━━━━━━━━━━━━━━
`{key}`

✅ Status: Active
⏰ Expiry: Lifetime
        """
        update.message.reply_text(msg, parse_mode='Markdown')
        return
    
    # Default AI response for other messages
    try:
        response = openai.ChatCompletion.create(
            model="gpt-3.5-turbo",
            messages=[{"role": "user", "content": text}],
            max_tokens=500
        )
        ai_response = response.choices[0].message.content
        update.message.reply_text(ai_response)
    except:
        update.message.reply_text("🤖 I'm here to help! Use /start to see all features.")

# Add handlers
dp.add_handler(CommandHandler("start", start))
dp.add_handler(CommandHandler("code", handle_code))
dp.add_handler(CommandHandler("explain", handle_explain))
dp.add_handler(CallbackQueryHandler(button_callback))
dp.add_handler(MessageHandler(Filters.text & ~Filters.command, handle_message))

# ========== WEBHOOK ==========

@app.route(f"/{BOT_TOKEN}", methods=["POST"])
def webhook():
    try:
        update = Update.de_json(request.get_json(force=True), bot)
        dp.process_update(update)
        return "OK", 200
    except Exception as e:
        logger.error(f"Webhook error: {e}")
        return "Error", 500

@app.route("/")
def index():
    return {
        "status": "running",
        "bot": "Super AI Bot",
        "version": "3.0",
        "features": ["Game Mods", "Key Gen", "AI Code", "Free"]
    }

@app.route("/health")
def health():
    return "OK", 200

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)