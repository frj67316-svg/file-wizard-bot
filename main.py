# File Wizard Bot - Main Entry Point (with Webhook for Render + Healthcheck)
import os, sys

# Project path
_PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _PROJECT_DIR)
os.chdir(_PROJECT_DIR)

# Make sure subdirectories are importable
for sub in ['handlers', 'converters', 'utils']:
    subpath = os.path.join(_PROJECT_DIR, sub)
    if subpath not in sys.path:
        sys.path.insert(0, subpath)
    # Ensure __init__.py exists
    init_file = os.path.join(subpath, '__init__.py')
    if not os.path.exists(init_file):
        with open(init_file, 'w') as f:
            f.write(f'# {sub} package\n')

import config
BOT_TOKEN = config.BOT_TOKEN

from telegram.ext import Application, CommandHandler, MessageHandler, CallbackQueryHandler, filters
from telegram import Update, WebhookInfo
from http.server import HTTPServer, BaseHTTPRequestHandler
import threading
import logging
from datetime import datetime
from database import init_db
from handlers.start import start, help_command, formats_command, stats_command, set_language
from handlers.file_handler import handle_file
from handlers.callback import handle_callback

logging.basicConfig(format="%(asctime)s - %(name)s - %(levelname)s - %(message)s", level=logging.INFO)
logger = logging.getLogger(__name__)

# Healthcheck server
class HealthHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-type", "text/plain")
        self.end_headers()
        self.wfile.write(b"OK")
    def log_message(self, format, *args):
        pass  # suppress logs

def run_health_server(port):
    server = HTTPServer(("0.0.0.0", port), HealthHandler)
    server.serve_forever()

def main():
    if BOT_TOKEN == "YOUR_BOT_TOKEN_HERE":
        print("ERROR: Set BOT_TOKEN in config.py")
        return

    init_db()
    app = Application.builder().token(BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(CommandHandler("formats", formats_command))
    app.add_handler(CommandHandler("language", set_language))
    app.add_handler(CommandHandler("lang", set_language))
    app.add_handler(CommandHandler("stats", stats_command))
    app.add_handler(CommandHandler("status", stats_command))
    app.add_handler(MessageHandler(filters.Document.ALL, handle_file))
    app.add_handler(MessageHandler(filters.PHOTO, handle_file))
    app.add_handler(MessageHandler(filters.VIDEO, handle_file))
    app.add_handler(MessageHandler(filters.AUDIO, handle_file))
    app.add_handler(MessageHandler(filters.VOICE, handle_file))
    app.add_handler(CallbackQueryHandler(handle_callback))

    # Check if running on Render
    PORT = int(os.environ.get("PORT", 8080))
    RENDER_EXTERNAL_URL = os.environ.get("RENDER_EXTERNAL_URL")
    
    if RENDER_EXTERNAL_URL:
        # Start healthcheck server on a separate port
        health_port = int(os.environ.get("HEALTH_PORT", "10000"))
        health_thread = threading.Thread(target=run_health_server, args=(health_port,), daemon=True)
        health_thread.start()
        logger.info(f"Health check server running on port {health_port}")
        
        # Webhook mode
        WEBHOOK_URL = f"{RENDER_EXTERNAL_URL}/webhook"
        logger.info(f"Starting webhook on port {PORT}, url: {WEBHOOK_URL}")
        
        # Delete any existing webhook first
        import asyncio
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        loop.run_until_complete(app.bot.delete_webhook())
        
        app.run_webhook(
            listen="0.0.0.0",
            port=PORT,
            url_path="webhook",
            webhook_url=WEBHOOK_URL
        )
    else:
        # Polling mode for local
        logger.info(f"File Wizard Bot started (polling) at {datetime.now()}")
        app.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == "__main__":
    main()
