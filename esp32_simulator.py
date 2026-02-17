"""
ESP32 Wearable Device Simulator
================================
Gerçek zamanlı vital sign veri simülasyonu
Nabız, SpO2, HRV, Aktivite verilerini sanki gerçek cihazdan geliyormuş gibi üretir
"""

import numpy as np
import time
from datetime import datetime
from dataclasses import dataclass
from typing import List, Tuple
import random


@dataclass
class VitalSignPacket:
    """Tek bir veri paketi (her saniye bir tane)"""
    timestamp: str
    heart_rate: int
    spo2: int
    activity_level: float
    rr_interval: int  # R-R interval (ms)
    hrv_rmssd: float


class ESP32Simulator:
    """
    ESP32 Wearable Device simülatörü
    Gerçekçi fizyolojik veriler üretir
    """

    def __init__(self, patient_profile: dict):
        """
        Args:
            patient_profile: Hasta profili
                - age: Yaş
                - baseline_hr: Baseline kalp hızı
                - has_condition: Kardiyak hastalık var mı?
                - stress_level: Stres seviyesi (0-10)
        """
        self.profile = patient_profile
        self.time_elapsed = 0

        # Baseline değerler
        self.baseline_hr = patient_profile.get('baseline_hr', 75)
        self.baseline_spo2 = patient_profile.get('baseline_spo2', 97)
        self.baseline_hrv = patient_profile.get('baseline_hrv', 60)

        # Durum bilgisi
        self.current_state = "RESTING"  # RESTING, WALKING, EXERCISING, STRESSED
        self.state_duration = 0

        # Trend tracking
        self.hr_trend = []
        self.spo2_trend = []

    def generate_packet(self) -> VitalSignPacket:
        """Tek bir veri paketi üret"""

        # Her 30-60 saniyede durum değişebilir
        if random.random() < 0.02:  # %2 şans
            self.change_state()

        # Duruma göre veri üret
        hr, spo2, activity, rr_interval = self._generate_vitals_for_state()

        # HRV hesapla (son 5 R-R interval'den)
        hrv_rmssd = self._calculate_hrv(rr_interval)

        # Trend'e ekle
        self.hr_trend.append(hr)
        self.spo2_trend.append(spo2)
        if len(self.hr_trend) > 300:  # Son 5 dakika
            self.hr_trend.pop(0)
            self.spo2_trend.pop(0)

        self.time_elapsed += 1
        self.state_duration += 1

        return VitalSignPacket(
            timestamp=datetime.now().isoformat(),
            heart_rate=hr,
            spo2=spo2,
            activity_level=activity,
            rr_interval=rr_interval,
            hrv_rmssd=hrv_rmssd
        )

    def change_state(self):
        """Hastanın durumunu değiştir"""
        states = ["RESTING", "WALKING", "EXERCISING", "STRESSED"]
        weights = [0.6, 0.2, 0.1, 0.1]  # Dinlenme daha olası

        self.current_state = random.choices(states, weights=weights)[0]
        self.state_duration = 0

    def _generate_vitals_for_state(self) -> Tuple[int, int, float, int]:
        """Duruma göre vital signs üret"""

        if self.current_state == "RESTING":
            hr = int(np.random.normal(self.baseline_hr, 5))
            spo2 = int(np.random.normal(self.baseline_spo2, 1))
            activity = np.random.uniform(0, 0.1)
            rr_interval = int(60000 / hr)  # ms

        elif self.current_state == "WALKING":
            hr = int(np.random.normal(self.baseline_hr + 20, 8))
            spo2 = int(np.random.normal(self.baseline_spo2, 1))
            activity = np.random.uniform(0.3, 0.5)
            rr_interval = int(60000 / hr)

        elif self.current_state == "EXERCISING":
            hr = int(np.random.normal(self.baseline_hr + 50, 10))
            spo2 = int(np.random.normal(self.baseline_spo2 - 2, 2))
            activity = np.random.uniform(0.7, 0.95)
            rr_interval = int(60000 / hr)

        elif self.current_state == "STRESSED":
            # Stres: Yüksek HR, düşük HRV, normal aktivite
            hr = int(np.random.normal(self.baseline_hr + 30, 12))
            spo2 = int(np.random.normal(self.baseline_spo2 - 1, 2))
            activity = np.random.uniform(0.05, 0.15)
            rr_interval = int(60000 / hr) + int(np.random.normal(0, 50))  # Yüksek varyans

        # Hasta durumu varsa anomali ekle
        if self.profile.get('has_condition', False):
            if random.random() < 0.05:  # %5 anomali şansı
                hr += int(np.random.normal(20, 10))
                spo2 -= int(np.random.normal(3, 2))

        # Sınırla
        hr = np.clip(hr, 45, 180)
        spo2 = np.clip(spo2, 85, 100)
        activity = np.clip(activity, 0, 1)
        rr_interval = max(300, min(1500, rr_interval))

        return hr, spo2, activity, rr_interval

    def _calculate_hrv(self, current_rr: int) -> float:
        """HRV RMSSD hesapla"""
        # Basitleştirilmiş HRV hesabı

        if self.current_state == "RESTING":
            hrv = np.random.normal(self.baseline_hrv, 10)
        elif self.current_state == "WALKING":
            hrv = np.random.normal(self.baseline_hrv - 15, 8)
        elif self.current_state == "EXERCISING":
            hrv = np.random.normal(self.baseline_hrv - 30, 10)
        elif self.current_state == "STRESSED":
            hrv = np.random.normal(self.baseline_hrv - 25, 15)

        # Hasta durumu
        if self.profile.get('has_condition', False):
            hrv -= 10

        # Yaş etkisi
        age = self.profile.get('age', 50)
        age_penalty = (age - 30) * 0.3
        hrv -= age_penalty

        return max(15, min(120, hrv))

    def get_current_state_info(self) -> dict:
        """Mevcut durum bilgisi"""
        return {
            "state": self.current_state,
            "duration": self.state_duration,
            "time_elapsed": self.time_elapsed,
            "hr_mean_5min": np.mean(self.hr_trend) if self.hr_trend else self.baseline_hr,
            "spo2_mean_5min": np.mean(self.spo2_trend) if self.spo2_trend else self.baseline_spo2
        }


