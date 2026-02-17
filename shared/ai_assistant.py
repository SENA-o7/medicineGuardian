"""
AI Assistant with Privacy Protection
=====================================
Privacy-aware Logic integration for patient and doctor assistants.
Uses REAL-TIME database data to generate responses.
"""

import hashlib
import json
import random
from typing import Literal, Dict, List, Optional
from datetime import datetime, timedelta
from shared.database import db

def anonymize_user_id(user_id: int) -> str:
    """SHA-256 hash for privacy"""
    return hashlib.sha256(f"user_{user_id}".encode()).hexdigest()

from shared.gemini_client import get_gemini_response

def generate_smart_response(system_role: str, user_message: str, context: Dict) -> str:
    """
    Generates a response using Google Gemini API based on REAL DATA in the context.
    """
    try:
        # Prepare Context String
        context_str = json.dumps(context, indent=2, ensure_ascii=False, default=str)
        
        if system_role == 'patient':
            prompt = f"""
            Sen yardımsever, empatik ve profesyonel bir tıbbi sağlık asistanısın.
            Hastanın anlık sağlık verilerine erişimin var.
            
            GÖREVİN:
            Kullanıcının mesajına, aşağıdaki SAĞLIK VERİLERİNİ (Context) kullanarak cevap ver.
            
            KURALLAR:
            1. Asla teşhis koyma (Örn: "Kalp krizisiniz" deme, "Doktora görünmelisiniz" de).
            2. Verilen verileri yorumla (Örn: Nabız 110 ise "Biraz yüksek, dinlenin" de).
            3. Eğer sorulan veri Context içinde yoksa "Bu veriye şu an erişemiyorum" de.
            4. Kısa, net ve samimi cevaplar ver. Emoji kullanabilirsin.
            5. Sadece Türkçe konuş.

            MEVCUT SAĞLIK VERİLERİ (CONTEXT):
            {context_str}

            KULLANICI MESAJI:
            "{user_message}"
            """
        
        elif system_role == 'doctor':
            prompt = f"""
            Sen doktorlara yardımcı olan profesyonel bir klinik AI asistanısın.
            Doktorun hastalarıyla ilgili toplu verilere erişimin var.
            
            GÖREVİN:
            Doktorun sorusunu aşağıdaki İSTATİSTİKLERİ kullanarak cevapla.
            
            KURALLAR:
            1. Profesyonel, kısa ve teknik bir dil kullan.
            2. Sayısal verileri net bir şekilde sun.
            3. Riskli durumları vurgula.
            4. Sadece Türkçe konuş.

            MEVCUT İSTATİSTİKLER (CONTEXT):
            {context_str}

            DOKTORUN SORUSU:
            "{user_message}"
            """
        else:
            return "Rol tanımlanmadı."

        # Call Gemini API
        response = get_gemini_response(prompt)
        if "Üzgünüm" in response and "erişemiyorum" in response: # Check if client returned error message
             raise Exception("Gemini API Error")
        return response.strip()

    except Exception as e:
        print(f"AI Assistant Error: {e}. Switching to fallback mode.")
        return _generate_fallback_response(system_role, user_message, context)

