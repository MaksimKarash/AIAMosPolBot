# handlers.py
import os
from collections import Counter
from aiogram import Router, F
from aiogram.filters import CommandStart, Command
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup
from aiogram.enums import ChatAction

import csv
from collections import defaultdict
from aiogram.types import FSInputFile
from openpyxl import Workbook

import difflib

# Импортируем наши модули
from questions import QUESTIONS
from keyboards import get_main_menu, get_category_menu, get_answer_menu
from logger import logger, feedback_logger
from ai_client import ask_ai
from prompts import SYSTEM_PROMPT

router = Router()

# ═══════════════════════════════════════════════════════════════
# 1. КОМАНДЫ
# ═══════════════════════════════════════════════════════════════


@router.message(CommandStart())
async def cmd_start(message: Message) -> None:
    await message.answer(
        f"Привет, {message.from_user.first_name}! 👋\n"
        "Я — ассистент первокурсника.\n"
        "Выбери категорию на клавиатуре внизу или просто напиши свой вопрос текстом:",
        reply_markup=get_main_menu()
    )


@router.message(Command("help"))
async def cmd_help(message: Message) -> None:
    await message.answer(
        "Я умею отвечать двумя способами:\n\n"
        "1️⃣ Нажми на кнопку с нужной категорией (Учёба, Навигация и т.д.), чтобы найти готовый ответ.\n"
        "2️⃣ Или просто напиши свой вопрос текстом прямо в чат (например: «Как получить справку?»), и я постараюсь ответить с помощью нейросети!",
        reply_markup=get_main_menu()
    )


@router.message(Command("stats"))
async def cmd_stats(message: Message):
    # Список ID тех, кому разрешено смотреть статистику и делать выгрузку
    ALLOWED_IDS = [876899591] # <-- Вставь сюда свой ID и ID тех, кому доверяешь

    if message.from_user.id not in ALLOWED_IDS:
        await message.answer("У вас нет прав для этой команды.")
        return  


    try:
        if not os.path.exists('feedback_logs.txt'):
            await message.answer("Файл с логами еще не создан.")
            return

        with open('feedback_logs.txt', 'r', encoding='utf-8') as f:
            lines = f.readlines()

        up_votes = 0
        down_votes = 0
        bad_questions_ids = []

        for line in lines:
            if "поставил 👍" in line:
                up_votes += 1
            elif "поставил 👎" in line:
                down_votes += 1
                q_id = None
                if "'" in line:
                    q_id = line.split("'")[1]
                elif '"' in line:
                    q_id = line.split('"')[1]
                if q_id:
                    bad_questions_ids.append(q_id)

        total = up_votes + down_votes
        if total == 0:
            await message.answer("Пока нет ни одной оценки.")
            return

        percent = int((up_votes / total) * 100)
        text = (
            f"📊 <b>Статистика оценок:</b>\n\n"
            f"Всего оценок: {total}\n"
            f"👍 Помогло: {up_votes} ({percent}%)\n"
            f"👎 Не помогло: {down_votes}\n\n"
        )

        if bad_questions_ids:
            text += "⚠️ <b>Топ проблемных вопросов:</b>\n"
            counter = Counter(bad_questions_ids)
            top_3 = counter.most_common(3)
            for q_id, count in top_3:
                if q_id not in QUESTIONS:
                    continue
                q_text = QUESTIONS[q_id]["question"]
                if len(q_text) > 40:
                    q_text = q_text[:37] + "..."
                text += f"• {q_text} — {count} 👎\n"
        else:
            text += "🎉 Отлично! Пока нет ни одного вопроса с 👎.\n"

        if percent >= 80:
            text += "\n🔥 Отличный результат!"
        elif percent >= 50:
            text += "\n🙂 Хорошо, но есть куда расти."
        else:
            text += "\n⚠️ Внимание! Надо доработать вопросы."

        await message.answer(text)
    except Exception as e:
        await message.answer(f"Ошибка: {e}") 


