
import logging
from fastapi import FastAPI, HTTPException, Body
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
import uvicorn
import os
import sys

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from shared.database import db
from shared.auth import AuthManager
from shared.gemini_client import get_gemini_response
from shared.ai_assistant import generate_smart_response

# Configure Logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("MedicineGuardianAPI")

app = FastAPI(
    title="MedicineGuardian API",
    description="Backend API for Violet Health Mobile App",
    version="1.0.0"
)

# CORS (Allow all for development)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- Pydantic Models ---
class LoginRequest(BaseModel):
    username: str
    password: str

class ChatRequest(BaseModel):
    user_id: int
    message: str
    context: Optional[Dict[str, Any]] = {}

# --- Endpoints ---

@app.get("/")
def health_check():
    return {"status": "online", "message": "MedicineGuardian API is running 💜"}

@app.post("/login")
def login(creds: LoginRequest):
    """Authenticate user and return profile"""
    user = db.get_user_by_username(creds.username)
    
    if not user or not AuthManager.verify_password(creds.password, user['password_hash']):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    return {
        "success": True,
        "user_id": user['id'],
        "full_name": user['full_name'],
        "role": user['role']
    }

@app.get("/patient/{user_id}/medicines")
def get_medicines(user_id: int):
    """Return list of medicines for a patient"""
    # Mock data for now, eventually from DB
    return {
        "medicines": [
            {
                "id": 1,
                "name": "Aspirin", 
                "dosage": "100mg", 
                "frequency": "Günde 1", 
                "time": "09:00",
                "prescriber": "Dr. Ayşe Yılmaz",
                "date_prescribed": "12.02.2024",
                "instructions": "Tok karnına, bir bardak su ile içiniz."
            },
            {
                "id": 2,
                "name": "Metoprolol", 
                "dosage": "50mg", 
                "frequency": "Günde 2", 
                "time": "09:00, 21:00",
                "prescriber": "Dr. Mehmet Öz",
                "date_prescribed": "10.01.2024",
                "instructions": "Nabız 60'ın altındaysa almayınız."
            },
            {
                "id": 3,
                "name": "Vitamin D", 
                "dosage": "1000IU", 
                "frequency": "Haftada 1", 
                "time": "Pazartesi",
                "prescriber": "Dr. Ayşe Yılmaz",
                "date_prescribed": "15.02.2024",
                "instructions": "Kahvaltıdan sonra."
            }
        ]
    }

@app.get("/doctor/{doctor_id}/patients")
def get_doctor_patients(doctor_id: int):
    """Return list of patients for a doctor with real stats"""
    try:
        patients = db.get_doctor_patients(doctor_id)
        # Format for frontend
        formatted = []
        for p in patients:
            risk_score = p.get('risk', 0) or 0
            formatted.append({
                "id": p['user_id'],
                "full_name": p['full_name'],
                "status": "Riskli" if risk_score > 0.5 else "Normal",
                "risk_score": risk_score,
                "last_update": p['last_update']
            })
        return {"patients": formatted}
    except Exception as e:
        logger.error(f"Error fetching doctor patients: {e}")
        raise HTTPException(status_code=500, detail=str(e))

class MessageRequest(BaseModel):
    sender_id: int
    receiver_id: int
    content: str

@app.post("/messages/send")
def send_message(req: MessageRequest):
    """Send a message from one user to another"""
    try:
        db.send_message(req.sender_id, req.receiver_id, req.content)
        return {"success": True}
    except Exception as e:
        logger.error(f"Error sending message: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/messages/history")
def get_message_history(user1_id: int, user2_id: int):
    """Get conversation history between two users"""
    try:
        messages = db.get_messages_between(user1_id, user2_id)
        return {"messages": messages}
    except Exception as e:
        logger.error(f"Error fetching messages: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/patient/{user_id}/assigned_doctor")
def get_assigned_doctor(user_id: int):
    """Get the doctor assigned to a patient"""
    try:
        profile = db.get_patient_profile(user_id)
        if not profile or not profile.get('doctor_id'):
            # Fallback: Assign to first available doctor if none
            # In a real app, we'd handle this better. 
            # For now, let's find a doctor.
            conn = db.get_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT id, full_name FROM users WHERE role = 'doctor' LIMIT 1")
            doc = cursor.fetchone()
            conn.close()
            if doc:
                 return {"doctor_id": doc['id'], "doctor_name": doc['full_name']}
            return {"doctor_id": None, "doctor_name": "Atanmamış"}
            
        doctor = db.get_user_by_id(profile['doctor_id'])
        return {
            "doctor_id": doctor['id'],
            "doctor_name": doctor['full_name']
        }
    except Exception as e:
         logger.error(f"Error fetching assigned doctor: {e}")
         raise HTTPException(status_code=500, detail=str(e))


# In-memory storage for water intake (resets on restart)
user_water_intake = {}

@app.post("/patient/{user_id}/water")
def update_water(user_id: int, count: int = Body(..., embed=True)):
    """Update water intake count"""
    user_water_intake[user_id] = count
    return {"success": True, "count": count}

@app.get("/patient/{user_id}/dashboard")
def get_patient_dashboard(user_id: int):
    """Get complete dashboard data for a patient"""
    # 1. Profile
    profile = db.get_patient_profile(user_id)
    if not profile:
        raise HTTPException(status_code=404, detail="Patient not found")

    # 2. Latest Vitals
    latest_vital = db.get_latest_vital(user_id)
    
    # 3. Recent History (Last 24h for charts)
    history = db.get_recent_vitals(user_id, hours=24)
    
    # 4. Medicine Status
    # (Mocking medicine data for now as specific DB method might be needed)
    medicines = {
        "pending_count": 0,
        "next_dose": "18:00"
    }

    # Mock BP & Water if not in DB
    vitals_dict = dict(latest_vital) if latest_vital else {}
    if 'blood_pressure' not in vitals_dict:
        import random
        sys = random.randint(110, 130)
        dia = random.randint(70, 85)
        vitals_dict['blood_pressure'] = f"{sys}/{dia}"
    
    # Get water from memory, default to 0
    vitals_dict['water_count'] = user_water_intake.get(user_id, 0)

    return {
        "profile": dict(profile),
        "current_vitals": vitals_dict,
        "history": [dict(h) for h in history],
        "medicines": medicines
    }

@app.post("/chat")
def chat_with_ai(req: ChatRequest):
    """Chat with Gemini AI using patient context"""
    try:
        # If context is not provided by app, fetch it here
        if not req.context:
            profile = db.get_patient_profile(req.user_id)
            latest_vital = db.get_latest_vital(req.user_id)
            req.context = {
                "patient_name": profile['full_name'] if profile else "Hasta",
                "latest_vitals": dict(latest_vital) if latest_vital else {},
            }

        response = generate_smart_response(
            system_role="patient",
            user_message=req.message,
            context=req.context
        )
        return {"response": response}
    
    except Exception as e:
        logger.error(f"AI Error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    port = int(os.getenv("PORT", 8001))
    print(f"💜 Violet Health API starting on port {port}...")
    uvicorn.run(app, host="0.0.0.0", port=port)
