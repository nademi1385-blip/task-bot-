from telegram import ReplyKeyboardMarkup, KeyboardButton

def get_main_keyboard():
    """دکمه‌هایی که همیشه پایین صفحه نمایش داده می‌شن"""
    keyboard = [
        [KeyboardButton("➕ افزودن کار"), KeyboardButton("📋 لیست کارها")],
        [KeyboardButton("✅ انجام شده"), KeyboardButton("❌ حذف کار")],
        [KeyboardButton("✏️ ویرایش کار"), KeyboardButton("⏰ تنظیم ددلاین")],
        [KeyboardButton("📊 آمار من"), KeyboardButton("🗂 همه کارها")]
    ]
    return ReplyKeyboardMarkup(keyboard, resize_keyboard=True)