"""
Data Models
===========
Pydantic models and dataclasses for type safety
"""

from dataclasses import dataclass
from datetime import datetime
from typing import List, Optional
from enum import Enum


class UserRole(str, Enum):
    """User roles"""
    PATIENT = "patient"
    DOCTOR = "doctor"


class AlertType(str, Enum):
    """Emergency alert types"""
    CRITICAL_HR = "CRITICAL_HR"
    LOW_SPO2 = "LOW_SPO2"
    HEART_ATTACK_RISK = "HEART_ATTACK_RISK"


@dataclass
class VitalSign:
    """Vital sign reading"""
    timestamp: datetime
    heart_rate: int
    spo2: int
    activity_level: float
    rr_interval: int
    hrv_rmssd: float
    risk_score: Optional[float] = None
    is_high_risk: bool = False


@dataclass
class PatientProfile:
    """Patient profile information"""
    user_id: int
    full_name: str
    age: int
    baseline_hr: int
    baseline_spo2: int
    baseline_hrv: int
    has_cardiac_condition: bool
    doctor_id: Optional[int]
    location_sharing_enabled: bool = False
    last_location: Optional[str] = None


@dataclass
class MedicineSchedule:
    """Medicine schedule"""
    id: int
    medicine_name: str
    dosage: str
    schedule_times: List[str]  # ["08:00", "14:00", "20:00"]
    is_active: bool = True


@dataclass
class Message:
    """Chat message"""
    id: int
    sender_id: int
    receiver_id: int
    sender_name: str
    receiver_name: str
    message_text: str
    sent_at: datetime
    read: bool = False


@dataclass
class EmergencyAlert:
    """Emergency alert"""
    id: int
    user_id: int
    doctor_id: int
    patient_name: str
    alert_type: AlertType
    risk_score: float
    vital_signs: dict
    location: Optional[str]
    triggered_at: datetime
    acknowledged: bool = False
    acknowledged_at: Optional[datetime] = None


@dataclass
class DoctorPatientSummary:
    """Summary of patient for doctor dashboard"""
    user_id: int
    full_name: str
    age: int
    has_cardiac_condition: bool
    last_hr: Optional[int]
    last_spo2: Optional[int]
    last_hrv: Optional[float]
    risk: Optional[float]
    last_update: Optional[datetime]


# Risk level thresholds
RISK_THRESHOLD_HIGH = 0.7
RISK_THRESHOLD_MEDIUM = 0.3
RISK_THRESHOLD_EMERGENCY = 0.85


def get_risk_level(risk_score: float) -> str:
    """Get risk level label"""
    if risk_score >= RISK_THRESHOLD_HIGH:
        return "Yüksek"
    elif risk_score >= RISK_THRESHOLD_MEDIUM:
        return "Orta"
    else:
        return "Düşük"


def get_risk_emoji(risk_score: float) -> str:
    """Get risk level emoji"""
    if risk_score >= RISK_THRESHOLD_HIGH:
        return "🔴"
    elif risk_score >= RISK_THRESHOLD_MEDIUM:
        return "🟡"
    else:
        return "🟢"


def get_health_status(heart_rate: int, spo2: int, activity_level: float) -> str:
    """
    Get simplified health status for patient view (NO RISK SCORE).

    Returns: "Normal", "Elevated", or "Dikkat"
    """
    # Activity-based filtering
    if activity_level > 0.6:
        # During exercise, elevated HR is normal
        if heart_rate < 150 and spo2 > 92:
            return "Normal (Aktif)"
        elif heart_rate < 170 and spo2 > 90:
            return "Elevated (Aktif)"
        else:
            return "Dikkat"

    # Resting state
    if heart_rate <= 100 and spo2 >= 95:
        return "Normal"
    elif heart_rate <= 110 and spo2 >= 92:
        return "Elevated"
    else:
        return "Dikkat"
