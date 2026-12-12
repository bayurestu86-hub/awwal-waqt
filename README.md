# Awwal Waqt

Aplikasi pengingat waktu sholat untuk Windows. Menampilkan jadwal sholat harian, kalender Hijriah, pengingat sebelum adzan, dan layar blokir saat masuk waktu sholat lengkap dengan dalil.

Dibuat oleh **Bayu Restu F**.

## Fitur

- **Jadwal sholat harian** untuk kota atau kabupaten di Indonesia, dengan lingkaran hitung mundur ke waktu sholat berikutnya.
- **Deteksi wilayah otomatis** memakai lokasi Windows. Jika izin lokasi belum aktif, aplikasi memandu cara mengaktifkannya.
- **Kalender Hijriah** yang ditampilkan bersama tanggal Masehi.
- **Pengingat sebelum adzan** berupa notifikasi di layar, dengan durasi yang bisa diatur.
- **Layar blokir** saat masuk waktu sholat, dengan hitung mundur dan dalil acak. Dalil khusus waktu tertentu hanya muncul saat waktu sholat tersebut.
- **Audio adzan** dari pilihan muadzin, dengan mode hening.
- **Mode offline.** Jadwal, kalender, dan audio disimpan di komputer sehingga aplikasi tetap berjalan tanpa internet.
- **Tray icon** dan pengaturan startup otomatis saat Windows menyala.

## Persyaratan

- Windows 10 atau Windows 11.
- API key dari [Ahmad Sanusi API](https://api.ahmadsanusi.com). Tanpa API key, jadwal baru tidak bisa diambil, tetapi data yang sudah tersimpan tetap bisa dipakai.

Untuk menjalankan dari source code:

- Python 3.12 atau lebih baru.
- PyQt6 (`pip install -r requirements.txt`).

## Cara menjalankan

### Dari file exe

1. Unduh `Awwal Waqt.exe` dari halaman Releases atau dari hasil build Anda.
2. Jalankan exe-nya. Jika Windows SmartScreen muncul, pilih **More info → Run anyway**.
3. Buka **Pengaturan**, pilih kota, lalu isi **API Key**.

### Dari source code

```bat
python -m pip install -r requirements.txt
python Awwal-Waqt.py
```

### Membuat exe sendiri

Letakkan `Awwal-Waqt.py`, `requirements.txt`, dan `icon.ico` di satu folder, lalu jalankan:

```bat
build_exe.bat
```

Hasilnya ada di `dist\Awwal Waqt.exe`. Build membutuhkan koneksi internet untuk mengunduh PyQt6 dan PyInstaller.

## Konfigurasi API key

Ada dua cara mengisi API key:

- **Lewat Pengaturan** (disarankan). Isi kolom **API Key**, lalu klik **Cek Koneksi API** untuk memastikan key valid.
- **Lewat environment variable** `AHMAD_SANUSI_API_KEY`. Nilai di Pengaturan selalu diprioritaskan.

> API key tersimpan sebagai teks biasa di file konfigurasi. Jangan bagikan folder `%APPDATA%\Awwal Waqt` kepada orang lain.

## Lokasi data

Semua data aplikasi disimpan di:

```
%APPDATA%\Awwal Waqt\
├── config_sholat.json        pengaturan aplikasi
├── cache_ahmad_sanusi.json   cache jadwal sholat
├── cache_kalender.json       cache kalender Hijriah
└── audio\                    file audio adzan yang sudah diunduh
```

## Mode offline

Saat aplikasi berjalan dengan internet, aplikasi otomatis mengunduh jadwal sholat dan kalender untuk **365 hari ke depan**, serta audio adzan yang dipilih. Proses ini berjalan di latar belakang dan hanya mengunduh data yang belum tersimpan.

Agar aplikasi bisa dipakai offline, pastikan:

1. Aplikasi sudah dijalankan minimal sekali dengan internet dan API key sudah diisi.
2. Pengunduhan selesai. Cek ringkasannya di **Pengaturan → Mode offline**.

Jika internet mati saat unduhan berjalan, aplikasi mencoba lagi secara otomatis setiap 15 menit tanpa mengganggu.

### Memindahkan data offline ke komputer lain

Gunakan `Sinkron_Data_Offline.bat` yang disertakan di repositori ini. Letakkan file tersebut di folder yang sama dengan `Awwal Waqt.exe`, lalu jalankan:

- **[1]** menyalin data dari `%APPDATA%\Awwal Waqt` ke folder `Data Offline` di sebelah exe.
- **[2]** menyalin data dari folder `Data Offline` ke `%APPDATA%\Awwal Waqt`. Aplikasi harus ditutup terlebih dahulu.

Script ini hanya menyalin cache jadwal, cache kalender, dan folder audio. Pengaturan (`config_sholat.json`) tidak ikut disalin.

## Pemecahan masalah

| Masalah | Penyebab dan solusi |
|---|---|
| Jadwal tidak muncul | API key belum diisi atau salah. Buka Pengaturan lalu klik **Cek Koneksi API**. |
| Deteksi lokasi gagal | Aktifkan **Location services** dan **Let desktop apps access your location** di Settings → Privacy & security → Location. |
| Icon exe lama masih tampil | Cache icon Windows. Ganti nama file exe atau restart Windows Explorer. |
| Unduhan offline terus tertunda | Cek koneksi internet. Aplikasi akan mencoba lagi otomatis. |
| Exe tidak bisa ditimpa saat build | Exe masih berjalan. Tutup aplikasi, lalu jalankan build ulang. |

## Struktur repositori

```
Awwal-Waqt.py              kode utama aplikasi
requirements.txt           dependensi (PyQt6, PyInstaller)
build_exe.bat              membuat exe dengan icon
icon.ico                   icon aplikasi
Sinkron_Data_Offline.bat   sinkronisasi data offline
README.md                  dokumentasi ini
```

## Kredit

- **Bayu Restu F**, pembuat dan pengembang aplikasi.
- **[Ahmad Sanusi API](https://api.ahmadsanusi.com)**, sumber data jadwal sholat.
- **[AlAdhan](https://aladhan.com)**, penyedia audio adzan melalui CDN-nya.

## Lisensi

Tentukan lisensi sebelum repositori dipublikasikan, misalnya MIT. Tambahkan file `LICENSE` di root repositori.
