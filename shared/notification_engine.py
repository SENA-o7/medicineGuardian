"""
Notification Engine
===================
Medicine reminders and emergency alert system
"""

import json
from datetime import datetime, timedelta
from typing import List, Dict
from shared.database import db


def check_medicine_reminders(user_id: int) -> List[Dict]:
    """
    Check if any medicine reminders are due for a patient.

    Args:
        user_id: Patient user ID

    Returns:
        List of pending reminders
    """
    now = datetime.now()
    schedules = db.get_medicine_schedule(user_id)

    pending = []
    for schedule in schedules:
        times = json.loads(schedule['schedule_times'])

        for time_str in times:
            # Parse time
            reminder_time = datetime.strptime(time_str, "%H:%M").time()
            reminder_datetime = datetime.combine(now.date(), reminder_time)

            # Check if within 30 minutes (before or after)
            time_diff = abs((now - reminder_datetime).total_seconds())

            if time_diff < 1800:  # 30 minutes
                # Check if already taken today
                if not db.is_medicine_taken(schedule['id'], reminder_datetime):
                    pending.append({
                        'schedule_id': schedule['id'],
                        'medicine_name': schedule['medicine_name'],
                        'dosage': schedule['dosage'],
                        'reminder_time': time_str,
                        'time_diff_minutes': int(time_diff / 60)
                    })

    return pending


def calculate_risk_score(vital_data: Dict, patient_profile: Dict) -> float:
    """
    Calculate risk score from vital signs.
    Uses simplified version of the ML model logic.

    Args:
        vital_data: Dictionary with heart_rate, spo2, activity_level, hrv_rmssd
        patient_profile: Patient profile with age, has_cardiac_condition, etc.

    Returns:
        Risk score (0.0 to 1.0)
    """
    risk = 0.0

    hr = vital_data.get('heart_rate', 75)
    spo2 = vital_data.get('spo2', 97)
    activity = vital_data.get('activity_level', 0.0)
    hrv = vital_data.get('hrv_rmssd', 60)

    age = patient_profile.get('age', 50)
    has_condition = patient_profile.get('has_cardiac_condition', False)
    baseline_hr = patient_profile.get('baseline_hr', 75)

    # Age factor
    if age > 65:
        risk += 0.15
    elif age > 55:
        risk += 0.10

    # Cardiac condition
    if has_condition:
        risk += 0.20

    # Heart rate deviation
    hr_deviation = abs(hr - baseline_hr)
    if hr_deviation > 30:
        risk += 0.25
    elif hr_deviation > 20:
        risk += 0.15
    elif hr_deviation > 10:
        risk += 0.05

    # SpO2
    if spo2 < 90:
        risk += 0.30
    elif spo2 < 93:
        risk += 0.15
    elif spo2 < 95:
        risk += 0.05

    # HRV (lower is worse)
    if hrv < 20:
        risk += 0.20
    elif hrv < 30:
        risk += 0.10
    elif hrv < 40:
        risk += 0.05

    # Activity-based filtering (false positive reduction)
    if activity > 0.6 and hr > 100:
        # High activity explains high HR
        risk *= 0.3

    # Normalize
    risk = max(0.0, min(1.0, risk))

    return risk


def process_new_vital_sign(user_id: int, vital_data: Dict) -> Dict:
    """
    Process incoming vital sign and trigger alerts if necessary.

    Args:
        user_id: Patient user ID
        vital_data: Dictionary with vital signs

    Returns:
        Dictionary with risk_score, is_high_risk, alert_triggered
    """
    # Get patient profile
    profile = db.get_patient_profile(user_id)
    if not profile:
        return {'error': 'Patient profile not found'}

    # Calculate risk score
    risk_score = calculate_risk_score(vital_data, profile)

    # Determine if high risk
    is_high_risk = risk_score > 0.7

    # Save vital sign
    db.save_vital_sign(
        user_id=user_id,
        heart_rate=vital_data.get('heart_rate'),
        spo2=vital_data.get('spo2'),
        activity_level=vital_data.get('activity_level'),
        rr_interval=vital_data.get('rr_interval'),
        hrv_rmssd=vital_data.get('hrv_rmssd'),
        risk_score=risk_score,
        is_high_risk=is_high_risk
    )

    # Trigger emergency alert if very high risk
    alert_triggered = False
    if risk_score > 0.85:
        alert_triggered = trigger_emergency_alert(user_id, vital_data, risk_score)

    return {
        'risk_score': risk_score,
        'is_high_risk': is_high_risk,
        'alert_triggered': alert_triggered
    }


