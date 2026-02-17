
import json
from datetime import datetime
from shared.database import db

def check_pending_reminders(user_id: int):
    """Check for pending medicine reminders"""
    now = datetime.now()
    schedules = db.get_medicine_schedule(user_id)

    pending = []
    for schedule in schedules:
        times = json.loads(schedule['schedule_times'])
        for time_str in times:
            reminder_time = datetime.strptime(time_str, "%H:%M").time()
            reminder_datetime = datetime.combine(now.date(), reminder_time)

            # Check if within 30 minutes
            time_diff = abs((now - reminder_datetime).total_seconds())
            if time_diff < 1800:  # 30 minutes
                # Check if already taken
                if not db.is_medicine_taken(schedule['id'], reminder_datetime):
                    pending.append({
                        'schedule_id': schedule['id'],
                        'medicine_name': schedule['medicine_name'],
                        'dosage': schedule['dosage'],
                        'reminder_time': time_str,
                        'time_diff_minutes': int(time_diff / 60)
                    })

    return pending
