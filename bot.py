import asyncio
import os
import logging
import time
from aiogram import Bot, Dispatcher, types, F, Router
from groq import Groq
from aiohttp import web

# Logging setup
logging.basicConfig(level=logging.INFO)

TOKEN = os.getenv("BOT_TOKEN")
GROQ_API_KEY = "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"

client = Groq(api_key=GROQ_API_KEY)
bot = Bot(token=TOKEN)
dp = Dispatcher()
router = Router()
dp.include_router(router)

user_memories = {}
# Muted users ko track karne ke liye (chat_id: expiry_timestamp)
muted_chats = {}

OWNER_USERNAME = "Deepam09"

async def get_ai_response(user_id, user_name, user_text):
    if user_id not in user_memories:
        user_memories[user_id] = []
    
    history = "\n".join(user_memories[user_id][-5:])
    
    system_prompt = (
        f"Your name is Deepam, a cool and smart Indian guy. User's name is {user_name}. "
        f"If the user is a GIRL: Talk in a very friendly, sweet, and romantic/charming way. "
        f"If the user is a BOY: Talk like a 'Bhai' or 'Yaar'. "
        f"Use natural Hinglish, keep it short, and use 1-2 emojis max."
    )
    
    try:
        chat_completion = await asyncio.to_thread(
            client.chat.completions.create,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": f"History: {history}\nMessage: {user_text}"}
            ],
            model="llama-3.3-70b-versatile",
            temperature=0.8,
            max_tokens=150
        )
        reply = chat_completion.choices[0].message.content
        if reply:
            user_memories[user_id].append(f"User: {user_text}")
            user_memories[user_id].append(f"Deepam: {reply}")
            user_memories[user_id] = user_memories[user_id][-8:]
            return reply
    except Exception as e:
        logging.error(f"Groq Error: {e}")
        return None

@router.business_message(F.text)
async def business_handler(message: types.Message):
    chat_id = message.chat.id
    current_time = time.time()

    # 1. OWNER ACTION: Agar aap message bhej rahe hain
    if message.from_user and message.from_user.username == OWNER_USERNAME:
        # Commands Check
        if message.text == "/mute":
            muted_chats[chat_id] = current_time + 86400 # 24 hours mute
            await message.answer("✅ Auto-reply muted for this chat.")
            return
        elif message.text == "/unmute":
            muted_chats.pop(chat_id, None)
            await message.answer("✨ Auto-reply unmuted!")
            return
        
        # AUTO-MUTE: Jab aap normal chat karein, bot 15 min ke liye silent ho jaye
        muted_chats[chat_id] = current_time + 900 # 15 minutes
        return

    # 2. BOT ACTION: Agar koi aur message bhej raha hai
    # Check if chat is muted
    if chat_id in muted_chats:
        if current_time < muted_chats[chat_id]:
            return # Bot silent rahega
        else:
            muted_chats.pop(chat_id, None) # Mute expire ho gaya

    user_name = message.from_user.first_name if message.from_user else "User"
    reply = await get_ai_response(chat_id, user_name, message.text)
    
    if reply:
        await message.answer(reply)

async def web_handle(request):
    return web.Response(text="Deepam AI with Smart Mute is Online!")

async def start_server():
    app = web.Application()
    app.router.add_get("/", web_handle)
    runner = web.AppRunner(app)
    await runner.setup()
    port = int(os.getenv("PORT", 10000))
    site = web.TCPSite(runner, '0.0.0.0', port)
    await site.start()

async def main():
    asyncio.create_task(start_server())
    await bot.delete_webhook(drop_pending_updates=True)
    logging.info("Deepam AI with Auto-Mute Active!")
    await dp.start_polling(bot)

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        pass
        