def trigger_emergency_alert(user_id: int, vital_data: Dict, risk_score: float) -> bool:
    """
    Trigger emergency alert to doctor.

    Args:
        user_id: Patient user ID
        vital_data: Vital signs snapshot
        risk_score: Calculated risk score

    Returns:
        True if alert was created
    """
    # Get patient profile
    profile = db.get_patient_profile(user_id)
    if not profile:
        return False

    # Get assigned doctor
    doctor_id = profile.get('doctor_id')
    if not doctor_id:
        return False

    # Determine alert type
    hr = vital_data.get('heart_rate', 0)
    spo2 = vital_data.get('spo2', 100)

    if risk_score > 0.85:
        alert_type = 'HEART_ATTACK_RISK'
    elif hr > 150 or hr < 40:
        alert_type = 'CRITICAL_HR'
    elif spo2 < 90:
        alert_type = 'LOW_SPO2'
    else:
        alert_type = 'HEART_ATTACK_RISK'

    # Get location if sharing enabled
    location = None
    if profile.get('location_sharing_enabled'):
        location = profile.get('last_location')

    # Create alert
    alert_id = db.create_alert(
        user_id=user_id,
        doctor_id=doctor_id,
        alert_type=alert_type,
        risk_score=risk_score,
        vital_signs=json.dumps(vital_data),
        location=location
    )

    return alert_id is not None


def update_patient_location(user_id: int, latitude: float, longitude: float):
    """
    Update patient location (for emergency alerts).

    Args:
        user_id: Patient user ID
        latitude: GPS latitude
        longitude: GPS longitude
    """
    location_str = f"{latitude},{longitude}"
    db.update_location(user_id, location_str)


# Background simulation functions (for demo purposes)

def simulate_vital_signs_stream(user_id: int, duration_seconds: int = 60):
    """
    Simulate vital signs stream for demo purposes.
    In production, this would come from actual ESP32 device.

    Args:
        user_id: Patient user ID
        duration_seconds: How long to simulate
    """
    import time
    import random
    from esp32_simulator import ESP32Simulator

    # Get patient profile
    profile = db.get_patient_profile(user_id)

    # Create simulator based on profile
    sim = ESP32Simulator({
        'age': profile['age'],
        'baseline_hr': profile['baseline_hr'],
        'baseline_spo2': profile['baseline_spo2'],
        'baseline_hrv': profile['baseline_hrv'],
        'has_condition': profile['has_cardiac_condition']
    })

    print(f"Starting vital signs simulation for user {user_id}...")

    for i in range(duration_seconds):
        # Generate packet
        packet = sim.generate_packet()

        # Convert to dict
        vital_data = {
            'heart_rate': packet.heart_rate,
            'spo2': packet.spo2,
            'activity_level': packet.activity_level,
            'rr_interval': packet.rr_interval,
            'hrv_rmssd': packet.hrv_rmssd
        }

        # Process vital sign
        result = process_new_vital_sign(user_id, vital_data)

        print(f"[{i+1:03d}] HR: {packet.heart_rate:3d} bpm | "
              f"SpO2: {packet.spo2:3d}% | "
              f"Risk: {result['risk_score']:.2%} | "
              f"Alert: {'YES' if result['alert_triggered'] else 'NO'}")

        # Sleep 1 second
        time.sleep(1)

    print("Simulation complete!")


if __name__ == "__main__":
    # Test notification engine
    print("Notification Engine Test")
    print("=" * 60)

    # Test with patient 2 (mehmet_demir)
    user_id = 2

    # Simulate 60 seconds of data
    simulate_vital_signs_stream(user_id, duration_seconds=60)
