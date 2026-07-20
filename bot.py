import sqlite3

from telegram import (
    Update,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    KeyboardButton,
    ReplyKeyboardMarkup,
    ReplyKeyboardRemove
)

from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    MessageHandler,
    ContextTypes,
    ConversationHandler,
    filters
)


# =========================l
# SOZLAMALAR
# =========================

import os

TOKEN = os.getenv("TOKEN")

YOUTUBE_LINK = "https://www.youtube.com/@23.romance"

TELEGRAM_CHANNEL = "@romance23love"

ADMIN_ID = 6333475993

MIN_WITHDRAW = 15000

REFERRAL_REWARD = 1000


# =========================
# DATABASE
# =========================

db = sqlite3.connect(
    "bot.db",
    check_same_thread=False
)

cursor = db.cursor()


cursor.execute("""
CREATE TABLE IF NOT EXISTS users (
    user_id INTEGER PRIMARY KEY,
    phone TEXT,
    name TEXT,
    balance INTEGER DEFAULT 0,
    registered INTEGER DEFAULT 0,
    referrer_id INTEGER
)
""")


cursor.execute("""
CREATE TABLE IF NOT EXISTS referrals (
    user_id INTEGER PRIMARY KEY,
    referrer_id INTEGER
)
""")


cursor.execute("""
CREATE TABLE IF NOT EXISTS withdrawals (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    amount INTEGER,
    card TEXT,
    status TEXT
)
""")


db.commit()


# =========================
# HOLATLAR
# =========================

PHONE, NAME, WITHDRAW_AMOUNT, CARD, PROMO = range(5)


# =========================
# ASOSIY MENYU
# =========================

def main_menu():

    keyboard = [
        ["💰 Pul ishlash", "💳 Balans"],
        ["💸 Pul yechish", "🎁 Promokod"]
    ]

    return ReplyKeyboardMarkup(
        keyboard,
        resize_keyboard=True
    )


# =========================
# BEKOR QILISH
# =========================

def cancel_menu():

    return ReplyKeyboardMarkup(
        [
            ["❌ Bekor qilish"]
        ],
        resize_keyboard=True
    )


# =========================
# START
# =========================

async def start(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):

    user_id = update.effective_user.id

    referrer_id = None

    if context.args:

        try:

            referrer_id = int(
                context.args[0]
            )

            if referrer_id == user_id:

                referrer_id = None

        except:

            referrer_id = None


    cursor.execute(
        "SELECT user_id FROM users WHERE user_id = ?",
        (user_id,)
    )

    user = cursor.fetchone()


    if not user:

        cursor.execute(
            """
            INSERT INTO users
            (user_id, balance, registered, referrer_id)
            VALUES (?, 0, 0, ?)
            """,
            (
                user_id,
                referrer_id
            )
        )

        db.commit()


    keyboard = [

        [
            InlineKeyboardButton(
                "🔴 YouTube kanalga obuna bo'lish",
                url=YOUTUBE_LINK
            )
        ],

        [
            InlineKeyboardButton(
                "📢 Telegram kanalga qo'shilish",
                url="https://t.me/romance23love"
            )
        ],

        [
            InlineKeyboardButton(
                "✅ Tekshirish",
                callback_data="check"
            )
        ]

    ]


    await update.message.reply_text(

        "🤖 Botdan foydalanish uchun "
        "kanallarimizga obuna bo'ling 👇",

        reply_markup=InlineKeyboardMarkup(
            keyboard
        )

    )


# =========================
# OBUNANI TEKSHIRISH
# =========================