class ScenarioSimulator:
    """Önceden tanımlı senaryolar için simülatör"""

    @staticmethod
    def normal_day():
        """Normal bir gün simülasyonu"""
        profile = {
            'age': 45,
            'baseline_hr': 72,
            'baseline_spo2': 97,
            'baseline_hrv': 65,
            'has_condition': False
        }
        return ESP32Simulator(profile)

    @staticmethod
    def cardiac_patient():
        """Kardiyak hasta simülasyonu"""
        profile = {
            'age': 68,
            'baseline_hr': 78,
            'baseline_spo2': 95,
            'baseline_hrv': 35,
            'has_condition': True
        }
        return ESP32Simulator(profile)

    @staticmethod
    def athlete():
        """Atlet profili"""
        profile = {
            'age': 28,
            'baseline_hr': 55,
            'baseline_spo2': 98,
            'baseline_hrv': 90,
            'has_condition': False
        }
        return ESP32Simulator(profile)

    @staticmethod
    def elderly_diabetic():
        """Yaşlı diyabetik hasta"""
        profile = {
            'age': 72,
            'baseline_hr': 80,
            'baseline_spo2': 94,
            'baseline_hrv': 30,
            'has_condition': True
        }
        return ESP32Simulator(profile)


# Test kodu
if __name__ == "__main__":
    print("ESP32 Wearable Device Simulator")
    print("=" * 60)

    # Normal hasta simülasyonu
    sim = ScenarioSimulator.cardiac_patient()

    print("\nReal-time data stream (10 seconds)...\n")

    for i in range(10):
        packet = sim.generate_packet()
        state_info = sim.get_current_state_info()

        print(f"[{i+1:02d}] {packet.timestamp.split('T')[1][:8]}")
        print(f"    HR: {packet.heart_rate:3d} bpm | SpO2: {packet.spo2:3d}% | "
              f"Activity: {packet.activity_level:.2f} | HRV: {packet.hrv_rmssd:.1f}ms")
        print(f"    State: {state_info['state']} (duration: {state_info['duration']}s)")
        print()

        time.sleep(1)

    print("\nSimulation completed!")
