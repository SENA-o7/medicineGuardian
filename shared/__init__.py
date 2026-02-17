"""
Shared module for healthcare monitoring system
"""

from .database import db
from .auth import AuthManager, require_auth, is_logged_in, get_current_user_id, logout
from .models import (
    UserRole, AlertType, VitalSign, PatientProfile, MedicineSchedule,
    Message, EmergencyAlert, DoctorPatientSummary,
    get_risk_level, get_risk_emoji, get_health_status,
    RISK_THRESHOLD_HIGH, RISK_THRESHOLD_MEDIUM, RISK_THRESHOLD_EMERGENCY
)

__all__ = [
    'db',
    'AuthManager', 'require_auth', 'is_logged_in', 'get_current_user_id', 'logout',
    'UserRole', 'AlertType', 'VitalSign', 'PatientProfile', 'MedicineSchedule',
    'Message', 'EmergencyAlert', 'DoctorPatientSummary',
    'get_risk_level', 'get_risk_emoji', 'get_health_status',
    'RISK_THRESHOLD_HIGH', 'RISK_THRESHOLD_MEDIUM', 'RISK_THRESHOLD_EMERGENCY'
]