async def check_subscription(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):

    query = update.callback_query

    await query.answer()

    user_id = query.from_user.id


    try:

        member = await context.bot.get_chat_member(

            chat_id=TELEGRAM_CHANNEL,

            user_id=user_id

        )


        if member.status not in [

            "member",

            "administrator",

            "creator"

        ]:

            await query.answer(

                "❌ Avval Telegram kanalga obuna bo'ling!",

                show_alert=True

            )

            return ConversationHandler.END


        cursor.execute(

            """
            SELECT registered
            FROM users
            WHERE user_id = ?
            """,

            (user_id,)

        )

        user = cursor.fetchone()


        if user and user[0] == 1:

            await query.message.reply_text(

                "Siz allaqachon ro'yxatdan o'tgansiz 👇",

                reply_markup=main_menu()

            )

            return ConversationHandler.END


        await query.message.reply_text(

            "📱 Ro'yxatdan o'tish uchun "
            "telefon raqamingizni yuboring:",

            reply_markup=ReplyKeyboardMarkup(

                [

                    [

                        KeyboardButton(

                            "📱 Telefon raqamni yuborish",

                            request_contact=True

                        )

                    ]

                ],

                resize_keyboard=True,

                one_time_keyboard=True

            )

        )


        return PHONE


    except Exception as error:

        print(error)

        await query.answer(

            "❌ Obunani tekshirib bo'lmadi!",

            show_alert=True

        )

        return ConversationHandler.END


# =========================
# TELEFON RAQAM
# =========================

async def get_phone(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):

    user_id = update.effective_user.id

    phone = update.message.contact.phone_number


    cursor.execute(

        """
        UPDATE users
        SET phone = ?
        WHERE user_id = ?
        """,

        (
            phone,
            user_id
        )

    )

    db.commit()


    await update.message.reply_text(

        "👤 Endi ism va familiyangizni yozing:",

        reply_markup=ReplyKeyboardRemove()

    )


    return NAME


# =========================
# ISM FAMILIYA
# =========================

async def get_name(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):

    user_id = update.effective_user.id

    name = update.message.text


    cursor.execute(

        """
        UPDATE users
        SET name = ?, registered = 1
        WHERE user_id = ?
        """,

        (
            name,
            user_id
        )

    )

    db.commit()


    cursor.execute(

        """
        SELECT referrer_id
        FROM users
        WHERE user_id = ?
        """,

        (user_id,)

    )

    result = cursor.fetchone()


    if result and result[0]:

        referrer_id = result[0]


        cursor.execute(

            """
            SELECT user_id
            FROM referrals
            WHERE user_id = ?
            """,

            (user_id,)

        )

        already = cursor.fetchone()


        if not already:

            cursor.execute(

                """
                UPDATE users
                SET balance = balance + ?
                WHERE user_id = ?
                """,

                (
                    REFERRAL_REWARD,
                    referrer_id
                )

            )


            cursor.execute(

                """
                INSERT INTO referrals
                (user_id, referrer_id)
                VALUES (?, ?)
                """,

                (
                    user_id,
                    referrer_id
                )

            )


            db.commit()


            try:

                await context.bot.send_message(

                    chat_id=referrer_id,

                    text=(
                        "🎉 Sizga yangi odam taklif qilgani "
                        "uchun 1000 so'm qo'shildi!"
                    )

                )

            except:

                pass


    await update.message.reply_text(

        "✅ Ro'yxatdan o'tish muvaffaqiyatli yakunlandi!",

        reply_markup=main_menu()

    )


    return ConversationHandler.END


# =========================
# PUL ISHLASH
# =========================

async def earn_money(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):

    user_id = update.effective_user.id

    bot_username = context.bot.username

    link = (
        f"https://t.me/"
        f"{bot_username}"
        f"?start={user_id}"
    )


    await update.message.reply_text(

        "💰 Pul ishlash\n\n"

        "Do'stlaringizni botga taklif qiling.\n"

        "Har bir ro'yxatdan o'tgan odam uchun "
        "1000 so'm beriladi.\n\n"

        f"👥 Sizning taklif havolangiz:\n"
        f"{link}",

        reply_markup=main_menu()

    )


# =========================
# BALANS
# =========================

