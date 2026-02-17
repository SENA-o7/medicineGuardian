import google.generativeai as genai
import os
from dotenv import load_dotenv

load_dotenv()

# Configure API Key
genai.configure(api_key=os.getenv("GEMINI_API_KEY"))

def get_gemini_response(prompt: str) -> str:
    """
    Sends a prompt to the Gemini API and returns the response text.
    Tries multiple models for robustness.
    """
    # List of models to try in order of preference
    # Based on debug output: 2.0/2.5 series are available
    models_to_try = [
        'gemini-2.0-flash-lite',
        'gemini-2.0-flash',
        'gemini-1.5-flash',
        'gemini-pro'
    ]

    for model_name in models_to_try:
        try:
            print(f"Trying model: {model_name}...")
            model = genai.GenerativeModel(model_name)
            response = model.generate_content(prompt)
            print(f"✅ Success with model: {model_name}")
            return response.text
        except Exception as e:
            print(f"❌ Failed with model {model_name}: {e}")
            continue

    return "Üzgünüm, şu anda hiçbir yapay zeka modeline erişemiyorum. Lütfen daha sonra tekrar deneyin."
