import os
import asyncio
import logging
import json
from contextlib import asynccontextmanager
from datetime import datetime

from fastapi import FastAPI, Request, Response
from fastapi.responses import JSONResponse
from dotenv import load_dotenv

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)
logger = logging.getLogger(__name__)

from ai_manager import AIManager
from smart_router import SmartRouter
from officer import Officer
from termux_hands import TermuxHands
from github_chef import GithubChef
from agents.researcher import ResearcherAgent
from agents.designer import DesignerAgent
from agents.marketer import MarketerAgent
from agents.data_entry import DataEntryAgent
from services.mongodb_service import MongoService
from services.cloudinary_service import CloudinaryService
from services.sheets_service import SheetsService

ai_manager = AIManager()
smart_router = SmartRouter()
mongo_service = MongoService()
cloudinary_service = CloudinaryService()
sheets_service = SheetsService()
github_chef = GithubChef()
termux_hands = TermuxHands()

researcher = ResearcherAgent(ai_manager)
designer = DesignerAgent(ai_manager)
marketer = MarketerAgent(ai_manager)
data_entry = DataEntryAgent(ai_manager, sheets_service)

officer: Officer = None
application = None


async def setup_telegram():
    """Initialize the Telegram bot application."""
    global application, officer
    from telegram import Update
    from telegram.ext import Application, CommandHandler, MessageHandler, filters

    token = os.getenv("TELEGRAM_BOT_TOKEN")
    if not token:
        logger.warning("TELEGRAM_BOT_TOKEN not set — Telegram bot disabled")
        return

    application = Application.builder().token(token).build()
    officer = Officer(bot=application.bot)

    application.add_handler(CommandHandler("start", handle_start))
    application.add_handler(CommandHandler("help", handle_help))
    application.add_handler(CommandHandler("update", handle_update))
    application.add_handler(CommandHandler("status", handle_status))
    application.add_handler(CommandHandler("history", handle_history))
    application.add_handler(CommandHandler("memory", handle_memory))
    application.add_handler(CommandHandler("ping", handle_ping))
    application.add_handler(CommandHandler("run", handle_run_command))
    application.add_handler(CommandHandler("income", handle_income))
    application.add_handler(CommandHandler("expense", handle_expense))
    application.add_handler(CommandHandler("finance", handle_finance))
    application.add_handler(CommandHandler("repo", handle_repo))
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))

    await application.initialize()

    webhook_url = os.getenv("WEBHOOK_URL")
    if webhook_url:
        await application.bot.set_webhook(
            url=f"{webhook_url.rstrip('/')}/webhook",
            drop_pending_updates=True
        )
        logger.info(f"Webhook set: {webhook_url}/webhook")
    else:
        logger.info("No WEBHOOK_URL set — webhook not registered (set it after deployment)")

    asyncio.create_task(officer.start())
    logger.info("R10 Telegram bot initialized")


@asynccontextmanager
async def lifespan(app: FastAPI):
    await setup_telegram()
    yield
    if application:
        await application.shutdown()
    if officer:
        await officer.stop()


app = FastAPI(title="R10 Bot API", version="1.0.0", lifespan=lifespan)


@app.get("/health")
async def health_check():
    mongo_ok = mongo_service.ping()
    return JSONResponse({
        "status": "ok",
        "service": "R10 Telegram Bot",
        "timestamp": datetime.utcnow().isoformat(),
        "mongodb": "connected" if mongo_ok else "disconnected",
        "telegram": "active" if application else "disabled"
    })


@app.post("/webhook")
async def telegram_webhook(request: Request):
    """Handle incoming Telegram updates via webhook."""
    if not application:
        return JSONResponse({"error": "bot not initialized"}, status_code=503)

    from telegram import Update
    data = await request.json()
    update = Update.de_json(data, application.bot)
    await application.process_update(update)
    return Response(status_code=200)


def detect_agent(task: str) -> str:
    """Detect which agent to use based on task keywords."""
    task_lower = task.lower()
    if any(w in task_lower for w in ["research", "find", "look up", "what is", "explain", "how does", "compare", "summarize"]):
        return "researcher"
    if any(w in task_lower for w in ["design", "color", "brand", "logo", "shirt", "poster", "ui", "ux", "font", "palette", "visual"]):
        return "designer"
    if any(w in task_lower for w in ["market", "ad", "campaign", "email", "social", "content", "promote", "advertise", "copy"]):
        return "marketer"
    if any(w in task_lower for w in ["data", "entry", "log", "track", "record", "parse", "organize", "extract", "structure"]):
        return "data_entry"
    if any(w in task_lower for w in ["code", "script", "function", "bug", "fix", "python", "javascript", "program", "write code"]):
        return "code"
    return "general"


