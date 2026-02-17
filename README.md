# 🏥 MedicineGuardian (Violet Health Edition)

Bu proje, doktorlar ve hastalar için geliştirilmiş **Yapay Zeka Destekli Hibrit Tıbbi Takip Sistemi**dir.
Eski karmaşık web arayüzleri yerine, modern ve hızlı bir **Mobil Uygulama (Flutter)** ve **Python Backend** mimarisine geçiş yapılmıştır.

## 🚀 Proje Mimarisi

Sistem 3 ana bileşenden oluşur:

1.  **Backend (Python & FastAPI):**
    *   `api.py`: Tüm verileri (hasta bilgileri, mesajlar, vital bulgular) mobil uygulamaya servis eder.
    *   `shared/ai_assistant.py`: Google Gemini AI entegrasyonunu yönetir. Hastaların sorularını kişisel sağlık verilerine göre cevaplar.
    *   **Veritabanı:** SQLite (`data/app_database.db`) üzerinde tüm kullanıcı ve sağlık verileri tutulur.

2.  **Mobil Uygulama (Flutter):**
    *   `mobile_app/`: Doktor ve Hasta için geliştirilmiş modern arayüz.
    *   **Hasta Paneli:**
        *   Anlık Nabız, Tansiyon, SpO2 takibi (Grafikli).
        *   **Su Takibi:** Günlük su tüketimini kaydeder (Sunucu tabanlı).
        *   **İlaç Hatırlatıcı:** Yaklaşan ilaçları ve saatlerini gösterir.
        *   **Yapay Zeka Asistanı:** 7/24 sağlık sorularını cevaplar.
        *   **Doktor Mesajlaşma:** Atanan doktora doğrudan mesaj atabilir.
    *   **Doktor Paneli:**
        *   **Hasta Listesi:** Riskli hastaları (kırmızı) ve normal hastaları (yeşil) ayırır.
        *   **Detaylı İzleme:** Seçilen hastanın geçmiş verilerini ve grafiklerini inceler.
        *   **Mesajlaşma:** Hastalarla iletişim kurar.

3.  **Simülasyon (Python):**
    *   `run_simulation.py`: 10 adet sanal hasta oluşturur.
    *   Gerçek zamanlı olarak nabız, oksijen ve aktivite verisi üretir.
    *   Verileri veritabanına yazar, böylece mobil uygulama anlık olarak güncellenir.

## 🛠️ Kurulum ve Çalıştırma

Projeyi çalıştırmak için aşağıdaki adımları sırasıyla uygulayın:

### 1. Hazırlık
Gerekli Python kütüphanelerini yükleyin:
```bash
pip install -r requirements.txt
```

### 2. Veri Simülasyonunu Başlatın
Sanal hastaların verilerini üretmeye başlamak için:
```bash
python run_simulation.py
```
*(Bu terminal açık kalmalı)*

### 3. Backend Sunucusunu Başlatın
API'yi ayağa kaldırmak için yeni bir terminalde:
```bash
python api.py
```
*(Sunucu http://127.0.0.1:8001 adresinde çalışacaktır)*

### 4. Mobil Uygulamayı Başlatın (Simülatör)
Flutter projesini çalıştırın:
```bash
cd mobile_app
flutter run
```

## 📂 Klasör Yapısı

*   **`mobile_app/`**: Flutter mobil uygulama kodları.
*   **`shared/`**: Ortak Python modülleri (Veritabanı, AI, Yardımcı araçlar).
*   **`data/`**: SQLite veritabanı dosyası.
*   **`api.py`**: Ana sunucu dosyası.
*   **`run_simulation.py`**: Veri üretim betiği.

## ✨ Yapılan Önemli Değişiklikler

*   **Eski Kodların Temizliği:** Kullanılmayan web arayüzleri, eski test dosyaları ve gereksiz veri setleri silindi. Proje boyutu küçültüldü.
*   **AI Entegrasyonu:** Google Gemini API, "offline" gibi davranan ancak gerçek veriyle çalışan bir asistana dönüştürüldü.
*   **Su Takibi Fix:** Su takip verilerinin kaybolma sorunu, sunucu taraflı hafıza (in-memory) eklenerek çözüldü.
*   **Mesajlaşma:** Doktor ve hasta arasında gerçek zamanlı (veritabanı kayıtlı) mesajlaşma altyapısı kuruldu.
*   **UI/UX:** Modern "Violet" teması uygulandı, grafikler ve animasyonlar eklendi.

Proje artık **Yarışmaya Hazır** ve **Sunuma Uygun** durumdadır. 🩺📱
