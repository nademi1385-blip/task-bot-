import logging
from datetime import datetime
import jdatetime
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, ReplyKeyboardMarkup, KeyboardButton
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    CallbackQueryHandler,
    filters,
    ContextTypes
)

import database as db

TOKEN = "توکن خود را اینجا وارد کنید "

logging.basicConfig(level=logging.INFO)

# دکمه‌های همیشگی
def get_main_keyboard():
    keyboard = [
        [KeyboardButton("➕ افزودن کار"), KeyboardButton("📋 لیست کارها")],
        [KeyboardButton("✅ انجام شده"), KeyboardButton("❌ حذف کار")],
        [KeyboardButton("✏️ ویرایش کار"), KeyboardButton("⏰ تنظیم ددلاین")],
        [KeyboardButton("📊 آمار من"), KeyboardButton("🗂 همه کارها")],
        [KeyboardButton("📅 کارهای امروز"), KeyboardButton("🚫 لغو عملیات")]
    ]
    return ReplyKeyboardMarkup(keyboard, resize_keyboard=True)

# شروع
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data.clear()
    today = db.get_current_date()
    await update.message.reply_text(
        f"🎯 به ربات مدیریت کارها خوش اومدی!\n\n"
        f"📅 امروز: {today}\n\n"
        f"✨ وقتی کار جدید اضافه کنی، خودکار تاریخ امروز براش ثبت میشه.\n"
        f"از دکمه‌های پایین صفحه استفاده کن:",
        reply_markup=get_main_keyboard()
    )