async def run_agent(agent_name: str, task: str, user_id: str) -> str:
    """Route task to the appropriate agent."""
    context = str(mongo_service.get_all_memories(user_id))

    if agent_name == "researcher":
        return await researcher.run(task, context)
    elif agent_name == "designer":
        return await designer.run(task, context)
    elif agent_name == "marketer":
        return await marketer.run(task, context)
    elif agent_name == "data_entry":
        return await data_entry.run(task, context)
    elif agent_name == "code":
        return await ai_manager.ask(task, task_type="code", context=context)
    else:
        return await ai_manager.ask(task, task_type="general", context=context)


async def handle_message(update, context):
    """Handle messages starting with '1@'."""
    text = update.message.text or ""
    user_id = str(update.effective_user.id)
    username = update.effective_user.username or update.effective_user.first_name

    if not text.startswith("1@"):
        return

    task = text[2:].strip()
    if not task:
        await update.message.reply_text("Please include a task after '1@'. Example: 1@ design a logo")
        return

    await update.message.reply_text("⏳ Processing your request...")

    try:
        agent_name = detect_agent(task)
        result = await run_agent(agent_name, task, user_id)

        mongo_service.log_task(user_id, task, result, agent_name)
        mongo_service.save_user_context(user_id, {
            "user_id": user_id,
            "username": username,
            "last_task": task,
            "last_agent": agent_name
        })

        if len(result) > 4000:
            for i in range(0, len(result), 4000):
                await update.message.reply_text(result[i:i+4000], parse_mode="Markdown")
        else:
            await update.message.reply_text(result, parse_mode="Markdown")

    except Exception as e:
        logger.error(f"handle_message error: {e}")
        await update.message.reply_text(f"❌ Error: {e}")


async def handle_start(update, context):
    await update.message.reply_text(
        "👋 *Welcome to R10 Bot!*\n\n"
        "I'm your AI-powered assistant. Here's how to use me:\n\n"
        "📌 *Send a task:* Start with `1@` followed by your request\n"
        "Example: `1@ design a shirt with a dragon theme`\n\n"
        "📌 *Commands:*\n"
        "/help — Show all commands\n"
        "/status — Check platform status\n"
        "/history — View your task history\n"
        "/update [feature] — Self-update with new feature\n"
        "/run [command] — Execute shell command\n"
        "/income [amount] [category] [note] — Log income\n"
        "/expense [amount] [category] [note] — Log expense\n"
        "/finance — View financial summary\n"
        "/repo — GitHub repo info\n\n"
        "🤖 *Agents available:* Researcher, Designer, Marketer, Data Entry\n"
        "🧠 *AI Powered by:* Gemini, Groq, DeepSeek, OpenRouter",
        parse_mode="Markdown"
    )


async def handle_help(update, context):
    await update.message.reply_text(
        "📚 *R10 Bot Commands*\n\n"
        "*Task Prefix:*\n"
        "`1@ [your task]` — Send any task to R10\n\n"
        "*Commands:*\n"
        "`/start` — Welcome message\n"
        "`/help` — This help message\n"
        "`/status` — Platform health status\n"
        "`/ping` — Manual ping all platforms\n"
        "`/history` — Last 5 tasks\n"
        "`/memory [key] [value]` — Save a memory\n"
        "`/update [feature description]` — Auto-generate & push feature to GitHub\n"
        "`/run [shell command]` — Execute shell command (authorized users only)\n"
        "`/income [amount] [category] [note]` — Log income to Google Sheets\n"
        "`/expense [amount] [category] [note]` — Log expense to Google Sheets\n"
        "`/finance` — Financial summary\n"
        "`/repo` — GitHub repository info\n\n"
        "*Agent Auto-Detection:*\n"
        "R10 automatically picks the right agent based on your task keywords.\n"
        "You can also specify: `1@ [researcher/designer/marketer/data] [task]`",
        parse_mode="Markdown"
    )


async def handle_update(update, context):
    """Self-update: generate and push a new feature."""
    user_id = str(update.effective_user.id)
    args = context.args
    if not args:
        await update.message.reply_text("Usage: /update [feature description]")
        return

    feature = " ".join(args)
    await update.message.reply_text(f"🔧 Generating code for: *{feature}*...", parse_mode="Markdown")

    try:
        code = await ai_manager.generate_code(feature)
        await update.message.reply_text("📤 Pushing to GitHub...")
        result = await github_chef.push_new_feature(feature, code)
        await update.message.reply_text(result)
    except Exception as e:
        await update.message.reply_text(f"❌ Update failed: {e}")