def _generate_fallback_response(system_role: str, user_message: str, context: Dict) -> str:
    """
    Fallback rule-based logic when AI is unavailable.
    """
    msg = user_message.lower()
    
    # ---------------- PATIENT CONTEXT ----------------
    if system_role == 'patient':
        vitals = context.get('latest_vitals', {})
        meds = context.get('medicine_status', {})
        
        # 1. Vital Signs Queries
        if any(w in msg for w in ['nabız', 'kalp', 'heart', 'pulse', 'atış']):
            if vitals.get('heart_rate'):
                hr = vitals['heart_rate']
                status = "normal" if 60 <= hr <= 100 else "biraz yüksek" if hr > 100 else "düşük"
                return f"Şu anki kalp atış hızınız dakikada **{hr}** atım. Bu değer dinlenme halindeyken {status} kabul edilir. 💓 (Çevrimdışı Mod)"
            else:
                return "Şu an kalp atış verinizi alamıyorum. Saatinizin bağlı olduğundan emin olun."

        if any(w in msg for w in ['oksijen', 'spo2', 'nefes']):
            if vitals.get('spo2'):
                spo2 = vitals['spo2']
                return f"Kandaki oksijen oranınız **%{spo2}**. Bu çok iyi bir değer! 🌬️ (Çevrimdışı Mod)"
            else:
                return "Oksijen verisi şu an mevcut değil."

        if any(w in msg for w in ['stres', 'hrv', 'gergin']):
            if vitals.get('hrv_rmssd'):
                hrv = vitals['hrv_rmssd']
                stress_level = "düşük" if hrv > 50 else "yüksek"
                return f"HRV değeriniz **{hrv:.1f} ms**. Bu, stres seviyenizin {stress_level} olduğunu gösteriyor. 🧘 (Çevrimdışı Mod)"
            else:
                return "Stres seviyenizi ölçmek için yeterli veri yok."

        # 2. Medicine Queries
        if any(w in msg for w in ['ilaç', 'hap', 'medicine', 'pill']):
            pending = meds.get('pending_count', 0)
            if pending > 0:
                names = ", ".join([p['medicine_name'] for p in meds.get('pending_list', [])])
                return f"⚠️ Hatırlatma: Şu an almanız gereken **{pending}** ilacınız var: {names}. Lütfen ihmal etmeyin! 💊 (Çevrimdışı Mod)"
            else:
                return "Harika! Şu an almanız gereken bekleyen bir ilacınız yok. Düzenli kullanımınız için teşekkürler. ✅"

        # 3. General Condition / "How am I"
        if any(w in msg for w in ['nasıl', 'durum', 'özet', 'rapor', 'iyiyim', 'hissediyorum']):
            hr = vitals.get('heart_rate', 'N/A')
            spo2 = vitals.get('spo2', 'N/A')
            return f"Genel durumunuzu kontrol ediyorum... \n\n💓 Nabız: **{hr} bpm**\n🫁 SpO2: **%{spo2}**\n\nDeğerleriniz anlık olarak sistemden çekildi. Kendinizi nasıl hissediyorsunuz? (Çevrimdışı Mod)"

        # 4. Fallback for Patient
        return "Size nasıl yardımcı olabilirim? Nabzınızı, oksijen seviyenizi veya ilaç durumunuzu sorabilirsiniz. 🤖 (Çevrimdışı Mod)"

    # ---------------- DOCTOR CONTEXT ----------------
    elif system_role == 'doctor':
        stats = context.get('stats', {})
        
        # 1. High Risk Queries
        if any(w in msg for w in ['risk', 'acil', 'kritik']):
            count = stats.get('high_risk_patients', 0)
            if count > 0:
                return f"⚠️ Şu anda takip gerektiren **{count}** yüksek riskli hastanız var. 'Hastalarım' sekmesinden detayları incelemenizi öneririm. (Çevrimdışı Mod)"
            return "✅ Şu anda kritik risk seviyesinde olan hastanız bulunmuyor."

        # 2. Alert Queries
        if any(w in msg for w in ['uyarı', 'alert', 'bildirim']):
            count = stats.get('alerts_24h', 0)
            return f"Son 24 saat içinde sistem tarafından **{count}** adet otomatik uyarı oluşturuldu. Lütfen 'Uyarılar' panelini kontrol edin."

        # 3. Patient Count
        if any(w in msg for w in ['kaç', 'sayı', 'toplam', 'hasta']):
            total = stats.get('total_patients', 0)
            return f"Sisteme kayıtlı toplam **{total}** hastanız bulunmaktadır."

        # 4. Heart Rate Analysis
        if any(w in msg for w in ['nabız', 'kalp', 'heart', 'ortalama']):
            avg_hr = stats.get('avg_heart_rate', 0)
            if avg_hr:
                return f"Tüm hastalarınızın ortalama kalp atış hızı **{avg_hr:.1f} bpm** seviyesindedir."
            return "Şu an yeterli veri yok."

        # 5. Fallback for Doctor
        return "Size hastalarınızın toplu istatistikleri, risk durumları ve son uyarılar hakkında bilgi verebilirim. Ne öğrenmek istersiniz? 👨‍⚕️ (Çevrimdışı Mod)"

    return "Size nasıl yardımcı olabilirim? (Çevrimdışı Mod)"

def get_patient_chatbot_response(user_id: int, message: str, anonymize: bool = True) -> str:
    """
    Patient chatbot acting on REAL-TIME DB data.
    """
    # Anonymize user ID for logging
    user_hash = anonymize_user_id(user_id) if anonymize else str(user_id)

    # 1. Fetch Real-Time Vitals
    latest_vitals = db.get_latest_vital(user_id)
    
    # 2. Fetch Medicine Status
    from shared.utils import check_pending_reminders
    pending_list = check_pending_reminders(user_id)
    
    context = {
        "latest_vitals": latest_vitals if latest_vitals else {},
        "medicine_status": {
            "pending_count": len(pending_list),
            "pending_list": pending_list
        },
        "timestamp": datetime.now().isoformat()
    }

    # Generate Response
    response = generate_smart_response('patient', message, context)

    # Log Conversation
    db.save_chat_message(user_id, user_hash, 'user', message)
    db.save_chat_message(user_id, user_hash, 'assistant', response)

    return response

def get_doctor_assistant_response(
    doctor_id: int,
    query: str,
    access_level: Literal['AGGREGATED', 'PATIENT_SPECIFIC'] = 'AGGREGATED'
) -> str:
    """
    Doctor AI assistant acting on REAL-TIME DB data.
    """
    # Fetch Real-Time Stats
    stats = db.get_aggregated_patient_stats(doctor_id)
    
    context = {
        "stats": stats,
        "access_level": access_level
    }

    # Generate Response
    return generate_smart_response('doctor', query, context)
