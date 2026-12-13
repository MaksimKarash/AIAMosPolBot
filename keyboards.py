# keyboards.py
from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton
from questions import get_by_category

def get_main_menu() -> ReplyKeyboardMarkup:
    keyboard = [
        [KeyboardButton(text="📚 Учеба, расписание"), KeyboardButton(text="📝 Сессии и перевод")],
        [KeyboardButton(text="💼 ПД и ДПО"), KeyboardButton(text="🗺 Корпуса и навигация")],
        [KeyboardButton(text="💰 Стипендии и справки"), KeyboardButton(text="🏃 Физкультура и спорт")],
        [KeyboardButton(text="🎉 Внеучебка"), KeyboardButton(text="🆘 Помощь")],
    ]
    return ReplyKeyboardMarkup(keyboard=keyboard, resize_keyboard=True)
def get_category_menu(category: str) -> InlineKeyboardMarkup:
    category_questions = get_by_category(category)
    keyboard = []
    
    for q_id, q_data in category_questions.items():
        text = q_data["question"] if len(q_data["question"]) < 40 else q_data["question"][:37] + "..."
        keyboard.append([InlineKeyboardButton(text=text, callback_data=f"q_{q_id}")])
        
    # Убрали кнопку "Назад в меню", так как внизу экрана есть постоянная клавиатура
    return InlineKeyboardMarkup(inline_keyboard=keyboard)

def get_answer_menu(category: str, question_id: str) -> InlineKeyboardMarkup:
    keyboard = [
        [
            InlineKeyboardButton(text="👍 Помогло", callback_data=f"rate_up_{question_id}"),
            InlineKeyboardButton(text="👎 Не помогло", callback_data=f"rate_down_{question_id}")
        ],
        # Оставляем ТОЛЬКО кнопку "Назад к вопросам"
        [InlineKeyboardButton(text="⬅️ Назад к вопросам", callback_data=f"back_{category}")]
    ]
    return InlineKeyboardMarkup(inline_keyboard=keyboard)