async def balance(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):

    user_id = update.effective_user.id


    cursor.execute(

        """
        SELECT balance
        FROM users
        WHERE user_id = ?
        """,

        (user_id,)

    )

    result = cursor.fetchone()


    money = 0


    if result:

        money = result[0]


    await update.message.reply_text(

        "💳 Sizning balansingiz:\n\n"

        f"💰 {money:,} so'm".replace(",", " "),

        reply_markup=main_menu()

    )


# =========================
# PUL YECHISH BOSHLASH
# =========================

async def withdraw_start(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):

    await update.message.reply_text(

        "💸 Qancha pul yechmoqchisiz?\n\n"

        "✍️ Summani so'mda yozing:",

        reply_markup=cancel_menu()

    )


    return WITHDRAW_AMOUNT


# =========================
# PUL SUMMASI
# =========================

async def get_withdraw_amount(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):

    text = update.message.text


    if text == "❌ Bekor qilish":

        await update.message.reply_text(

            "❌ Pul yechish bekor qilindi.",

            reply_markup=main_menu()

        )

        return ConversationHandler.END


    try:

        amount = int(

            text.replace(" ", "")

        )

    except:

        await update.message.reply_text(

            "❌ Faqat raqam kiriting!\n\n"

            "Masalan: 15000",

            reply_markup=cancel_menu()

        )

        return WITHDRAW_AMOUNT


    if amount < MIN_WITHDRAW:

        await update.message.reply_text(

            "❌ Minimal pul yechish summasi "
            "15 000 so'm!",

            reply_markup=cancel_menu()

        )

        return WITHDRAW_AMOUNT


    user_id = update.effective_user.id


    cursor.execute(

        """
        SELECT balance
        FROM users
        WHERE user_id = ?
        """,

        (user_id,)

    )

    result = cursor.fetchone()


    balance_money = 0


    if result:

        balance_money = result[0]


    if balance_money < amount:

        await update.message.reply_text(

            "❌ Balansingizda yetarli mablag' yo'q!\n\n"

            f"💳 Balans: "
            f"{balance_money:,} so'm".replace(",", " "),

            reply_markup=main_menu()

        )

        return ConversationHandler.END


    context.user_data["withdraw_amount"] = amount


    await update.message.reply_text(

        "💳 Karta raqamingizni yozib qoldiring:",

        reply_markup=cancel_menu()

    )


    return CARD


# =========================
# KARTA RAQAMI
# =========================

async def get_card(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):

    text = update.message.text


    if text == "❌ Bekor qilish":

        await update.message.reply_text(

            "❌ Pul yechish bekor qilindi.",

            reply_markup=main_menu()

        )

        context.user_data.clear()

        return ConversationHandler.END


    user_id = update.effective_user.id

    card = text


    amount = context.user_data.get(

        "withdraw_amount"

    )


    if not amount:

        await update.message.reply_text(

            "❌ So'rov muddati tugagan.",

            reply_markup=main_menu()

        )

        return ConversationHandler.END


    cursor.execute(

        """
        UPDATE users
        SET balance = balance - ?
        WHERE user_id = ?
        """,

        (
            amount,
            user_id
        )

    )


    cursor.execute(

        """
        INSERT INTO withdrawals
        (user_id, amount, card, status)
        VALUES (?, ?, ?, ?)
        """,

        (
            user_id,
            amount,
            card,
            "pending"
        )

    )


    db.commit()


    await update.message.reply_text(

        "✅ So'rov adminlarga yuborildi.\n\n"

        "💰 Tez orada pulingiz tushadi.",

        reply_markup=main_menu()

    )


    user = update.effective_user


    await context.bot.send_message(

        chat_id=ADMIN_ID,

        text=(

            "💸 YANGI PUL YECHISH SO'ROVI\n\n"

            f"👤 Ism: {user.full_name}\n"

            f"🆔 ID: {user_id}\n"

            f"💰 Summa: "
            f"{amount:,} so'm\n"

            f"💳 Karta: {card}"

        ).replace(",", " ")

    )


    context.user_data.clear()


    return ConversationHandler.END