@router.message(Command("export"))
async def cmd_export(message: Message):
    # Список ID тех, кому разрешено смотреть статистику и делать выгрузку
    ALLOWED_IDS = [876899591] # <-- Вставь сюда свой ID и ID тех, кому доверяешь

    if message.from_user.id not in ALLOWED_IDS:
        await message.answer("У вас нет прав для этой команды.")
        return

    if not os.path.exists('feedback_logs.txt'):
        await message.answer("Файл с логами еще не создан.")
        return

    await message.answer("⏳ Собираю статистику и формирую Excel-файл...")

    try:
        stats = defaultdict(lambda: {"up": 0, "down": 0})
        with open('feedback_logs.txt', 'r', encoding='utf-8') as f:
            lines = f.readlines()

        for line in lines:
            q_id = None
            if "'" in line:
                q_id = line.split("'")[1]
            elif '"' in line:
                q_id = line.split('"')[1]

            if q_id:
                if "поставил 👍" in line:
                    stats[q_id]["up"] += 1
                elif "поставил 👎" in line:
                    stats[q_id]["down"] += 1

        # Создаем настоящую книгу Excel
        wb = Workbook()
        ws = wb.active
        ws.title = "Статистика ответов"

        # Записываем заголовки
        ws.append(["ID Вопроса", "Текст вопроса", "👍 Помогло", "👎 Не помогло", "Всего оценок", "Процент полезности"])

        # Заполняем данными
        for q_id, counts in stats.items():
            up = counts["up"]
            down = counts["down"]
            total = up + down
            q_text = QUESTIONS.get(q_id, {}).get("question", "Вопрос удален или переименован")
            percent = f"{int((up / total) * 100)}%" if total > 0 else "0%"
            
            ws.append([q_id, q_text, up, down, total, percent])

        # Автоматически расширяем столбцы, чтобы текст влезал
        for col in ws.columns:
            max_length = 0
            column = col[0].column_letter
            for cell in col:
                try:
                    if len(str(cell.value)) > max_length:
                        max_length = len(str(cell.value))
                except:
                    pass
            ws.column_dimensions[column].width = max_length + 3

        filename = "statistics_report.xlsx"
        wb.save(filename)

        # Отправляем пользователю
        file_to_send = FSInputFile(filename)
        await message.answer_document(
            document=file_to_send, 
            caption="📊 Готовая статистика в Excel. Открывается двойным кликом!"
        )
        
        # Удаляем файл с сервера, чтобы не засорять память
        os.remove(filename)

    except Exception as e:
        await message.answer(f"Ошибка при создании отчета: {e}")

# ═══════════════════════════════════════════════════════════════
# 2. КНОПКИ КАТЕГОРИЙ И ВОПРОСОВ (CALLBACK)
# ═══════════════════════════════════════════════════════════════


# Обработка нажатий на нижние кнопки меню
@router.message(F.text == "📚 Учеба, расписание")
async def show_study(message: Message) -> None:
    await message.answer("Вопросы по учебе и расписанию:", reply_markup=get_category_menu("Учеба, расписание"))

@router.message(F.text == "📝 Сессии и перевод")
async def show_sessions(message: Message) -> None:
    await message.answer("Вопросы по сессиям и переводу:", reply_markup=get_category_menu("Сессии и перевод"))

@router.message(F.text == "💼 ПД и ДПО")
async def show_pd(message: Message) -> None:
    await message.answer("Вопросы по проектной деятельности и ДПО:", reply_markup=get_category_menu("ПД и ДПО"))

@router.message(F.text == "🗺 Корпуса и навигация")
async def show_campus_nav(message: Message) -> None:
    await message.answer("Вопросы по корпусам и навигации:", reply_markup=get_category_menu("Корпуса и навигация"))

@router.message(F.text == "📍 Навигация")
async def show_nav(message: Message) -> None:
    await message.answer("Вопросы по навигации:", reply_markup=get_category_menu("Навигация"))

@router.message(F.text == "🏠 Общежитие")
async def show_dorm(message: Message) -> None:
    await message.answer("Вопросы по общежитию:", reply_markup=get_category_menu("Общежитие"))

@router.message(F.text == "💰 Стипендия")
async def show_scholarship(message: Message) -> None:
    await message.answer("Вопросы по стипендии:", reply_markup=get_category_menu("Стипендия"))

