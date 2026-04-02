from telegram import (
    Update,
    ReplyKeyboardMarkup,
    InlineKeyboardMarkup,
    InlineKeyboardButton
)
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    CallbackQueryHandler,
    ContextTypes,
    filters
)
import sqlite3
import os
import logging
import sqlite3
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()

TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
FRONTEND_URL = os.getenv("FRONTEND_URL", "https://hmed-ai.netlify.app")

# State tracking
SEARCH_MODE_USERS = set()
FEEDBACK_STATE = {}  # user_id -> {'type': 'clinic'|'doctor'|'general', 'target_id': int|None}

# =========================
# DATABASE
# =========================
DB_NAME = "clinic.db"

def get_connection():
    return sqlite3.connect(DB_NAME)

def init_db():
    conn = get_connection()
    cursor = conn.cursor()
    
    # Clinics table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS clinics (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            phone TEXT,
            address TEXT,
            worktime TEXT
        )
    """)
    
    # Doctors table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS doctors (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            clinic_id INTEGER NOT NULL,
            full_name TEXT NOT NULL,
            specialty TEXT NOT NULL,
            experience TEXT,
            phone TEXT,
            telegram TEXT,
            room TEXT,
            FOREIGN KEY (clinic_id) REFERENCES clinics(id)
        )
    """)
    
    # Patients table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS patients (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            telegram_user_id INTEGER UNIQUE,
            full_name TEXT,
            phone TEXT,
            is_registered INTEGER DEFAULT 0,
            is_paid INTEGER DEFAULT 0,
            free_consult_used INTEGER DEFAULT 0
        )
    """)
    
    # Clinic ratings table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS clinic_ratings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            telegram_user_id INTEGER NOT NULL,
            clinic_id INTEGER NOT NULL,
            stars INTEGER NOT NULL CHECK(stars >= 1 AND stars <= 5),
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(telegram_user_id, clinic_id)
        )
    """)
    
    # Doctor ratings table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS doctor_ratings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            telegram_user_id INTEGER NOT NULL,
            doctor_id INTEGER NOT NULL,
            stars INTEGER NOT NULL CHECK(stars >= 1 AND stars <= 5),
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(telegram_user_id, doctor_id)
        )
    """)
    
    # Feedback table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS feedback (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            telegram_user_id INTEGER NOT NULL,
            feedback_type TEXT NOT NULL,
            target_id INTEGER,
            message TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    conn.commit()
    conn.close()

def seed_data():
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute("SELECT COUNT(*) FROM clinics")
    if cursor.fetchone()[0] == 0:
        clinics = [
            ("MedAI Clinic", "+998 71 123 45 67", "Toshkent, Chilonzor tumani", "Dushanba - Shanba, 08:00 - 18:00"),
            ("Shifo Med", "+998 90 123 45 67", "Toshkent, Yunusobod tumani", "Dushanba - Juma, 09:00 - 17:00"),
            ("Salomat Hayot", "+998 91 777 88 99", "Toshkent, Mirzo-Ulug'bek tumani", "Har kuni, 08:30 - 20:00")
        ]
        cursor.executemany("INSERT INTO clinics (name, phone, address, worktime) VALUES (?, ?, ?, ?)", clinics)
    
    cursor.execute("SELECT COUNT(*) FROM doctors")
    if cursor.fetchone()[0] == 0:
        doctors = [
            (1, "Dr. Azizbek Karimov", "Kardiolog", "8 yil", "+998901111111", "@dr_azizbek", "12-xona"),
            (1, "Dr. Dilshod Ergashev", "Pediatr", "10 yil", "+998903333333", "@dr_dilshod", "5-xona"),
            (1, "Dr. Kamola Yuldasheva", "Terapevt", "9 yil", "+998905555555", "@dr_kamola", "3-xona"),
            (2, "Dr. Mohira Xasanova", "Nevrolog", "6 yil", "+998902222222", "@dr_mohira", "7-xona"),
            (2, "Dr. Javohir Raxmonov", "Endokrinolog", "13 yil", "+998909999999", "@dr_javohir", "10-xona"),
            (2, "Dr. Nilufar Tursunova", "Ginekolog", "12 yil", "+998907777777", "@dr_nilufar", "8-xona"),
            (3, "Dr. Sabina Rahimova", "LOR", "7 yil", "+998904444444", "@dr_sabina", "9-xona"),
            (3, "Dr. Bekzod Qodirov", "Dermatolog", "5 yil", "+998908888888", "@dr_bekzod", "6-xona"),
            (3, "Dr. Zarnigor Ismoilova", "Oftalmolog", "8 yil", "+998901234567", "@dr_zarnigor", "11-xona")
        ]
        cursor.executemany("INSERT INTO doctors (clinic_id, full_name, specialty, experience, phone, telegram, room) VALUES (?, ?, ?, ?, ?, ?, ?)", doctors)
    
    conn.commit()
    conn.close()

# =========================
# SETTINGS
# =========================
TOKEN = "8766062671:AAFy8og4OCRJrOL8W5nKrA4FAT28VDYfIFs"

REGISTER_URL = "https://saytingiz-linki.com/register"
PAYMENT_URL = "https://saytingiz-linki.com/payment"

# =========================
# CLINICS
# =========================
def get_clinics():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT id, name, phone, address, worktime
        FROM clinics
        ORDER BY name ASC
    """)
    rows = cursor.fetchall()
    conn.close()
    return rows


