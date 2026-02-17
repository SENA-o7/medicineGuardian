
import time
import sys
import os
import random
from datetime import datetime

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from shared.database import db
from esp32_simulator import ESP32Simulator

def run_simulation():
    print("🚀 Starting Real-Time Simulation for 10 Patients...")
    
    # 1. Get all patients
    conn = db.get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id, username FROM users WHERE role = 'patient'")
    patients = cursor.fetchall()
    conn.close()
    
    if not patients:
        print("❌ No patients found!")
        return

    print(f"👥 Found {len(patients)} patients. Initializing simulators...")
    
    # 2. Initialize Simulators for each patient
    simulators = {}
    for p in patients:
        p_id = p['id']
        profile = db.get_patient_profile(p_id)
        
        # Create simulator instance with patient's profile
        sim_profile = {
            'age': profile['age'],
            'baseline_hr': profile['baseline_hr'],
            'baseline_spo2': profile['baseline_spo2'],
            'baseline_hrv': profile['baseline_hrv'],
            'has_condition': bool(profile['has_cardiac_condition'])
        }
        simulators[p_id] = ESP32Simulator(sim_profile)
        print(f"   - Simulator ready for {p['username']}")

    print("\n⚡ Stream started. Press Ctrl+C to stop.\n")

    # 3. Main Loop
    try:
        while True:
            for p in patients:
                p_id = p['id']
                sim = simulators[p_id]
                
                # Generate packet
                packet = sim.generate_packet()
                
                # Check for risk (Simple Logic for Demo)
                # In a real app, this would be more complex
                risk = 0.1
                if packet.heart_rate > 100: risk += 0.3
                if packet.spo2 < 95: risk += 0.3
                if sim.profile['has_condition']: risk += 0.1
                
                is_high_risk = risk > 0.7

                # Save to DB
                db.save_vital_sign(
                    user_id=p_id,
                    heart_rate=int(packet.heart_rate),
                    spo2=int(packet.spo2),
                    activity_level=float(packet.activity_level),
                    rr_interval=int(packet.rr_interval),
                    hrv_rmssd=float(packet.hrv_rmssd),
                    risk_score=float(min(0.99, risk)),
                    is_high_risk=bool(is_high_risk)
                )
                
                # Determine color for log
                color = "🔴" if is_high_risk else "🟢"
                # Print only first patient log to avoid clutter, or maybe just summary
                # Let's print summary every cycle
            
            print(f"[{datetime.now().strftime('%H:%M:%S')}] Updated 10 patients... {color}", end='\r')
            time.sleep(2) # Update every 2 seconds

    except KeyboardInterrupt:
        print("\n🛑 Simulation stopped.")

if __name__ == "__main__":
    run_simulation()