# =========================
# PROMOKOD
# =========================

async def promo_start(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):

    await update.message.reply_text(

        "🎁 Promokodingizni shu yerga yozing:",

        reply_markup=cancel_menu()

    )


    return PROMO


# =========================
# PROMOKOD TEKSHIRISH
# =========================

async def promo_check(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):

    if update.message.text == "❌ Bekor qilish":

        await update.message.reply_text(

            "❌ Promokod kiritish bekor qilindi.",

            reply_markup=main_menu()

        )

        return ConversationHandler.END


    await update.message.reply_text(

        "❌ Promokod topilmadi",

        reply_markup=main_menu()

    )


    return ConversationHandler.END


# =========================
# BEKOR QILISH
# =========================

async def cancel(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):

    context.user_data.clear()


    await update.message.reply_text(

        "❌ Amal bekor qilindi.",

        reply_markup=main_menu()

    )


    return ConversationHandler.END


# =========================
# BOTNI ISHGA TUSHIRISH
# =========================

def main():

    app = Application.builder().token(TOKEN).build()


    registration = ConversationHandler(

        entry_points=[

            CallbackQueryHandler(

                check_subscription,

                pattern="^check$"

            )

        ],

        states={

            PHONE: [

                MessageHandler(

                    filters.CONTACT,

                    get_phone

                )

            ],

            NAME: [

                MessageHandler(

                    filters.TEXT & ~filters.COMMAND,

                    get_name

                )

            ]

        },

        fallbacks=[

            MessageHandler(

                filters.Regex(
                    "^❌ Bekor qilish$"
                ),

                cancel

            )

        ],

        per_message=False

    )


    withdrawal = ConversationHandler(

        entry_points=[

            MessageHandler(

                filters.Regex(
                    "^💸 Pul yechish$"
                ),

                withdraw_start

            )

        ],

        states={

            WITHDRAW_AMOUNT: [

                MessageHandler(

                    filters.Regex(
                        "^❌ Bekor qilish$"
                    ),

                    cancel

                ),

                MessageHandler(

                    filters.TEXT & ~filters.COMMAND,

                    get_withdraw_amount

                )

            ],

            CARD: [

                MessageHandler(

                    filters.Regex(
                        "^❌ Bekor qilish$"
                    ),

                    cancel

                ),

                MessageHandler(

                    filters.TEXT & ~filters.COMMAND,

                    get_card

                )

            ]

        },

        fallbacks=[

            MessageHandler(

                filters.Regex(
                    "^❌ Bekor qilish$"
                ),

                cancel

            )

        ],

        per_message=False

    )


    promo = ConversationHandler(

        entry_points=[

            MessageHandler(

                filters.Regex(
                    "^🎁 Promokod$"
                ),

                promo_start

            )

        ],

        states={

            PROMO: [

                MessageHandler(

                    filters.Regex(
                        "^❌ Bekor qilish$"
                    ),

                    cancel

                ),

                MessageHandler(

                    filters.TEXT & ~filters.COMMAND,

                    promo_check

                )

            ]

        },

        fallbacks=[

            MessageHandler(

                filters.Regex(
                    "^❌ Bekor qilish$"
                ),

                cancel

            )

        ],

        per_message=False

    )


    app.add_handler(

        CommandHandler(
            "start",
            start
        )

    )


    app.add_handler(registration)

    app.add_handler(withdrawal)

    app.add_handler(promo)


    app.add_handler(

        MessageHandler(

            filters.Regex(
                "^💰 Pul ishlash$"
            ),

            earn_money

        )

    )


    app.add_handler(

        MessageHandler(

            filters.Regex(
                "^💳 Balans$"
            ),

            balance

        )

    )


    app.run_polling()


if __name__ == "__main__":

    main()