def get_clinic_by_id(clinic_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT id, name, phone, address, worktime
        FROM clinics
        WHERE id = ?
    """, (clinic_id,))
    row = cursor.fetchone()
    conn.close()
    return row


# =========================
# DOCTORS
# =========================
def get_doctors_by_clinic(clinic_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT id, clinic_id, full_name, specialty, experience, phone, telegram, room
        FROM doctors
        WHERE clinic_id = ?
        ORDER BY full_name ASC
    """, (clinic_id,))
    rows = cursor.fetchall()
    conn.close()
    return rows


def get_doctor_by_id(doctor_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT id, clinic_id, full_name, specialty, experience, phone, telegram, room
        FROM doctors
        WHERE id = ?
    """, (doctor_id,))
    row = cursor.fetchone()
    conn.close()
    return row


def search_doctors(query):
    conn = get_connection()
    cursor = conn.cursor()

    words = query.strip().split()
    if not words:
        conn.close()
        return []

    sql = """
        SELECT d.id, d.clinic_id, d.full_name, d.specialty, d.experience, d.phone, d.telegram, d.room, c.name
        FROM doctors d
        JOIN clinics c ON d.clinic_id = c.id
        WHERE
    """

    conditions = []
    params = []

    for word in words:
        conditions.append("""
            (
                LOWER(d.full_name) LIKE ?
                OR LOWER(d.specialty) LIKE ?
                OR LOWER(c.name) LIKE ?
            )
        """)
        like_word = f"%{word.lower()}%"
        params.extend([like_word, like_word, like_word])

    sql += " AND ".join(conditions)
    sql += " ORDER BY c.name ASC, d.full_name ASC"

    cursor.execute(sql, params)
    rows = cursor.fetchall()
    conn.close()
    return rows


# =========================
# PATIENTS
# =========================
def get_patient_status(telegram_user_id):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT is_registered, is_paid, free_consult_used
        FROM patients
        WHERE telegram_user_id = ?
    """, (telegram_user_id,))

    row = cursor.fetchone()
    conn.close()
    return row