@router.message(F.text == "📋 Документы")
async def show_docs(message: Message) -> None:
    await message.answer("Вопросы по документам:", reply_markup=get_category_menu("Административное"))

@router.message(F.text == "🆘 Помощь")
async def show_help(message: Message) -> None:
    await message.answer(
        "Я умею отвечать двумя способами:\n\n"
        "1️⃣ Нажми на кнопку с нужной категорией внизу, чтобы найти готовый ответ.\n"
        "2️⃣ Или просто напиши свой вопрос текстом прямо в чат, и я постараюсь ответить с помощью нейросети!"
    )


@router.callback_query(F.data.startswith("q_"))
async def show_answer(callback: CallbackQuery) -> None:
    q_id = callback.data[2:]

    if q_id in QUESTIONS:
        q = QUESTIONS[q_id]
        logger.info(f"User {callback.from_user.id} asked: {q['question']}")

        # Формируем базовый текст ответа
        text = (
            f"📖 <b>{q['question']}</b>\n\n"
            f"{q['answer']}\n\n"
            f"<i>Источник: {q['source']}</i>"
        )

        # ПРОВЕРЯЕМ СТАТИСТИКУ (Плюсы и Минусы)
        up_count, down_count = get_ratings(q_id)
        total_votes = up_count + down_count
        
        if total_votes > 0:
            # Красиво оформляем блок статистики
            text += f"\n\n📊 <i>Оценка пользователей: 👍 {up_count}  |  👎 {down_count}</i>"
            
            # Если дизлайков много (например, 3 и больше, и их больше чем лайков), добавляем плашку
            if down_count >= 3 and down_count > up_count:
                text += f"\n⚠️ <i>Внимание: студенты часто отмечают этот ответ как неточный.</i>"

        await callback.message.edit_text(text, reply_markup=get_answer_menu(q['category'], q_id))
    else:
        await callback.message.answer("Вопрос не найден.")
    await callback.answer()


@router.callback_query(F.data.startswith("rate_"))
async def handle_rating(callback: CallbackQuery) -> None:
    data = callback.data.split("_", 2)
    rating_type = data[1]
    question_id = data[2]

    if question_id not in QUESTIONS:
        await callback.answer("Этот вопрос устарел. Вызовите меню заново: /start", show_alert=True)
        return

    username = callback.from_user.username or callback.from_user.first_name

    if rating_type == "up":
        feedback_logger.info(f"@{username} поставил 👍 вопросу '{question_id}'")
        await callback.answer("Спасибо за оценку! Рад, что помог 😊")
    else:
        feedback_logger.info(f"@{username} поставил 👎 вопросу '{question_id}'")
        await callback.answer("Спасибо за фидбек! Мы поработаем над этим 🛠")

    try:
        current_markup = callback.message.reply_markup
        if current_markup and current_markup.inline_keyboard:
            new_keyboard = current_markup.inline_keyboard[1:]
            new_markup = InlineKeyboardMarkup(inline_keyboard=new_keyboard)
            await callback.message.edit_reply_markup(reply_markup=new_markup)
    except Exception:
        pass


@router.callback_query(F.data.startswith("back_"))
async def back_to_category(callback: CallbackQuery) -> None:
    # Достаем название категории из callback_data (например, из "back_Навигация" получаем "Навигация")
    category = callback.data.split("_", 1)[1] 
    
    # Редактируем текущее сообщение, возвращая список вопросов этой категории
    await callback.message.edit_text(
        f"Выбери вопрос по теме <b>«{category}»</b>:", 
        reply_markup=get_category_menu(category)
    )
    await callback.answer()




@router.callback_query(F.data == "help")
async def help_callback(callback: CallbackQuery) -> None:
    await callback.message.answer(
        "Я умею отвечать двумя способами:\n\n"
        "1️⃣ Нажми на кнопку с нужной категорией, чтобы найти готовый ответ.\n"
        "2️⃣ Или просто напиши свой вопрос текстом прямо в чат, и я постараюсь ответить с помощью нейросети!"
    )
    await callback.answer()

# ═══════════════════════════════════════════════════════════════
# 3. ОБРАБОТЧИК ИИ (Должен быть ВЫШЕ Fallback!)
# ═══════════════════════════════════════════════════════════════
# Ловит весь текст, КРОМЕ команд (начинающихся с /)