# لیست کارهای ناتمام
async def list_tasks(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    tasks = db.get_tasks(user_id, only_done=False)

    if not tasks:
        await update.message.reply_text("✅ هیچ کار ناتمامی نداری!")
        return

    text = "📌 **کارهای ناتمام:**\n\n"
    for t in tasks:
        text += f"`{t['id']}`. {t['task']}\n"
        text += f"   📅 ثبت: {t['created_date']}"
        if t['deadline']:
            text += f" | ⏰ ددلاین: {t['deadline']}"
        text += "\n\n"
    
    await update.message.reply_text(text, parse_mode="Markdown")

# همه کارها
async def all_tasks(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    tasks = db.get_tasks(user_id)

    if not tasks:
        await update.message.reply_text("📭 هیچ کاری نداری!")
        return

    text = "🗂 **همه کارها:**\n\n"
    for t in tasks:
        status = "✅" if t["done"] else "⏳"
        text += f"{status} `{t['id']}`. {t['task']}\n"
        text += f"   📅 ثبت: {t['created_date']}"
        if t['deadline']:
            text += f" | ⏰ ددلاین: {t['deadline']}"
        text += "\n\n"
    
    await update.message.reply_text(text, parse_mode="Markdown")

# کارهای امروز
async def today_tasks(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    today = db.get_current_date()
    tasks = db.get_tasks_by_date(user_id, today)

    if not tasks:
        await update.message.reply_text(f"📅 امروز {today} هیچ کاری اضافه نکردی!")
        return

    text = f"📅 **کارهای امروز ({today}):**\n\n"
    for t in tasks:
        status = "✅" if t["done"] else "⏳"
        text += f"{status} `{t['id']}`. {t['task']}\n"
        if t['deadline']:
            text += f"   ⏰ ددلاین: {t['deadline']}\n"
        text += "\n"
    
    await update.message.reply_text(text, parse_mode="Markdown")

# شروع افزودن کار
async def add_task_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data['state'] = 'adding_task'
    today = db.get_current_date()
    await update.message.reply_text(
        f"✍️ متن کار رو بفرست:\n"
        f"(تاریخ امروز {today} خودکار ثبت میشه)\n\n"
        f"برای لغو دکمه '🚫 لغو عملیات' رو بزن",
        reply_markup=get_main_keyboard()
    )

# دریافت متن کار جدید
async def handle_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    text = update.message.text
    
    # دکمه لغو
    if text == "🚫 لغو عملیات":
        context.user_data.clear()
        await update.message.reply_text("🚫 عملیات لغو شد.", reply_markup=get_main_keyboard())
        return
    
    # اگر در حالت افزودن کار هستیم
    if context.user_data.get('state') == 'adding_task':
        if text and text.strip():
            db.add_task(user_id, text.strip())
            today = db.get_current_date()
            context.user_data.clear()
            await update.message.reply_text(
                f"✅ کار اضافه شد:\n"
                f"📝 {text}\n"
                f"📅 تاریخ ثبت: {today}",
                reply_markup=get_main_keyboard()
            )
        else:
            await update.message.reply_text("❌ متن کار نمیتونه خالی باشه.")
        return
    
    # اگر در حالت ویرایش هستیم
    if context.user_data.get('state') == 'editing_task':
        task_id = context.user_data.get('editing_task_id')
        if task_id and text and text.strip():
            db.update_task_text(task_id, user_id, text.strip())
            context.user_data.clear()
            await update.message.reply_text(
                f"✅ کار ویرایش شد:\n{text}",
                reply_markup=get_main_keyboard()
            )
        else:
            await update.message.reply_text("❌ متن نمیتونه خالی باشه.")
        return
    
    # اگر در حالت ددلاین هستیم
    if context.user_data.get('state') == 'setting_deadline':
        task_id = context.user_data.get('deadline_task_id')
        deadline_str = text.strip()
        
        # بررسی فرمت تاریخ شمسی (YYYY/MM/DD)
        import re
        pattern = r'^\d{4}/\d{1,2}/\d{1,2}$'
        if re.match(pattern, deadline_str):
            # بررسی معتبر بودن تاریخ
            try:
                parts = deadline_str.split('/')
                year, month, day = int(parts[0]), int(parts[1]), int(parts[2])
                jdatetime.date(year, month, day)  # تست اعتبار
                
                db.update_deadline(task_id, user_id, deadline_str)
                context.user_data.clear()
                await update.message.reply_text(
                    f"✅ ددلاین تنظیم شد: {deadline_str}",
                    reply_markup=get_main_keyboard()
                )
            except ValueError:
                await update.message.reply_text("❌ تاریخ معتبر نیست! مثال: 1404/02/15")
        else:
            await update.message.reply_text(
                "❌ فرمت اشتباه! لطفا تاریخ رو به صورت شمسی وارد کن:\n"
                "مثال: `1404/02/15`\n"
                "سال/ماه/روز",
                parse_mode="Markdown"
            )
        return
    
    # اگر دستور نامشخص بود
    await update.message.reply_text(
        "❓ از دکمه‌های پایین صفحه استفاده کن.",
        reply_markup=get_main_keyboard()
    )

# انجام شده - نمایش لیست با دکمه
async def done_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    tasks = db.get_tasks(user_id, only_done=False)

    if not tasks:
        await update.message.reply_text("✨ همه کارها انجام شدن!")
        return

    keyboard = []
    for t in tasks:
        keyboard.append([InlineKeyboardButton(f"{t['id']}. {t['task'][:35]}", callback_data=f"done_{t['id']}")])
    
    reply_markup = InlineKeyboardMarkup(keyboard)
    await update.message.reply_text("✅ کدوم کار رو انجام دادی؟", reply_markup=reply_markup)

# انجام شده - کال بک
async def done_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    user_id = update.effective_user.id
    task_id = int(query.data.split("_")[1])
    
    db.mark_done(task_id, user_id)
    await query.edit_message_text(f"✅ کار شماره {task_id} انجام شد.")
    await update.effective_message.delete()

# حذف کار - نمایش لیست
async def delete_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    tasks = db.get_tasks(user_id, only_done=False)

    if not tasks:
        await update.message.reply_text("⚠️ هیچ کاری برای حذف نیست!")
        return

    keyboard = []
    for t in tasks:
        keyboard.append([InlineKeyboardButton(f"❌ {t['id']}. {t['task'][:35]}", callback_data=f"del_{t['id']}")])
    
    reply_markup = InlineKeyboardMarkup(keyboard)
    await update.message.reply_text("🗑 کدوم کار رو حذف کنم؟", reply_markup=reply_markup)

# حذف کار - کال بک
async def delete_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    user_id = update.effective_user.id
    task_id = int(query.data.split("_")[1])
    
    db.delete_task(task_id, user_id)
    await query.edit_message_text(f"🗑 کار شماره {task_id} حذف شد.")
    await update.effective_message.delete()

# ویرایش کار - انتخاب
async def edit_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    tasks = db.get_tasks(user_id, only_done=False)

    if not tasks:
        await update.message.reply_text("⚠️ هیچ کاری برای ویرایش نیست!")
        return

    keyboard = []
    for t in tasks:
        keyboard.append([InlineKeyboardButton(f"✏️ {t['id']}. {t['task'][:35]}", callback_data=f"edit_{t['id']}")])
    
    reply_markup = InlineKeyboardMarkup(keyboard)
    await update.message.reply_text("✏️ کدوم کار رو ویرایش کنم؟", reply_markup=reply_markup)

# ویرایش کار - کال بک
async def edit_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    task_id = int(query.data.split("_")[1])
    context.user_data['state'] = 'editing_task'
    context.user_data['editing_task_id'] = task_id
    
    await query.edit_message_text("📝 متن جدید رو برام بفرست:")
    await update.effective_message.delete()

# ددلاین - انتخاب کار
async def deadline_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    tasks = db.get_tasks(user_id, only_done=False)

    if not tasks:
        await update.message.reply_text("⚠️ هیچ کار ناتمامی برای ددلاین ندارم!")
        return

    keyboard = []
    for t in tasks:
        keyboard.append([InlineKeyboardButton(f"⏰ {t['id']}. {t['task'][:35]}", callback_data=f"deadline_{t['id']}")])
    
    reply_markup = InlineKeyboardMarkup(keyboard)
    await update.message.reply_text(
        "⏰ برای کدوم کار ددلاین می‌خوای تنظیم کنی؟\n\n"
        "فرمت تاریخ شمسی: `1404/02/15` (سال/ماه/روز)",
        reply_markup=reply_markup,
        parse_mode="Markdown"
    )

# ددلاین - کال بک
async def deadline_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    task_id = int(query.data.split("_")[1])
    context.user_data['state'] = 'setting_deadline'
    context.user_data['deadline_task_id'] = task_id
    
    await query.edit_message_text(
        "📅 لطفا ددلاین رو به فرمت شمسی وارد کن:\n"
        "مثال: `1404/02/15`\n\n"
        "برای لغو دکمه '🚫 لغو عملیات' رو بزن",
        parse_mode="Markdown"
    )
    await update.effective_message.delete()

# آمار
async def stats(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    stats_data = db.get_stats(user_id)
    
    text = f"📊 **آمار تو:**\n\n"
    text += f"📝 کل کارها: {stats_data['total']}\n"
    text += f"✅ انجام شده: {stats_data['done']}\n"
    text += f"⏳ باقی مونده: {stats_data['pending']}\n"
    
    if stats_data['total'] > 0:
        progress = (stats_data['done'] / stats_data['total']) * 100
        text += f"\n📈 پیشرفت: {progress:.1f}%"
    
    await update.message.reply_text(text, parse_mode="Markdown")

def main():
    db.init_db()
    print("✅ دیتابیس با پشتیبانی از تاریخ شمسی آماده شد!")

    app = Application.builder().token(TOKEN).build()

    # هندلرها
    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.Regex("^➕ افزودن کار$"), add_task_start))
    app.add_handler(MessageHandler(filters.Regex("^📋 لیست کارها$"), list_tasks))
    app.add_handler(MessageHandler(filters.Regex("^✅ انجام شده$"), done_start))
    app.add_handler(MessageHandler(filters.Regex("^❌ حذف کار$"), delete_start))
    app.add_handler(MessageHandler(filters.Regex("^✏️ ویرایش کار$"), edit_start))
    app.add_handler(MessageHandler(filters.Regex("^⏰ تنظیم ددلاین$"), deadline_start))
    app.add_handler(MessageHandler(filters.Regex("^📊 آمار من$"), stats))
    app.add_handler(MessageHandler(filters.Regex("^🗂 همه کارها$"), all_tasks))
    app.add_handler(MessageHandler(filters.Regex("^📅 کارهای امروز$"), today_tasks))
    
    # هندلر اصلی برای دریافت متن و دکمه‌های کال بک
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text))
    app.add_handler(CallbackQueryHandler(done_callback, pattern="^done_"))
    app.add_handler(CallbackQueryHandler(delete_callback, pattern="^del_"))
    app.add_handler(CallbackQueryHandler(edit_callback, pattern="^edit_"))
    app.add_handler(CallbackQueryHandler(deadline_callback, pattern="^deadline_"))

    print("✅ ربات با پشتیبانی از تاریخ شمسی روشن شد...")
    app.run_polling()

if __name__ == "__main__":
    main()