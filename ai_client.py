import os
from openai import AsyncOpenAI
from dotenv import load_dotenv

load_dotenv()

# Очищаем ключ на случай, если при копировании затесались пробелы
raw_key = os.getenv("OPENROUTER_API_KEY", "")
clean_key = raw_key.strip()

client = AsyncOpenAI(
    base_url="https://openrouter.ai/api/v1",
    api_key=clean_key,
)

async def ask_ai(question: str, system_prompt: str) -> str:
    try:
        response = await client.chat.completions.create(
            model="baidu/ernie-5.5-flash-preview:free", # Новая модель
            messages=[
                {"role": "system", "content": system_prompt}, 
                {"role": "user", "content": question}
            ],
            timeout=30,
            max_tokens=500 # Увеличили лимит, чтобы модели точно хватило места
        )
        
        # ВЫВОДИМ ВСЁ В КОНСОЛЬ ДЛЯ ОТЛАДКИ
        print("--- ОТВЕТ ОТ OPENROUTER ---")
        print(response)
        print("---------------------------")
        
        raw_text = response.choices[0].message.content
        
        if not raw_text:
            return "Я не смог сформулировать ответ на этот вопрос. Попробуй переформулировать или выбери вопрос из меню."

        clean_text = raw_text.replace("**", "").replace("*", "").strip()
        return clean_text

    except Exception as e:
        print(f"AI Error: {e}")
        return "Извини, нейросеть сейчас перегружена. Попробуй позже."