# Список текстов кнопок, которые ИИ должен игнорировать
MENU_TEXTS = ["📚 Учеба, расписание", "📝 Сессии и перевод", "💼 ПД и ДПО", "🗺 Корпуса и навигация", "📍 Навигация", "🏠 Общежитие", "💰 Стипендия", "📋 Документы", "🆘 Помощь"]

@router.message(F.text & ~F.text.startswith('/') & ~F.text.in_(MENU_TEXTS))
async def handle_free_text(message: Message):
    user_text = message.text.lower().strip()
    
    # 1. ИЩЕМ ОТВЕТ В БАЗЕ (НЕЧЕТКИЙ ПОИСК)
    # Собираем все вопросы из базы в нижнем регистре
    all_questions_texts = [q["question"].lower() for q in QUESTIONS.values()]
    
    # Ищем наиболее похожий вопрос (cutoff=0.6 означает схожесть 60% и выше)
    matches = difflib.get_close_matches(user_text, all_questions_texts, n=1, cutoff=0.6)

    if matches:
        # Если нашли совпадение, достаем ID вопроса
        matched_text = matches[0]
        q_id = next((k for k, v in QUESTIONS.items() if v["question"].lower() == matched_text), None)

        if q_id:
            q = QUESTIONS[q_id]
            
            # Формируем ответ, как если бы пользователь нажал на кнопку
            text = f"📖 <b>{q['question']}</b>\n\n{q['answer']}\n\n<i>Источник: {q['source']}</i>"
            
            # Добавляем рейтинг
            up_count, down_count = get_ratings(q_id)
            if (up_count + down_count) > 0:
                text += f"\n\n📊 <i>Оценка пользователей: 👍 {up_count}  |  👎 {down_count}</i>"
                if down_count >= 3 and down_count > up_count:
                    text += f"\n⚠️ <i>Внимание: студенты часто отмечают этот ответ как неточный.</i>"
            
            # Отправляем ответ и меню с кнопками оценки
            await message.answer(text, reply_markup=get_answer_menu(q['category'], q_id))
            return # ВАЖНО: Останавливаем функцию. ИИ не вызываем!

    # 2. ЕСЛИ СОВПАДЕНИЙ НЕТ - ИДЕМ В ИИ
    await message.bot.send_chat_action(chat_id=message.chat.id, action=ChatAction.TYPING)
    thinking_msg = await message.answer("🤔 Думаю над твоим вопросом...")

    try:
        # Пытаемся получить ответ
        ai_response = await ask_ai(question=message.text, system_prompt=SYSTEM_PROMPT)
        await thinking_msg.delete()
        await message.answer(ai_response)
    except Exception as e:
        # Если что-то пошло не так (таймаут, ошибка сети), удаляем "Думаю..." и пишем ошибку
        await thinking_msg.delete()
        await message.answer("Извини, нейросеть перегружена. Попробуй спросить чуть позже.")

# ═══════════════════════════════════════════════════════════════
# 4. FALLBACK (САМЫЙ ПОСЛЕДНИЙ ОБРАБОТЧИК В ФАЙЛЕ!)
# ═══════════════════════════════════════════════════════════════
# Ловит всё остальное: стикеры, фото, гифки, неизвестные команды


@router.message()
async def fallback(message: Message) -> None:
    await message.answer(
        "Я не понял вопрос 🤔\n"
        "Пожалуйста, выбери категорию из меню ниже или напиши свой вопрос текстом.",
        reply_markup=get_main_menu()
    )

# Функция для подсчета и плюсов, и минусов
def get_ratings(question_id: str) -> tuple[int, int]:
    up, down = 0, 0
    try:
        with open('feedback_logs.txt', 'r', encoding='utf-8') as f:
            lines = f.readlines()
        
        for line in lines:
            # Проверяем, относится ли строка к нашему вопросу
            if f"'{question_id}'" in line or f'"{question_id}"' in line:
                if "👎" in line:
                    down += 1
                elif "👍" in line:
                    up += 1
    except FileNotFoundError:
        pass
    return up, down