def mark_free_consult_used(telegram_user_id):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        UPDATE patients
        SET free_consult_used = 1
        WHERE telegram_user_id = ?
    """, (telegram_user_id,))

    conn.commit()
    conn.close()


def can_get_consultation(user_id):
    status = get_patient_status(user_id)

    if not status:
        return "not_registered"

    is_registered, is_paid, free_consult_used = status

    if is_registered != 1:
        return "not_registered"

    if free_consult_used == 0:
        return "free_allowed"

    if is_paid == 1:
        return "paid_allowed"

    return "payment_required"


# =========================
# RATING FUNCTIONS
# =========================
def get_clinic_rating_stats(clinic_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT AVG(stars), COUNT(*) FROM clinic_ratings WHERE clinic_id = ?", (clinic_id,))
    avg_stars, count = cursor.fetchone()
    conn.close()
    return (avg_stars or 0, count)

def get_doctor_rating_stats(doctor_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT AVG(stars), COUNT(*) FROM doctor_ratings WHERE doctor_id = ?", (doctor_id,))
    avg_stars, count = cursor.fetchone()
    conn.close()
    return (avg_stars or 0, count)

def save_clinic_rating(user_id, clinic_id, stars):
    conn = get_connection()
    cursor = conn.cursor()
    now = datetime.now().isoformat()
    cursor.execute("""
        INSERT INTO clinic_ratings (telegram_user_id, clinic_id, stars, updated_at)
        VALUES (?, ?, ?, ?)
        ON CONFLICT(telegram_user_id, clinic_id)
        DO UPDATE SET stars = ?, updated_at = ?
    """, (user_id, clinic_id, stars, now, stars, now))
    conn.commit()
    conn.close()

def save_doctor_rating(user_id, doctor_id, stars):
    conn = get_connection()
    cursor = conn.cursor()
    now = datetime.now().isoformat()
    cursor.execute("""
        INSERT INTO doctor_ratings (telegram_user_id, doctor_id, stars, updated_at)
        VALUES (?, ?, ?, ?)
        ON CONFLICT(telegram_user_id, doctor_id)
        DO UPDATE SET stars = ?, updated_at = ?
    """, (user_id, doctor_id, stars, now, stars, now))
    conn.commit()
    conn.close()

def save_feedback(user_id, feedback_type, target_id, message):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("INSERT INTO feedback (telegram_user_id, feedback_type, target_id, message) VALUES (?, ?, ?, ?)",
                   (user_id, feedback_type, target_id, message))
    conn.commit()
    conn.close()

def get_top_clinics(limit=5):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT c.id, c.name, AVG(r.stars) as avg_stars, COUNT(r.id) as count
        FROM clinics c LEFT JOIN clinic_ratings r ON c.id = r.clinic_id
        GROUP BY c.id HAVING avg_stars > 0 ORDER BY avg_stars DESC, count DESC LIMIT ?
    """, (limit,))
    results = cursor.fetchall()
    conn.close()
    return results