async def handle_status(update, context):
    """Show platform status."""
    await update.message.reply_text("🔍 Checking platform status...")
    report = await officer.manual_ping() if officer else "Officer not running."
    await update.message.reply_text(report, parse_mode="Markdown")
async def handle_ping(update, context):
    """Manual ping."""
    await update.message.reply_text("📡 Pinging all platforms...")
    report = await smart_router.ping_all()
    lines = [f"{'✅' if v == 'up' else '❌'} {k}: {v}" for k, v in report.items()]
    result = "\n".join(lines) if lines else "No platforms configured."
    await update.message.reply_text(f"*Ping Results:*\n{result}", parse_mode="Markdown")


async def handle_history(update, context):
    """Show task history."""
    user_id = str(update.effective_user.id)
    history = mongo_service.get_task_history(user_id, limit=5)
    if not history:
        await update.message.reply_text("No task history found.")
        return

    lines = ["📋 *Your Last Tasks:*\n"]
    for i, h in enumerate(history, 1):
        ts = h.get("timestamp", "")
        if ts:
            ts = ts.strftime("%m/%d %H:%M") if hasattr(ts, "strftime") else str(ts)[:16]
        lines.append(f"{i}. [{h.get('agent', '?')}] {h.get('task', '')[:60]}... _{ts}_")
    await update.message.reply_text("\n".join(lines), parse_mode="Markdown")


async def handle_memory(update, context):
    """Save or show memories."""
    user_id = str(update.effective_user.id)
    args = context.args

    if not args:
        memories = mongo_service.get_all_memories(user_id)
        if not memories:
            await update.message.reply_text("No memories saved yet. Use: /memory [key] [value]")
            return
        lines = ["🧠 *Your Memories:*\n"]
        for k, v in memories.items():
            lines.append(f"• *{k}*: {v}")
        await update.message.reply_text("\n".join(lines), parse_mode="Markdown")
        return

    if len(args) < 2:
        await update.message.reply_text("Usage: /memory [key] [value]")
        return

    key = args[0]
    value = " ".join(args[1:])
    mongo_service.save_memory(user_id, key, value)
    await update.message.reply_text(f"✅ Memory saved: *{key}* = {value}", parse_mode="Markdown")


async def handle_run_command(update, context):
    """Execute a shell command (TermuxHands)."""
    user_id = str(update.effective_user.id)
    args = context.args
    if not args:
        await update.message.reply_text("Usage: /run [shell command]")
        return

    command = " ".join(args)
    result = await termux_hands.execute(command, user_id)
    await update.message.reply_text(result, parse_mode="Markdown")


async def handle_income(update, context):
    """Log income to Google Sheets."""
    args = context.args
    if not args or len(args) < 2:
        await update.message.reply_text("Usage: /income [amount] [category] [optional note]")
        return
    try:
        amount = float(args[0])
        category = args[1]
        note = " ".join(args[2:]) if len(args) > 2 else ""
        result = await data_entry.log_income(amount, category, note)
        await update.message.reply_text(result)
    except ValueError:
        await update.message.reply_text("❌ Amount must be a number. Example: /income 100 freelance")


async def handle_expense(update, context):
    """Log expense to Google Sheets."""
    args = context.args
    if not args or len(args) < 2:
        await update.message.reply_text("Usage: /expense [amount] [category] [optional note]")
        return
    try:
        amount = float(args[0])
        category = args[1]
        note = " ".join(args[2:]) if len(args) > 2 else ""
        result = await data_entry.log_expense(amount, category, note)
        await update.message.reply_text(result)
    except ValueError:
        await update.message.reply_text("❌ Amount must be a number. Example: /expense 50 food lunch")


async def handle_finance(update, context):
    """Show financial summary."""
    result = await data_entry.get_financial_summary()
    await update.message.reply_text(result, parse_mode="Markdown")

async def handle_repo(update, context):
    """Show GitHub repo info."""
    result = await github_chef.get_repo_info()
    await update.message.reply_text(result, parse_mode="Markdown")
    if __name__ == "__main__":
    import uvicorn
    import os
    port = int(os.environ.get("PORT", 8000))
    uvicorn.run(app, host="0.0.0.0", port=port)
