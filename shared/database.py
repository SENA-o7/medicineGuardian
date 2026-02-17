"""
Database Layer for Healthcare Monitoring System
================================================
SQLite database operations with privacy-preserving design
"""

import sqlite3
import json
from datetime import datetime, timedelta
from typing import List, Dict, Optional, Tuple
import hashlib


class Database:
    """SQLite database manager"""

    def __init__(self, db_path: str = "data/app_database.db"):
        self.db_path = db_path
        self.init_database()

    def get_connection(self):
        """Get database connection"""
        conn = sqlite3.connect(self.db_path, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        return conn

    def init_database(self):
        """Initialize all tables"""
        conn = self.get_connection()
        cursor = conn.cursor()

        # Users table
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL,
            full_name TEXT NOT NULL,
            email TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """)

        # Patient profiles
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS patient_profiles (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER UNIQUE NOT NULL,
            age INTEGER,
            gender TEXT,
            baseline_hr INTEGER DEFAULT 75,
            baseline_spo2 INTEGER DEFAULT 97,
            baseline_hrv INTEGER DEFAULT 60,
            has_cardiac_condition BOOLEAN DEFAULT 0,
            blood_pressure_systolic INTEGER,
            blood_pressure_diastolic INTEGER,
            cholesterol_total INTEGER,
            triglycerides INTEGER,
            bmi REAL,
            smoking_status TEXT,
            alcohol_consumption TEXT,
            exercise_hours_per_week REAL,
            sleep_hours_per_day REAL,
            stress_level INTEGER,
            family_history_cvd BOOLEAN,
            previous_heart_attack BOOLEAN,
            doctor_id INTEGER,
            location_sharing_enabled BOOLEAN DEFAULT 0,
            monitoring_enabled BOOLEAN DEFAULT 0,
            last_location TEXT,
            FOREIGN KEY (user_id) REFERENCES users(id),
            FOREIGN KEY (doctor_id) REFERENCES users(id)
        )
        """)

        # Vital signs
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS vital_signs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            heart_rate INTEGER,
            spo2 INTEGER,
            activity_level REAL,
            rr_interval INTEGER,
            hrv_rmssd REAL,
            risk_score REAL,
            is_high_risk BOOLEAN DEFAULT 0,
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
        """)

        # Medicine schedule
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS medicine_schedule (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            medicine_name TEXT NOT NULL,
            dosage TEXT,
            schedule_times TEXT NOT NULL,
            is_active BOOLEAN DEFAULT 1,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
        """)

        # Medicine reminders log
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS medicine_reminders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            schedule_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            reminder_time TIMESTAMP NOT NULL,
            taken BOOLEAN DEFAULT 0,
            taken_at TIMESTAMP,
            FOREIGN KEY (schedule_id) REFERENCES medicine_schedule(id),
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
        """)

        # Messages
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            sender_id INTEGER NOT NULL,
            receiver_id INTEGER NOT NULL,
            message_text TEXT NOT NULL,
            sent_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            read BOOLEAN DEFAULT 0,
            FOREIGN KEY (sender_id) REFERENCES users(id),
            FOREIGN KEY (receiver_id) REFERENCES users(id)
        )
        """)

        # Emergency alerts
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS emergency_alerts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            doctor_id INTEGER NOT NULL,
            alert_type TEXT NOT NULL,
            risk_score REAL,
            vital_signs TEXT,
            location TEXT,
            triggered_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            acknowledged BOOLEAN DEFAULT 0,
            acknowledged_at TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id),
            FOREIGN KEY (doctor_id) REFERENCES users(id)
        )
        """)

        # AI chat history
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS ai_chat_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            user_hash TEXT NOT NULL,
            role TEXT NOT NULL,
            message TEXT NOT NULL,
            timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
        """)

        conn.commit()
        conn.close()

    # ==================== USER OPERATIONS ====================

    def create_user(self, username: str, password_hash: str, role: str,
                   full_name: str, email: str = None) -> int:
        """Create new user"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("""
        INSERT INTO users (username, password_hash, role, full_name, email)
        VALUES (?, ?, ?, ?, ?)
        """, (username, password_hash, role, full_name, email))
        user_id = cursor.lastrowid
        conn.commit()
        conn.close()
        return user_id

    def get_user_by_username(self, username: str) -> Optional[Dict]:
        """Get user by username"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM users WHERE username = ?", (username,))
        row = cursor.fetchone()
        conn.close()
        return dict(row) if row else None

    def get_user_by_id(self, user_id: int) -> Optional[Dict]:
        """Get user by ID"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM users WHERE id = ?", (user_id,))
        row = cursor.fetchone()
        conn.close()
        return dict(row) if row else None

    # ==================== PATIENT PROFILE OPERATIONS ====================

    def create_patient_profile(self, user_id: int, age: int, baseline_hr: int = 75,
                              baseline_spo2: int = 97, baseline_hrv: int = 60,
                              has_cardiac_condition: bool = False, doctor_id: int = None) -> int:
        """Create patient profile"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("""
        INSERT INTO patient_profiles
        (user_id, age, baseline_hr, baseline_spo2, baseline_hrv, has_cardiac_condition, doctor_id)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (user_id, age, baseline_hr, baseline_spo2, baseline_hrv, has_cardiac_condition, doctor_id))
        profile_id = cursor.lastrowid
        conn.commit()
        conn.close()
        return profile_id

    def get_patient_profile(self, user_id: int) -> Optional[Dict]:
        """Get patient profile"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("""
        SELECT pp.*, u.full_name, u.username, u.email
        FROM patient_profiles pp
        JOIN users u ON pp.user_id = u.id
        WHERE pp.user_id = ?
        """, (user_id,))
        row = cursor.fetchone()
        conn.close()
        return dict(row) if row else None

    def get_assigned_doctor(self, user_id: int) -> Optional[int]:
        """Get assigned doctor ID for patient"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT doctor_id FROM patient_profiles WHERE user_id = ?", (user_id,))
        row = cursor.fetchone()
        conn.close()
        return row['doctor_id'] if row else None

    def update_location(self, user_id: int, location: str):
        """Update patient location"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("""
        UPDATE patient_profiles SET last_location = ? WHERE user_id = ?
        """, (location, user_id))
        conn.commit()
        conn.close()

    def set_monitoring_status(self, user_id: int, enabled: bool):
        """Enable/Disable real-time monitoring for a patient"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("""
        UPDATE patient_profiles SET monitoring_enabled = ? WHERE user_id = ?
        """, (1 if enabled else 0, user_id))
        conn.commit()
        conn.close()

    def get_monitoring_status(self, user_id: int) -> bool:
        """Check if patient is being monitored"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT monitoring_enabled FROM patient_profiles WHERE user_id = ?", (user_id,))
        row = cursor.fetchone()
        conn.close()
        return bool(row['monitoring_enabled']) if row else False

    # ==================== VITAL SIGNS OPERATIONS ====================

    def save_vital_sign(self, user_id: int, heart_rate: int, spo2: int,
                       activity_level: float, rr_interval: int, hrv_rmssd: float,
                       risk_score: float, is_high_risk: bool = False):
        """Save vital sign reading"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        # Ensure python native types (no numpy)
        hr = int(heart_rate)
        sp = int(spo2)
        act = float(activity_level)
        rr = int(rr_interval)
        hrv = float(hrv_rmssd)
        risk = float(risk_score)
        high = 1 if is_high_risk else 0

        cursor.execute("""
        INSERT INTO vital_signs
        (user_id, heart_rate, spo2, activity_level, rr_interval, hrv_rmssd, risk_score, is_high_risk)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (user_id, hr, sp, act, rr, hrv, risk, high))
        conn.commit()
        conn.close()

    def get_recent_vitals(self, user_id: int, hours: int = 24) -> List[Dict]:
        """Get recent vital signs"""
        conn = self.get_connection()
        cursor = conn.cursor()
        time_threshold = datetime.now() - timedelta(hours=hours)
        cursor.execute("""
        SELECT * FROM vital_signs
        WHERE user_id = ? AND timestamp >= ?
        ORDER BY timestamp ASC
        """, (user_id, time_threshold))
        rows = cursor.fetchall()
        conn.close()
        return [dict(row) for row in rows]

    def get_latest_vital(self, user_id: int) -> Optional[Dict]:
        """Get latest vital sign"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("""
        SELECT * FROM vital_signs
        WHERE user_id = ?
        ORDER BY timestamp DESC LIMIT 1
        """, (user_id,))
        row = cursor.fetchone()
        conn.close()
        return dict(row) if row else None

    # ==================== MEDICINE SCHEDULE OPERATIONS ====================

    def add_medicine_schedule(self, user_id: int, medicine_name: str,
                             dosage: str, schedule_times: List[str]) -> int:
        """Add medicine schedule"""
        conn = self.get_connection()
        cursor = conn.cursor()
        times_json = json.dumps(schedule_times)
        cursor.execute("""
        INSERT INTO medicine_schedule (user_id, medicine_name, dosage, schedule_times)
        VALUES (?, ?, ?, ?)
        """, (user_id, medicine_name, dosage, times_json))
        schedule_id = cursor.lastrowid
        conn.commit()
        conn.close()
        return schedule_id

    def get_medicine_schedule(self, user_id: int) -> List[Dict]:
        """Get active medicine schedules"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("""
        SELECT * FROM medicine_schedule
        WHERE user_id = ? AND is_active = 1
        ORDER BY created_at DESC
        """, (user_id,))
        rows = cursor.fetchall()
        conn.close()
        return [dict(row) for row in rows]

    def mark_medicine_taken(self, schedule_id: int, reminder_time: datetime):
        """Mark medicine as taken"""
        conn = self.get_connection()
        cursor = conn.cursor()
        # Get user_id from schedule
        cursor.execute("SELECT user_id FROM medicine_schedule WHERE id = ?", (schedule_id,))
        row = cursor.fetchone()
        if row:
            user_id = row['user_id']
            cursor.execute("""
            INSERT INTO medicine_reminders (schedule_id, user_id, reminder_time, taken, taken_at)
            VALUES (?, ?, ?, 1, ?)
            """, (schedule_id, user_id, reminder_time, datetime.now()))
            conn.commit()
        conn.close()

    def is_medicine_taken(self, schedule_id: int, reminder_time: datetime) -> bool:
        """Check if medicine was taken at specific time"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("""
        SELECT * FROM medicine_reminders
        WHERE schedule_id = ? AND DATE(reminder_time) = DATE(?) AND taken = 1
        """, (schedule_id, reminder_time))
        row = cursor.fetchone()
        conn.close()
        return row is not None

    # ==================== MESSAGING OPERATIONS ====================

    def send_message(self, sender_id: int, receiver_id: int, message_text: str):
        """Send message"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("""
        INSERT INTO messages (sender_id, receiver_id, message_text)
        VALUES (?, ?, ?)
        """, (sender_id, receiver_id, message_text))
        conn.commit()
        conn.close()

    def get_messages_between(self, user1_id: int, user2_id: int) -> List[Dict]:
        """Get messages between two users"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("""
        SELECT m.*,
               u1.full_name as sender_name,
               u2.full_name as receiver_name
        FROM messages m
        JOIN users u1 ON m.sender_id = u1.id
        JOIN users u2 ON m.receiver_id = u2.id
        WHERE (sender_id = ? AND receiver_id = ?)
           OR (sender_id = ? AND receiver_id = ?)
        ORDER BY sent_at ASC
        """, (user1_id, user2_id, user2_id, user1_id))
        rows = cursor.fetchall()
        conn.close()
        return [dict(row) for row in rows]

    def mark_messages_as_read(self, receiver_id: int, sender_id: int):
        """Mark messages as read"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("""
        UPDATE messages SET read = 1
        WHERE receiver_id = ? AND sender_id = ?
        """, (receiver_id, sender_id))
        conn.commit()
        conn.close()

    def get_unread_count(self, user_id: int) -> int:
        """Get unread message count"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("""
        SELECT COUNT(*) as count FROM messages
        WHERE receiver_id = ? AND read = 0
        """, (user_id,))
        row = cursor.fetchone()
        conn.close()
        return row['count'] if row else 0

    # ==================== DOCTOR OPERATIONS ====================

    def get_doctor_patients(self, doctor_id: int) -> List[Dict]:
        """Get all patients for a doctor with latest vitals"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("""
        SELECT
            u.id as user_id,
            u.full_name,
            pp.age,
            pp.has_cardiac_condition,
            (SELECT heart_rate FROM vital_signs WHERE user_id = u.id ORDER BY timestamp DESC LIMIT 1) as last_hr,
            (SELECT spo2 FROM vital_signs WHERE user_id = u.id ORDER BY timestamp DESC LIMIT 1) as last_spo2,
            (SELECT hrv_rmssd FROM vital_signs WHERE user_id = u.id ORDER BY timestamp DESC LIMIT 1) as last_hrv,
            (SELECT risk_score FROM vital_signs WHERE user_id = u.id ORDER BY timestamp DESC LIMIT 1) as risk,
            (SELECT timestamp FROM vital_signs WHERE user_id = u.id ORDER BY timestamp DESC LIMIT 1) as last_update
        FROM users u
        JOIN patient_profiles pp ON u.id = pp.user_id
        WHERE pp.doctor_id = ? AND u.role = 'patient'
        ORDER BY risk DESC NULLS LAST
        """, (doctor_id,))
        rows = cursor.fetchall()
        conn.close()
        return [dict(row) for row in rows]

    # ==================== EMERGENCY ALERTS ====================

    def create_alert(self, user_id: int, doctor_id: int, alert_type: str,
                    risk_score: float, vital_signs: str, location: str = None) -> int:
        """Create emergency alert"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("""
        INSERT INTO emergency_alerts
        (user_id, doctor_id, alert_type, risk_score, vital_signs, location)
        VALUES (?, ?, ?, ?, ?, ?)
        """, (user_id, doctor_id, alert_type, risk_score, vital_signs, location))
        alert_id = cursor.lastrowid
        conn.commit()
        conn.close()
        return alert_id

    def get_active_alerts(self, doctor_id: int) -> List[Dict]:
        """Get active (unacknowledged) alerts"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("""
        SELECT ea.*, u.full_name as patient_name
        FROM emergency_alerts ea
        JOIN users u ON ea.user_id = u.id
        WHERE ea.doctor_id = ? AND ea.acknowledged = 0
        ORDER BY ea.triggered_at DESC
        """, (doctor_id,))
        rows = cursor.fetchall()
        conn.close()
        return [dict(row) for row in rows]

    def acknowledge_alert(self, alert_id: int):
        """Acknowledge alert"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("""
        UPDATE emergency_alerts
        SET acknowledged = 1, acknowledged_at = ?
        WHERE id = ?
        """, (datetime.now(), alert_id))
        conn.commit()
        conn.close()

    # ==================== AI CHAT HISTORY ====================

    def save_chat_message(self, user_id: int, user_hash: str, role: str, message: str):
        """Save AI chat message"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("""
        INSERT INTO ai_chat_history (user_id, user_hash, role, message)
        VALUES (?, ?, ?, ?)
        """, (user_id, user_hash, role, message))
        conn.commit()
        conn.close()

    def get_chat_history(self, user_id: int, limit: int = 50) -> List[Dict]:
        """Get AI chat history"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("""
        SELECT role, message, timestamp FROM ai_chat_history
        WHERE user_id = ?
        ORDER BY timestamp ASC
        LIMIT ?
        """, (user_id, limit))
        rows = cursor.fetchall()
        conn.close()
        return [dict(row) for row in rows]

    # ==================== ANALYTICS ====================

    def get_aggregated_patient_stats(self, doctor_id: int) -> Dict:
        """Get aggregated statistics for doctor's patients"""
        conn = self.get_connection()
        cursor = conn.cursor()

        # Total patients
        cursor.execute("""
        SELECT COUNT(*) as total FROM patient_profiles WHERE doctor_id = ?
        """, (doctor_id,))
        total = cursor.fetchone()['total']

        # High risk count
        cursor.execute("""
        SELECT COUNT(DISTINCT vs.user_id) as high_risk
        FROM vital_signs vs
        JOIN patient_profiles pp ON vs.user_id = pp.user_id
        WHERE pp.doctor_id = ? AND vs.risk_score > 0.7
        AND vs.timestamp >= datetime('now', '-1 hour')
        """, (doctor_id,))
        high_risk = cursor.fetchone()['high_risk']

        # Average heart rate
        cursor.execute("""
        SELECT AVG(vs.heart_rate) as avg_hr
        FROM vital_signs vs
        JOIN patient_profiles pp ON vs.user_id = pp.user_id
        WHERE pp.doctor_id = ?
        AND vs.timestamp >= datetime('now', '-1 hour')
        """, (doctor_id,))
        avg_hr = cursor.fetchone()['avg_hr']

        # Alert count (last 24h)
        cursor.execute("""
        SELECT COUNT(*) as alert_count
        FROM emergency_alerts
        WHERE doctor_id = ?
        AND triggered_at >= datetime('now', '-1 day')
        """, (doctor_id,))
        alert_count = cursor.fetchone()['alert_count']

        conn.close()

        return {
            'total_patients': total,
            'high_risk_patients': high_risk,
            'avg_heart_rate': avg_hr,
            'alerts_24h': alert_count
        }


# Global database instance
db = Database()