def get_top_doctors(limit=5):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT d.id, d.full_name, d.specialty, c.name as clinic_name, AVG(r.stars) as avg_stars, COUNT(r.id) as count
        FROM doctors d JOIN clinics c ON d.clinic_id = c.id LEFT JOIN doctor_ratings r ON d.id = r.doctor_id
        GROUP BY d.id HAVING avg_stars > 0 ORDER BY avg_stars DESC, count DESC LIMIT ?
    """, (limit,))
    results = cursor.fetchall()
    conn.close()
    return results

# =========================
# KEYBOARDS
# =========================
def get_main_keyboard():
    buttons = [
        ["🏥 Klinikalar", "🔎 Qidirish"],
        ["✅ Holatimni tekshirish", "📞 Aloqa"],
        ["⭐ Reyting", "📝 Baholash"],
        ["🔄 Qayta boshlash"]
    ]
    return ReplyKeyboardMarkup(buttons, resize_keyboard=True)

def build_star_rating_keyboard(target_type, target_id, current_rating=0):
    stars = []
    for i in range(1, 6):
        emoji = "⭐" if i <= current_rating else "☆"
        stars.append(InlineKeyboardButton(emoji, callback_data=f"rate_{target_type}_{target_id}_{i}"))
    return InlineKeyboardMarkup([stars, [InlineKeyboardButton("🏠 Bosh menyu", callback_data="back_main")]])

def build_rating_type_keyboard():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("🏥 Klinikalar reytingi", callback_data="rating_clinics")],
        [InlineKeyboardButton("👨‍⚕️ Shifokorlar reytingi", callback_data="rating_doctors")],
        [InlineKeyboardButton("🏠 Bosh menyu", callback_data="back_main")]
    ])

def build_feedback_type_keyboard():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("🏥 Klinika haqida", callback_data="feedback_type_clinic")],
        [InlineKeyboardButton("👨‍⚕️ Shifokor haqida", callback_data="feedback_type_doctor")],
        [InlineKeyboardButton("🤖 Bot haqida", callback_data="feedback_type_general")],
        [InlineKeyboardButton("🏠 Bosh menyu", callback_data="back_main")]
    ])

def build_clinics_keyboard():
    clinics = get_clinics()
    keyboard = []

    for clinic in clinics:
        clinic_id, name, _, _, _ = clinic
        keyboard.append([
            InlineKeyboardButton(name, callback_data=f"clinic_{clinic_id}")
        ])

    keyboard.append([InlineKeyboardButton("🏠 Bosh menyu", callback_data="back_main")])
    return InlineKeyboardMarkup(keyboard)


def build_clinic_doctors_keyboard(clinic_id):
    doctors = get_doctors_by_clinic(clinic_id)
    keyboard = []

    for doctor in doctors:
        doctor_id, _, full_name, specialty, _, _, _, _ = doctor
        keyboard.append([
            InlineKeyboardButton(
                f"{full_name} - {specialty}",
                callback_data=f"doctor_{doctor_id}"
            )
        ])

    keyboard.append([InlineKeyboardButton("⬅️ Klinikalar", callback_data="show_clinics")])
    return InlineKeyboardMarkup(keyboard)


def build_search_results_keyboard(results):
    keyboard = []

    for doctor in results:
        doctor_id, clinic_id, full_name, specialty, _, _, _, _, clinic_name = doctor
        keyboard.append([
            InlineKeyboardButton(
                f"{full_name} - {specialty} ({clinic_name})",
                callback_data=f"doctor_{doctor_id}"
            )
        ])

    keyboard.append([InlineKeyboardButton("🏠 Bosh menyu", callback_data="back_main")])
    return InlineKeyboardMarkup(keyboard)


def build_contact_button(doctor_id, clinic_id):
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("📲 Bog‘lanish", callback_data=f"contact_{doctor_id}")],
        [InlineKeyboardButton("⬅️ Shu klinikadagi shifokorlar", callback_data=f"clinic_{clinic_id}")]
    ])


def build_register_payment_keyboard():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("📝 Ro‘yxatdan o‘tish", url=REGISTER_URL)],
        [InlineKeyboardButton("💳 To‘lov qilish", url=PAYMENT_URL)]
    ])


def build_payment_keyboard():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("💳 To‘lov qilish", url=PAYMENT_URL)]
    ])
# FORMATTERS
# =========================
def format_clinic_info(clinic):
    _, name, phone, address, worktime = clinic
    avg_rating, rating_count = get_clinic_rating_stats(clinic[0])
    stars_display = "⭐" * int(avg_rating) if avg_rating > 0 else "☆☆☆☆☆"
    rating_text = f"{stars_display} ({avg_rating:.1f}/5, {rating_count} baho)" if rating_count > 0 else "Hali baho yo'q"
    
    return (
        f"🏥 {name}\n\n"
        f"☎️ Telefon: {phone}\n"
        f"📍 Manzil: {address}\n"
        f"🕒 Ish vaqti: {worktime}\n\n"
        f"📊 Reyting: {rating_text}"
    )

def format_doctor_info(doctor):
    _, clinic_id, full_name, specialty, experience, _, _, room = doctor
    clinic = get_clinic_by_id(clinic_id)
    clinic_name = clinic[1] if clinic else "Noma'lum klinika"
    avg_rating, rating_count = get_doctor_rating_stats(doctor[0])
    stars_display = "⭐" * int(avg_rating) if avg_rating > 0 else "☆☆☆☆☆"
    rating_text = f"{stars_display} ({avg_rating:.1f}/5, {rating_count} baho)" if rating_count > 0 else "Hali baho yo'q"
    
    return (
        f"👨‍⚕️ {full_name}\n\n"
        f"🏥 Klinika: {clinic_name}\n"
        f"📚 Mutaxassislik: {specialty}\n"
        f"🕒 Tajriba: {experience}\n"
        f"🚪 Xona: {room}\n\n"
        f"📊 Reyting: {rating_text}\n\n"
        f"Siz 1 marta bepul konsultatsiya olishingiz mumkin.\n"
        f"Keyingi konsultatsiya uchun to'lov talab qilinadi."
    )


def format_contact_info(doctor):
    _, clinic_id, full_name, specialty, _, phone, telegram_username, room = doctor
    clinic = get_clinic_by_id(clinic_id)
    clinic_name = clinic[1] if clinic else "Noma'lum klinika"
    avg_rating, rating_count = get_doctor_rating_stats(doctor[0])
    stars_display = "⭐" * int(avg_rating) if avg_rating > 0 else "☆☆☆☆☆"
    rating_text = f"{stars_display} ({avg_rating:.1f}/5, {rating_count} baho)" if rating_count > 0 else "Hali baho yo'q"
    
    return (
        f"📞 Bog‘lanish ma’lumotlari:\n\n"
        f"👨‍⚕️ {full_name}\n"
        f"🏥 Klinika: {clinic_name}\n"
        f"📚 {specialty}\n"
        f"☎️ Telefon: {phone}\n"
        f"💬 Telegram: {telegram_username}\n"
        f"🚪 Xona: {room}\n\n"
        f"📊 Reyting: {rating_text}"
    )


# =========================
# COMMANDS
# =========================
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    SEARCH_MODE_USERS.discard(update.effective_user.id)
    FEEDBACK_STATE.pop(update.effective_user.id, None)

    # Send welcome message with inline website button
    await update.message.reply_text(
        "Assalomu alaykum.\n\n"
        "Bu bot orqali:\n"
        "• avval klinikani tanlaysiz\n"
        "• keyin shu klinikadagi shifokorni tanlaysiz\n"
        "• 1 marta bepul konsultatsiya olasiz\n"
        "• keyingi konsultatsiyalar uchun to‘lov qilasiz",
        reply_markup=InlineKeyboardMarkup([
            [InlineKeyboardButton("🌐 Yangi frontend", url=FRONTEND_URL)]
        ])
    )

    # Send main menu keyboard as separate message
    await update.message.reply_text(
        "Menyudan tanlang:",
        reply_markup=get_main_keyboard()
    )


async def show_clinics(update: Update, context: ContextTypes.DEFAULT_TYPE):
    SEARCH_MODE_USERS.discard(update.effective_user.id)
    FEEDBACK_STATE.pop(update.effective_user.id, None)

    await update.message.reply_text(
        "🏥 Klinikani tanlang:",
        reply_markup=build_clinics_keyboard()
    )


async def contact_info(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "📞 Aloqa uchun admin bilan bog‘laning yoki klinikani tanlab ichidagi shifokorni ko‘ring.",
        reply_markup=get_main_keyboard()
    )


async def status_check(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    status = get_patient_status(user_id)

    if not status:
        await update.message.reply_text(
            "❌ Siz hali ro‘yxatdan o‘tmagansiz.\n\nAvval saytda ro‘yxatdan o‘ting.",
            reply_markup=get_main_keyboard()
        )
        await update.message.reply_text(
            "Davom etish uchun:",
            reply_markup=build_register_payment_keyboard()
        )
        return

    is_registered, is_paid, free_consult_used = status

    if is_registered != 1:
        await update.message.reply_text(
            "❌ Siz hali ro‘yxatdan o‘tmagansiz.",
            reply_markup=get_main_keyboard()
        )
        await update.message.reply_text(
            "Ro‘yxatdan o‘tish uchun:",
            reply_markup=build_register_payment_keyboard()
        )
        return

    if free_consult_used == 0:
        await update.message.reply_text(
            "✅ Sizda 1 marta bepul konsultatsiya mavjud.\n\n"
            "Shifokor bilan bir marta bepul bog‘lanishingiz mumkin.",
            reply_markup=get_main_keyboard()
        )
        return

    if is_paid == 1:
        await update.message.reply_text(
            "✅ Bepul konsultatsiya ishlatilgan.\n"
            "✅ To‘lov tasdiqlangan.\n\n"
            "Siz yana shifokor bilan bog‘lana olasiz.",
            reply_markup=get_main_keyboard()
        )
        return

    await update.message.reply_text(
        "❌ Bepul konsultatsiyangiz ishlatilgan.\n\n"
        "Keyingi konsultatsiya uchun to‘lov qilishingiz kerak.",
        reply_markup=get_main_keyboard()
    )
    await update.message.reply_text(
        "To‘lov qilish uchun:",
        reply_markup=build_payment_keyboard()
    )


async def search_mode(update: Update, context: ContextTypes.DEFAULT_TYPE):
    SEARCH_MODE_USERS.add(update.effective_user.id)
    FEEDBACK_STATE.pop(update.effective_user.id, None)
    await update.message.reply_text(
        "Klinika nomi, shifokor ismi yoki mutaxassisligini yozing:\n\n"
        "Masalan:\n"
        "MedAI\n"
        "Pediatr\n"
        "Dilshod\n"
        "Shifo nevrolog",
        reply_markup=get_main_keyboard()
    )


async def rating_overview(update: Update, context: ContextTypes.DEFAULT_TYPE):
    SEARCH_MODE_USERS.discard(update.effective_user.id)
    FEEDBACK_STATE.pop(update.effective_user.id, None)
    await update.message.reply_text(
        "⭐ Reytinglarni ko'rish:\n\nQaysi reytingni ko'rmoqchisiz?",
        reply_markup=build_rating_type_keyboard()
    )


async def feedback_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    SEARCH_MODE_USERS.discard(update.effective_user.id)
    FEEDBACK_STATE.pop(update.effective_user.id, None)
    await update.message.reply_text(
        "📝 Fikr-mulohaza qoldirish:\n\nNima haqida fikr qoldirmoqchisiz?",
        reply_markup=build_feedback_type_keyboard()
    )


# =========================
# MESSAGES
# =========================
async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text.strip()
    lower_text = text.lower()
    user_id = update.effective_user.id

    if lower_text == "🏥 klinikalar":
        await show_clinics(update, context)
        return

    if lower_text == "🔎 qidirish":
        await search_mode(update, context)
        return

    if lower_text == "✅ holatimni tekshirish":
        await status_check(update, context)
        return

    if lower_text == "📞 aloqa":
        await contact_info(update, context)
        return

    if lower_text == "⭐ reyting":
        await rating_overview(update, context)
        return

    if lower_text == "� baholash":
        await feedback_start(update, context)
        return

    if lower_text == "� qayta boshlash":
        await start(update, context)
        return

    # Check if user is in feedback mode
    if user_id in FEEDBACK_STATE:
        feedback_data = FEEDBACK_STATE[user_id]
        save_feedback(user_id, feedback_data['type'], feedback_data.get('target_id'), text)
        FEEDBACK_STATE.pop(user_id)
        
        await update.message.reply_text(
            "✅ Rahmat! Fikringiz saqlandi.",
            reply_markup=get_main_keyboard()
        )
        return

    if user_id in SEARCH_MODE_USERS:
        clean_text = " ".join(text.split())
        results = search_doctors(clean_text)

        if results:
            await update.message.reply_text(
                f"🔎 '{clean_text}' bo‘yicha natijalar:",
                reply_markup=build_search_results_keyboard(results)
            )
        else:
            await update.message.reply_text(
                "Hech narsa topilmadi.\n\n"
                "Masalan:\n"
                "MedAI\n"
                "Pediatr\n"
                "Dilshod\n"
                "Shifo nevrolog",
                reply_markup=get_main_keyboard()
            )

        SEARCH_MODE_USERS.discard(user_id)
        return

    await update.message.reply_text(
        "Iltimos, menyudan foydalaning.",
        reply_markup=get_main_keyboard()
    )


# =========================
# INLINE BUTTONS
# =========================
async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    user_id = query.from_user.id
    data = query.data

    await query.answer()

    if data == "back_main":
        SEARCH_MODE_USERS.discard(user_id)
        FEEDBACK_STATE.pop(user_id, None)
        await query.message.reply_text(
            "Bosh menyuga qaytdingiz.",
            reply_markup=get_main_keyboard()
        )
        return

    if data == "show_clinics":
        await query.message.reply_text(
            "🏥 Klinikani tanlang:",
            reply_markup=build_clinics_keyboard()
        )
        return

    if data.startswith("clinic_"):
        clinic_id = int(data.split("_")[1])
        clinic = get_clinic_by_id(clinic_id)

        if not clinic:
            await query.message.reply_text("Klinika topilmadi.")
            return

        avg_rating, _ = get_clinic_rating_stats(clinic_id)
        current_rating = int(avg_rating) if avg_rating > 0 else 0

        await query.message.reply_text(
            format_clinic_info(clinic),
            reply_markup=get_main_keyboard()
        )
        
        await query.message.reply_text(
            "📊 Klinikani baholang:",
            reply_markup=build_star_rating_keyboard('clinic', clinic_id, current_rating)
        )

        await query.message.reply_text(
            "🩺 Shu klinikadagi shifokorlar:",
            reply_markup=build_clinic_doctors_keyboard(clinic_id)
        )
        return

    if data.startswith("doctor_"):
        doctor_id = int(data.split("_")[1])
        doctor = get_doctor_by_id(doctor_id)

        if not doctor:
            await query.message.reply_text("Shifokor topilmadi.")
            return

        _, clinic_id, _, _, _, _, _, _ = doctor
        avg_rating, _ = get_doctor_rating_stats(doctor_id)
        current_rating = int(avg_rating) if avg_rating > 0 else 0

        await query.message.reply_text(
            format_doctor_info(doctor),
            reply_markup=get_main_keyboard()
        )
        
        await query.message.reply_text(
            "📊 Shifokorni baholang:",
            reply_markup=build_star_rating_keyboard('doctor', doctor_id, current_rating)
        )

        await query.message.reply_text(
            "Shifokor bilan bog'lanish uchun:",
            reply_markup=build_contact_button(doctor_id, clinic_id)
        )
        return

    if data.startswith("contact_"):
        doctor_id = int(data.split("_")[1])
        doctor = get_doctor_by_id(doctor_id)

        if not doctor:
            await query.message.reply_text("Shifokor topilmadi.")
            return

        consult_status = can_get_consultation(user_id)

        if consult_status == "not_registered":
            await query.message.reply_text(
                "❌ Siz hali ro‘yxatdan o‘tmagansiz.\n\n"
                "Avval ro‘yxatdan o‘ting.",
                reply_markup=get_main_keyboard()
            )
            await query.message.reply_text(
                "Davom etish uchun:",
                reply_markup=build_register_payment_keyboard()
            )
            return

        if consult_status == "free_allowed":
            mark_free_consult_used(user_id)

            await query.message.reply_text(
                "🎁 Siz 1 martalik bepul konsultatsiyadan foydalandingiz.\n\n"
                "Keyingi konsultatsiya uchun to‘lov talab qilinadi.",
                reply_markup=get_main_keyboard()
            )
            await query.message.reply_text(
                format_contact_info(doctor),
                reply_markup=get_main_keyboard()
            )
            return

        if consult_status == "paid_allowed":
            await query.message.reply_text(
                format_contact_info(doctor),
                reply_markup=get_main_keyboard()
            )
            return

        if consult_status == "payment_required":
            await query.message.reply_text(
                "❌ Sizning bepul konsultatsiyangiz ishlatilgan.\n\n"
                "Keyingi konsultatsiya uchun to‘lov qilishingiz kerak.",
                reply_markup=get_main_keyboard()
            )
            await query.message.reply_text(
                "To‘lov qilish uchun tugmani bosing:",
                reply_markup=build_payment_keyboard()
            )
            return

    # Rating callbacks
    if data.startswith("rate_clinic_"):
        parts = data.split("_")
        clinic_id = int(parts[2])
        stars = int(parts[3])
        
        save_clinic_rating(user_id, clinic_id, stars)
        avg_rating, count = get_clinic_rating_stats(clinic_id)
        
        # Update the message with new rating
        await query.message.edit_text(
            f"✅ Bahoyingiz saqlandi: {'⭐' * stars}\n\n"
            f"📊 Yangi reyting: {'⭐' * int(avg_rating)} ({avg_rating:.1f}/5, {count} baho)",
            reply_markup=build_star_rating_keyboard('clinic', clinic_id, int(avg_rating))
        )
        return

    if data.startswith("rate_doctor_"):
        parts = data.split("_")
        doctor_id = int(parts[2])
        stars = int(parts[3])
        
        save_doctor_rating(user_id, doctor_id, stars)
        avg_rating, count = get_doctor_rating_stats(doctor_id)
        
        # Update the message with new rating
        await query.message.edit_text(
            f"✅ Bahoyingiz saqlandi: {'⭐' * stars}\n\n"
            f"📊 Yangi reyting: {'⭐' * int(avg_rating)} ({avg_rating:.1f}/5, {count} baho)",
            reply_markup=build_star_rating_keyboard('doctor', doctor_id, int(avg_rating))
        )
        return

    # Rating overview callbacks
    if data == "rating_clinics":
        top_clinics = get_top_clinics()
        
        if not top_clinics:
            await query.message.reply_text(
                "🏥 Hali klinikalar baholanmagan.",
                reply_markup=build_rating_type_keyboard()
            )
            return
        
        text = "🏥 Klinikalar reytingi:\n\n"
        for i, (clinic_id, name, avg_stars, count) in enumerate(top_clinics, 1):
            stars_display = "⭐" * int(avg_stars)
            text += f"{i}. {name}\n   {stars_display} ({avg_stars:.1f}/5, {count} baho)\n\n"
        
        await query.message.reply_text(text, reply_markup=build_rating_type_keyboard())
        return

    if data == "rating_doctors":
        top_doctors = get_top_doctors()
        
        if not top_doctors:
            await query.message.reply_text(
                "👨‍⚕️ Hali shifokorlar baholanmagan.",
                reply_markup=build_rating_type_keyboard()
            )
            return
        
        text = "👨‍⚕️ Shifokorlar reytingi:\n\n"
        for i, (doctor_id, full_name, specialty, clinic_name, avg_stars, count) in enumerate(top_doctors, 1):
            stars_display = "⭐" * int(avg_stars)
            text += f"{i}. {full_name} ({specialty})\n   🏥 {clinic_name}\n   {stars_display} ({avg_stars:.1f}/5, {count} baho)\n\n"
        
        await query.message.reply_text(text, reply_markup=build_rating_type_keyboard())
        return

    # Feedback type selection
    if data.startswith("feedback_type_"):
        feedback_type = data.split("_")[2]  # clinic, doctor, or general
        
        if feedback_type == "clinic":
            # Show clinics for feedback
            clinics = get_clinics()
            keyboard = []
            for clinic in clinics:
                clinic_id, name, _, _, _ = clinic
                keyboard.append([InlineKeyboardButton(name, callback_data=f"feedback_clinic_{clinic_id}")])
            keyboard.append([InlineKeyboardButton("🏠 Bosh menyu", callback_data="back_main")])
            
            await query.message.reply_text(
                "🏥 Qaysi klinika haqida fikr qoldirmoqchisiz?",
                reply_markup=InlineKeyboardMarkup(keyboard)
            )
            return
        
        if feedback_type == "doctor":
            # Show clinics first, then doctors
            await query.message.reply_text(
                "👨‍⚕️ Avval klinikani tanlang:",
                reply_markup=build_clinics_keyboard()
            )
            # Set a flag to indicate we're in feedback doctor selection mode
            FEEDBACK_STATE[user_id] = {'type': 'doctor_select', 'target_id': None}
            return
        
        if feedback_type == "general":
            FEEDBACK_STATE[user_id] = {'type': 'general', 'target_id': None}
            await query.message.reply_text(
                "🤖 Bot haqida fikringizni yozing:",
                reply_markup=get_main_keyboard()
            )
            return

    # Feedback clinic selected
    if data.startswith("feedback_clinic_"):
        clinic_id = int(data.split("_")[2])
        FEEDBACK_STATE[user_id] = {'type': 'clinic', 'target_id': clinic_id}
        
        clinic = get_clinic_by_id(clinic_id)
        clinic_name = clinic[1] if clinic else "Tanlangan klinika"
        
        await query.message.reply_text(
            f"🏥 {clinic_name} haqida fikringizni yozing:",
            reply_markup=get_main_keyboard()
        )
        return

    # Check if we're in feedback doctor selection mode (special handling)
    if user_id in FEEDBACK_STATE and FEEDBACK_STATE[user_id].get('type') == 'doctor_select' and data.startswith("clinic_"):
        clinic_id = int(data.split("_")[1])
        doctors = get_doctors_by_clinic(clinic_id)
        
        keyboard = []
        for doctor in doctors:
            doctor_id, _, full_name, specialty, _, _, _, _ = doctor
            keyboard.append([InlineKeyboardButton(f"{full_name} - {specialty}", callback_data=f"feedback_doctor_{doctor_id}")])
        keyboard.append([InlineKeyboardButton("⬅️ Klinikalar", callback_data="feedback_type_doctor")])
        keyboard.append([InlineKeyboardButton("🏠 Bosh menyu", callback_data="back_main")])
        
        await query.message.reply_text(
            "👨‍⚕️ Qaysi shifokor haqida fikr qoldirmoqchisiz?",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )
        return

    # Feedback doctor selected
    if data.startswith("feedback_doctor_"):
        doctor_id = int(data.split("_")[2])
        FEEDBACK_STATE[user_id] = {'type': 'doctor', 'target_id': doctor_id}
        
        doctor = get_doctor_by_id(doctor_id)
        doctor_name = doctor[2] if doctor else "Tanlangan shifokor"
        
        await query.message.reply_text(
            f"👨‍⚕️ {doctor_name} haqida fikringizni yozing:",
            reply_markup=get_main_keyboard()
        )
        return


# =========================
# ERROR HANDLER
# =========================
async def error_handler(update, context):
    print(f"Xatolik: {context.error}")


# =========================
# MAIN
# =========================
def main():
    init_db()
    seed_data()

    app = (
        Application.builder()
        .token(TELEGRAM_BOT_TOKEN)
        .connect_timeout(30)
        .read_timeout(30)
        .write_timeout(30)
        .pool_timeout(30)
        .build()
    )

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("clinics", show_clinics))
    app.add_handler(CommandHandler("search", search_mode))
    app.add_handler(CommandHandler("status", status_check))
    app.add_handler(CommandHandler("contact", contact_info))

    app.add_handler(CallbackQueryHandler(button_handler))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))

    app.add_error_handler(error_handler)

    print("Klinika bot ishga tushdi ✅")
    app.run_polling()


if __name__ == "__main__":
    main()