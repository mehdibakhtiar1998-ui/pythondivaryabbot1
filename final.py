import asyncio
from telegram import Update
from telegram.ext import ApplicationBuilder, CommandHandler, ContextTypes, MessageHandler, filters
import requests
from bs4 import BeautifulSoup
import re
import urllib.parse

TOKEN = "7924662569:AAGJuekPSERXesCcbuRAnz8ZJ9AfggYgMfk"

# تابع استخراج میانگین قیمت از دیوار
def get_avr_price_from_divar(name: str) -> int | None:
    name_encode = urllib.parse.quote(name)
    url = f'https://divar.ir/s/tehran?q={name_encode}'
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/120.0.0.0 Safari/537.36"
        )
    }

    try:
        response = requests.get(url, headers=headers, timeout=10)
    except requests.RequestException:
        return None

    if response.status_code != 200:
        return None

    soup = BeautifulSoup(response.text, 'html.parser')
    items = soup.find_all(name='div', class_='kt-post-card__description')
    if not items:
        return None

    price_list = []
    for item in items:
        text = item.get_text(strip=True)
        match = re.search(r'([\d\u06F0-\u06F9][\d\u06F0-\u06F9,]*)\s*تومان', text)
        if match:
            price_text = match.group(1).replace(',', '')
            price_text = price_text.translate(str.maketrans("۰۱۲۳۴۵۶۷۸۹", "0123456789"))
            try:
                price = int(price_text)
                price_list.append(price)
            except ValueError:
                continue
            if len(price_list) >= 20:
                break

    if not price_list:
        return None

    return round(sum(price_list) / len(price_list))


# هندلر /start
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_name = update.effective_user.first_name
    welcome_text = (
        f"سلام {user_name}! 👋\n\n"
        "من رباتی هستم که می‌تونم میانگین قیمت محصولات در تهران رو برات پیدا کنم.\n"
        "لطفا اسم محصولی که میخوای میانگین قیمتشو پیدا کنم برام بگو."
    )
    await update.message.reply_text(welcome_text)


# لیست کلیدواژه‌های فیلتر شده
blocked_keywords = ['کاندوم', 'دیلدو', 'کص', 'کیر', 'کون', 'جنده','کس' ,'کص مصنوعی' ,'کیر مصنوعی' ,'کص پولی' ,]
blocked_keywords2 = ['کلاته', 'مجید کلاته', 'سرهنگ دوم پاسدار مجید کلاته']

# هندلر پیام متنی با فیلتر کلمات و بررسی قیمت
async def handle_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.message.text.strip()
    query_lower = query.lower()

    # بررسی وجود کلیدواژه‌های ممنوعه
    for word in blocked_keywords:
        if word.lower() in query_lower:
            await update.message.reply_text("⚠️ وخی خجالت بکش...")
            return
    for word2 in blocked_keywords2:
        if word2.lower() in query_lower:
            await update.message.reply_text("🤫این عتیقه رییس اداره بازنشستگان فاتبه")
            return

    # ادامه روند معمول: بررسی قیمت
    await update.message.reply_text("داریم میگردیم یکمی صبر کنین ...")

    loop = asyncio.get_running_loop()
    avg_price = await loop.run_in_executor(None, get_avr_price_from_divar, query)

    if avg_price is None:
        await update.message.reply_text(f"متاسفانه هیچ قیمتی برای '{query}' پیدا نشد.")
    else:
        await update.message.reply_text(f"میانگین قیمت '{query}' در تهران تقریبا {avg_price:,} تومان است.")


# ساخت اپلیکیشن و افزودن هندلرها
def main():
    app = ApplicationBuilder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text))
    print("ربات اجرا شد...")
    app.run_polling()


if __name__ == "__main__":
    main()

