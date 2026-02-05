import google.generativeai as genai
import os
from dotenv import load_dotenv

# Cargar la llave
load_dotenv()
genai.configure(api_key=os.getenv('GEMINI_API_KEY'))

print("🔍 Buscando modelos disponibles para tu API Key...")
try:
    available_models = []
    for m in genai.list_models():
        if 'generateContent' in m.supported_generation_methods:
            print(f"✅ Disponible: {m.name}")
            available_models.append(m.name)
    
    if not available_models:
        print("❌ No se encontraron modelos. Verifica tu API Key.")
except Exception as e:
    print(f"❌ Error de conexión: {e}")