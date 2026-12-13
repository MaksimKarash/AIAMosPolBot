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

async def ask_ai(question: str, system_prompt: str, context: str) -> str:
    try:
        user_message = f"""
        Используй ТОЛЬКО следующий контекст из документов, чтобы ответить на вопрос.
        Если ответа в контексте нет, так и напиши: "В документах информации нет".
        
        КОНТЕКСТ:
        {context}
        
        ВОПРОС: {question}
        """
        response = await client.chat.completions.create(
            # Меняем модель на самую стабильную бесплатную
            model="google/gemma-4-26b-a4b-it:free", 
            messages=[
                {"role": "system", "content": system_prompt}, 
                {"role": "user", "content": user_message}
            ],
            timeout=30, 
            max_tokens=500
        )
        
        raw_text = response.choices[0].message.content
        
        # --- ОТЛАДКА (если ответ пустой, мы увидим почему) ---
        if not raw_text:
            print(f"DEBUG: Пустой ответ от ИИ. Причина: {response.choices[0].finish_reason}")
            return "Нейросеть не смогла сформулировать ответ."
            
        return raw_text.replace("**", "").replace("*", "").strip()
        
    except Exception as e:
        print(f"AI Error: {e}")
        # Убираем return с текстом, чтобы бот не отправлял его дважды
        return None 