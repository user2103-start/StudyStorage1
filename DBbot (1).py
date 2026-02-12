import logging
import asyncio
import sqlite3
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, filters, CallbackQueryHandler, ContextTypes

# --- CONFIGURATION ---
API_ID = 38456866
API_HASH = "30a8f347f538733a1d57dae8cc458ddc"
BOT_TOKEN = "8091813423:AAHCl-VJHR_4inmc5agEuELhtCDv3RuFwec"
ADMIN_ID = 6593129349
MAIN_CHANNEL_ID = -1003615939406
BACKUP_CHANNEL_ID = -1003655362946
MAIN_CH_LINK = "https://t.me/+KqXHQsAmndE3MmM1"
BACKUP_CH_LINK = "https://t.me/+DWoy0pgaw9VjOGM1"

# Database Setup
def init_db():
    conn = sqlite3.connect('bot_data.db')
    cursor = conn.cursor()
    cursor.execute('CREATE TABLE IF NOT EXISTS files (file_key TEXT PRIMARY KEY, file_id TEXT)')
    conn.commit()
    conn.close()

def save_file(file_key, file_id):
    conn = sqlite3.connect('bot_data.db')
    cursor = conn.cursor()
    cursor.execute('INSERT OR REPLACE INTO files (file_key, file_id) VALUES (?, ?)', (file_key, file_id))
    conn.commit()
    conn.close()

def get_file(file_key):
    conn = sqlite3.connect('bot_data.db')
    cursor = conn.cursor()
    cursor.execute('SELECT file_id FROM files WHERE file_key = ?', (file_key,))
    result = cursor.fetchone()
    conn.close()
    return result[0] if result else None

logging.basicConfig(format='%(asctime)s - %(name)s - %(levelname)s - %(message)s', level=logging.INFO)

async def is_member(user_id, context):
    for ch_id in [MAIN_CHANNEL_ID, BACKUP_CHANNEL_ID]:
        try:
            member = await context.bot.get_chat_member(chat_id=ch_id, user_id=user_id)
            if member.status in ['left', 'kicked']:
                return False
        except Exception:
            return False
    return True

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    args = context.args
    
    # 1. Admin Check (No verification)
    if user_id == ADMIN_ID:
        if args:
            return await send_file(update, context, args[0])
        await update.message.reply_text("Namaste Maalik! 🙏 File bhejiye, main link bana dunga.")
        return

    # 2. Force Join Verification
    if not await is_member(user_id, context):
        file_key = args[0] if args else "none"
        keyboard = [
            [InlineKeyboardButton("Main Channel 📢", url=MAIN_CH_LINK)],
            [InlineKeyboardButton("Backup Channel 🛡️", url=BACKUP_CH_LINK)],
            [InlineKeyboardButton("Verify Me ✅", callback_data=f"verify_{file_key}")]
        ]
        await update.message.reply_text(
            f"Oye {update.effective_user.first_name}! 🤗\n\n"
            "Pehle dono channels join karle tabhi file milegi.\n"
            "Varna... **Channel kya tera baap join karega?** 💀",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )
        return

    # 3. If member is verified
    if args:
        await send_file(update, context, args[0])
    else:
        await update.message.reply_text("Hello dost! Koi link hai toh click karo, file haazir ho jayegi.")

async def handle_verification(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    user_id = query.from_user.id
    data = query.data.split('_')[1]

    if await is_member(user_id, context):
        await query.answer("Shabash! Join ho gaya. ✅")
        await query.message.delete()
        if data != 'none':
            await send_file(query, context, data)
    else:
        await query.answer("Abey mazaak mat kar, join kar pehle! 😤", show_alert=True)

async def handle_document(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID:
        return

    file_id = update.message.document.file_id
    unique_id = str(abs(hash(file_id)))[:10] # Link key
    save_file(unique_id, file_id)
    
    bot_user = await context.bot.get_me()
    share_link = f"https://t.me/{bot_user.username}?start={unique_id}"
    
    await update.message.reply_text(f"🚀 **Link Ban Gaya!**\n\n`{share_link}`", parse_mode='Markdown')

async def send_file(update, context, file_key):
    chat_id = update.effective_chat.id
    file_id = get_file(file_key)

    if file_id:
        msg = await context.bot.send_document(
            chat_id=chat_id, 
            document=file_id, 
            caption="📦 **Ye rahi aapki file!**\n\n⚠️ *Dhayan rahe, ye file 1 ghante mein auto-delete ho jayegi!*"
        )
        
        # 1 Hour (3600 seconds) wait then delete
        await asyncio.sleep(3600)
        try:
            await context.bot.delete_message(chat_id=chat_id, message_id=msg.message_id)
        except:
            pass
    else:
        await context.bot.send_message(chat_id=chat_id, text="❌ Link invalid hai ya expire ho chuka hai.")

def main():
    init_db()
    app = Application.builder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.Document.ALL, handle_document))
    app.add_handler(CallbackQueryHandler(handle_verification, pattern="^verify_"))
    
    print("Bot chalu hai...")
    app.run_polling()

if __name__ == "__main__":
    main()