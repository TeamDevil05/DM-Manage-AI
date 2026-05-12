import asyncio
import os
import logging
from aiogram import Bot, Dispatcher, types, F, Router
from groq import Groq
from aiohttp import web

# Logging setup
logging.basicConfig(level=logging.INFO)

TOKEN = os.getenv("BOT_TOKEN")
# Groq API Key (AI response ke liye)
GROQ_API_KEY = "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"

client = Groq(api_key=GROQ_API_KEY)
bot = Bot(token=TOKEN)
dp = Dispatcher()
router = Router()
dp.include_router(router)

user_memories = {}

# OWNER USERNAME (Is username ko bot reply nahi dega)
OWNER_USERNAME = "Deepam09"

async def get_ai_response(user_id, user_name, user_text):
    if user_id not in user_memories:
        user_memories[user_id] = []
    
    # Context ke liye pichle messages
    history = "\n".join(user_memories[user_id][-5:])
    
    try:
        chat_completion = await asyncio.to_thread(
            client.chat.completions.create,
            messages=[
                {
                    "role": "system", 
                    "content": (
                        f"Your name is Deepam. You are a cool, smart, and friendly male AI assistant. "
                        f"Talk like a real guy in short, natural Hinglish. Use very few emojis (max 1-2). "
                        f"User's name is {user_name}. Always behave like a supportive male friend."
                    )
                },
                {"role": "user", "content": f"History: {history}\nMessage: {user_text}"}
            ],
            model="llama-3.3-70b-versatile",
            temperature=0.7,
            max_tokens=150
        )
        reply = chat_completion.choices[0].message.content
        if reply:
            # Memory update
            user_memories[user_id].append(f"User: {user_text}")
            user_memories[user_id].append(f"Deepam: {reply}")
            user_memories[user_id] = user_memories[user_id][-8:]
            return reply
    except Exception as e:
        logging.error(f"Groq Error: {e}")
        return None

@router.business_message(F.text)
async def business_handler(message: types.Message):
    # USERNAME CHECK: Agar message aap (@Deepam09) bhej rahe hain, toh bot reply nahi karega
    if message.from_user and message.from_user.username == OWNER_USERNAME:
        return

    user_name = message.from_user.first_name if message.from_user else "User"
    user_id = message.chat.id
    
    # AI se response lena
    reply = await get_ai_response(user_id, user_name, message.text)
    
    if reply:
        await message.answer(reply)

async def web_handle(request):
    return web.Response(text="Deepam AI (Male) is Online & Owner Filter Active!")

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
    logging.info("Male Bot Deepam Started: Filtering username @Deepam09")
    await dp.start_polling(bot)

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        pass
      
