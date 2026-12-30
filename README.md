# Tomato Monitor AI (Python + Gemini API + ESP32-CAM)

Aplikasi pemantauan kualitas daun dan fase pertumbuhan tanaman tomat menggunakan **FastAPI**, **Google AI Studio (Gemini API)**, **SQLite**, **Web Dashboard**, dan **ESP32-CAM**.

## Fitur
- Analisis kualitas daun tomat (`sehat`, `peringatan_ringan`, `sakit`) beserta skor kesehatan (0–100) dan daftar gejala.
- Deteksi fase pertumbuhan tomat (`bibit`, `vegetatif`, `berbunga`, `berbuah_muda`, `berbuah_matang`) + persentase progres.
- Dashboard web interaktif untuk uji upload manual maupun pantauan otomatis dari ESP32-CAM.
- Penyimpanan riwayat ke SQLite (`data/tomato_monitor.db`) dan arsip gambar (`data/uploads/`).

## Cara Menjalankan Server di Komputer
1. Pastikan file `.env` sudah terisi `GEMINI_API_KEY` dan `GEMINI_MODEL=gemini-3.5-flash-lite`.
2. Jalankan server dari folder `tomato-monitor`:
   ```powershell
   uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
   ```
3. Buka browser dan kunjungi:
   `http://localhost:8000`

## Menghubungkan ESP32-CAM
1. Buka `esp32_cam/esp32_cam_tomato.ino` di Arduino IDE.
2. Ubah `ssid`, `password`, dan `serverUrl` dengan IP lokal komputer Anda (cek lewat `ipconfig` di PowerShell).
3. Upload ke board **AI-Thinker ESP32-CAM**.
