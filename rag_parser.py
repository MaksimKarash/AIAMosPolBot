import os
import pdfplumber

DOCS_FOLDER = "docs"
OUTPUT_FILE = "knowledge_base.txt"

def extract_text_from_pdfs():
    with open(OUTPUT_FILE, "w", encoding="utf-8") as outfile:
        for filename in os.listdir(DOCS_FOLDER):
            if filename.endswith(".pdf"):
                filepath = os.path.join(DOCS_FOLDER, filename)
                print(f"Читаю: {filename}")
                outfile.write(f"\n\n--- ДОКУМЕНТ: {filename} ---\n\n")
                try:
                    with pdfplumber.open(filepath) as pdf:
                        for page in pdf.pages:
                            text = page.extract_text()
                            if text:
                                outfile.write(text.strip() + "\n")
                except Exception as e:
                    print(f"Ошибка {filename}: {e}")
    print("Готово! Текст сохранен в knowledge_base.txt")

if __name__ == "__main__":
    extract_text_from_pdfs()