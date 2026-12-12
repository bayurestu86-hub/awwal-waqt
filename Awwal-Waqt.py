import sys
import json
import os
import random
import math
import base64
import subprocess
import time
import datetime
import urllib.request
import urllib.parse
import urllib.error
import threading
import winreg
import ctypes
from ctypes import wintypes
from PyQt6.QtWidgets import (
    QFileIconProvider, QTabWidget, QButtonGroup, QGridLayout, QApplication, QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QDialog, QLineEdit, QFormLayout, QFrame, QSlider,
    QGraphicsDropShadowEffect, QMessageBox, QComboBox,
    QSystemTrayIcon, QMenu, QCheckBox, QScrollArea, QSpinBox
)
from PyQt6.QtCore import Qt, QTimer, QRectF, QPoint, QPointF, QUrl, pyqtSignal, QObject, QSize, QFileInfo
from PyQt6.QtGui import (
    QPainter, QPen, QColor, QFont, QLinearGradient, QIcon, QPixmap, QAction, QPolygonF
)
from PyQt6.QtMultimedia import QMediaPlayer, QAudioOutput

# Data disimpan di %APPDATA%\Awwal Waqt agar tetap berfungsi saat dijalankan sebagai exe
# dari folder/shortcut mana pun (dan tidak tergantung folder kerja saat startup Windows).
DATA_DIR = os.path.join(os.getenv("APPDATA") or os.path.expanduser("~"), "Awwal Waqt")
os.makedirs(DATA_DIR, exist_ok=True)
CONFIG_FILE = os.path.join(DATA_DIR, "config_sholat.json")
CACHE_FILE = os.path.join(DATA_DIR, "cache_ahmad_sanusi.json")
CALENDAR_CACHE_FILE = os.path.join(DATA_DIR, "cache_kalender.json")
TRACK_FILE = os.path.join(DATA_DIR, "track_sholat.json")
AUDIO_DIR = os.path.join(DATA_DIR, "audio")
OFFLINE_DAYS = 365
OFFLINE_MSG = "Tidak ada koneksi internet"  # awalan pesan untuk gangguan jaringan
os.makedirs(AUDIO_DIR, exist_ok=True)
API_BASE_URL = "https://api.ahmadsanusi.com"
API_KEY_ENV_VAR = "AHMAD_SANUSI_API_KEY"
STARTUP_REG_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
APP_NAME = "Awwal Waqt"
# Pengaturan API yang aktif (diisi dari config_sholat.json)
API_SETTINGS = {"base_url": API_BASE_URL, "api_key": ""}
# Skala ukuran font untuk layar blokir & notifikasi (diisi dari pengaturan)
UI_SCALE = {"factor": 1.0}


def fs(px: int) -> int:
    return max(6, int(round(px * UI_SCALE["factor"])))
ARABIC_FONT_OPTIONS = ["Traditional Arabic", "Arabic Typesetting", "Amiri", "Scheherazade New", "Lateef", "Segoe UI"]
APP_REG_NAME = "AwwalWaqt"
APP_REG_NAME_LEGACY = "WidgetJadwalSholatAlAdhan"
LOCATION_BUTTON_TOOLTIP = "Deteksi wilayah otomatis dari lokasi Windows lalu perbarui jadwal"

# Daftar kota/kabupaten untuk pencarian wilayah Ahmad Sanusi API
KOTA_INDONESIA = [
    ("Kota Cimahi, Jawa Barat", "Cimahi"),
    ("Kota Bandung, Jawa Barat", "Bandung"),
    ("Kab. Bandung, Jawa Barat", "Soreang"),
    ("Kab. Bandung Barat, Jawa Barat", "Ngamprah"),
    ("Kab. Sumedang, Jawa Barat", "Sumedang"),
    ("Kab. Garut, Jawa Barat", "Garut"),
    ("Kota Tasikmalaya, Jawa Barat", "Tasikmalaya"),
    ("Kota Cirebon, Jawa Barat", "Cirebon"),
    ("Kota Bogor, Jawa Barat", "Bogor"),
    ("Kota Depok, Jawa Barat", "Depok"),
    ("Kota Bekasi, Jawa Barat", "Bekasi"),
    ("Kab. Karawang, Jawa Barat", "Karawang"),
    ("Kota Sukabumi, Jawa Barat", "Sukabumi"),
    ("DKI Jakarta", "Jakarta"),
    ("Kota Tangerang, Banten", "Tangerang"),
    ("Kota Tangerang Selatan, Banten", "Tangerang Selatan"),
    ("Kota Serang, Banten", "Serang"),
    ("Kota Semarang, Jawa Tengah", "Semarang"),
    ("Kota Surakarta (Solo), Jawa Tengah", "Surakarta"),
    ("Kab. Banyumas (Purwokerto), Jawa Tengah", "Purwokerto"),
    ("Kota Magelang, Jawa Tengah", "Magelang"),
    ("Kota Tegal, Jawa Tengah", "Tegal"),
    ("Kota Pekalongan, Jawa Tengah", "Pekalongan"),
    ("DI Yogyakarta", "Yogyakarta"),
    ("Kota Surabaya, Jawa Timur", "Surabaya"),
    ("Kota Malang, Jawa Timur", "Malang"),
    ("Kab. Sidoarjo, Jawa Timur", "Sidoarjo"),
    ("Kota Kediri, Jawa Timur", "Kediri"),
    ("Kab. Jember, Jawa Timur", "Jember"),
    ("Kab. Banyuwangi, Jawa Timur", "Banyuwangi"),
    ("Kota Denpasar, Bali", "Denpasar"),
    ("Kota Mataram, NTB", "Mataram"),
    ("Kota Kupang, NTT", "Kupang"),
    ("Kota Banda Aceh, Aceh", "Banda Aceh"),
    ("Kota Medan, Sumatera Utara", "Medan"),
    ("Kota Padang, Sumatera Barat", "Padang"),
    ("Kota Pekanbaru, Riau", "Pekanbaru"),
    ("Kota Batam, Kepulauan Riau", "Batam"),
    ("Kota Jambi, Jambi", "Jambi"),
    ("Kota Palembang, Sumatera Selatan", "Palembang"),
    ("Kota Bengkulu, Bengkulu", "Bengkulu"),
    ("Kota Bandar Lampung, Lampung", "Bandar Lampung"),
    ("Kota Pontianak, Kalimantan Barat", "Pontianak"),
    ("Kota Palangka Raya, Kalimantan Tengah", "Palangka Raya"),
    ("Kota Banjarmasin, Kalimantan Selatan", "Banjarmasin"),
    ("Kota Samarinda, Kalimantan Timur", "Samarinda"),
    ("Kota Balikpapan, Kalimantan Timur", "Balikpapan"),
    ("Kota Makassar, Sulawesi Selatan", "Makassar"),
    ("Kota Palu, Sulawesi Tengah", "Palu"),
    ("Kota Kendari, Sulawesi Tenggara", "Kendari"),
    ("Kota Manado, Sulawesi Utara", "Manado"),
    ("Kota Gorontalo, Gorontalo", "Gorontalo"),
    ("Kota Ambon, Maluku", "Ambon"),
    ("Kota Ternate, Maluku Utara", "Ternate"),
    ("Kota Jayapura, Papua", "Jayapura")
]

# Koordinat pusat kota (perkiraan) untuk mencocokkan lokasi GPS ke kota terdekat.
# Kunci = nilai api_city pada KOTA_INDONESIA.
CITY_COORDS = {
    "Cimahi": (-6.8722, 107.5423), "Bandung": (-6.9175, 107.6191),
    "Soreang": (-7.0230, 107.5200), "Ngamprah": (-6.8400, 107.4900),
    "Sumedang": (-6.8380, 107.9230), "Garut": (-7.2270, 107.9087),
    "Tasikmalaya": (-7.3274, 108.2207), "Cirebon": (-6.7063, 108.5571),
    "Bogor": (-6.5971, 106.8060), "Depok": (-6.4025, 106.7942),
    "Bekasi": (-6.2383, 106.9756), "Karawang": (-6.3015, 107.3020),
    "Sukabumi": (-6.9278, 106.9306), "Jakarta": (-6.2088, 106.8456),
    "Tangerang": (-6.1783, 106.6319), "Tangerang Selatan": (-6.2886, 106.7179),
    "Serang": (-6.1200, 106.1503), "Semarang": (-6.9667, 110.4167),
    "Surakarta": (-7.5755, 110.8243), "Purwokerto": (-7.4242, 109.2300),
    "Magelang": (-7.4797, 110.2177), "Tegal": (-6.8694, 109.1402),
    "Pekalongan": (-6.8886, 109.6753), "Yogyakarta": (-7.7956, 110.3695),
    "Surabaya": (-7.2575, 112.7521), "Malang": (-7.9666, 112.6326),
    "Sidoarjo": (-7.4478, 112.7183), "Kediri": (-7.8480, 112.0178),
    "Jember": (-8.1845, 113.6681), "Banyuwangi": (-8.2191, 114.3691),
    "Denpasar": (-8.6705, 115.2126), "Mataram": (-8.5833, 116.1167),
    "Kupang": (-10.1772, 123.6070), "Banda Aceh": (5.5483, 95.3238),
    "Medan": (3.5952, 98.6722), "Padang": (-0.9471, 100.4172),
    "Pekanbaru": (0.5071, 101.4478), "Batam": (1.0456, 104.0305),
    "Jambi": (-1.6101, 103.6131), "Palembang": (-2.9761, 104.7754),
    "Bengkulu": (-3.8004, 102.2655), "Bandar Lampung": (-5.3971, 105.2668),
    "Pontianak": (-0.0263, 109.3425), "Palangka Raya": (-2.2161, 113.9135),
    "Banjarmasin": (-3.3186, 114.5944), "Samarinda": (-0.5022, 117.1536),
    "Balikpapan": (-1.2379, 116.8529), "Makassar": (-5.1477, 119.4327),
    "Palu": (-0.8917, 119.8707), "Kendari": (-3.9985, 122.5126),
    "Manado": (1.4748, 124.8421), "Gorontalo": (0.5435, 123.0568),
    "Ambon": (-3.6954, 128.1814), "Ternate": (0.7918, 127.3814),
    "Jayapura": (-2.5337, 140.7181),
}

# Daftar Suara Adzan Resmi dari CDN AlAdhan + Nama Mu'adzin
ADZAN_ALADHAN_CDN = {
    "Adzan Ahmad Al-Nafees": {
        "url": "https://cdn.aladhan.com/audio/adhans/a1.mp3",
        "muadzin": "Syaikh Ahmad Al-Nafees"
    },
    "Adzan Hafiz Mustafa Özcan": {
        "url": "https://cdn.aladhan.com/audio/adhans/a2.mp3",
        "muadzin": "Hafiz Mustafa Özcan (Turki)"
    },
    "Adzan Mishary Rashid Alafasy": {
        "url": "https://cdn.aladhan.com/audio/adhans/a9.mp3",
        "muadzin": "Syaikh Mishary Rashid Alafasy"
    },
    "Adzan Mansour Al-Zahrani": {
        "url": "https://cdn.aladhan.com/audio/adhans/a11-mansour-al-zahrani.mp3",
        "muadzin": "Syaikh Mansour Al-Zahrani"
    },
    "Adzan Masjidil Haram (Makkah)": {
        "url": "https://cdn.aladhan.com/audio/adhans/a4.mp3",
        "muadzin": "Mu'adzin Masjidil Haram, Makkah"
    },
    "Tanpa Suara (Hening)": {
        "url": "NONE",
        "muadzin": "Mode Hening (Tanpa Audio)"
    }
}

# ==========================================
# KOLEKSI 14 AYAT & HADITS KEUTAMAAN SHOLAT
# ==========================================
DALIL_SHOLAT = [
    {
        "kategori": "KEUTAMAAN SHOLAT AWAL WAKTU",
        "waktu": None,
        "arab": "أَيُّ الْعَمَلِ أَحَبُّ إِلَى اللَّهِ؟ قَالَ: الصَّلاَةُ عَلَى وَقْتِهَا",
        "arti": "“Amalan apakah yang paling dicintai oleh Allah?” Beliau ﷺ menjawab: “Sholat tepat pada waktunya.”",
        "sumber": "HR. Bukhari no. 527 & Muslim no. 85"
    },
    {
        "kategori": "KEWAJIBAN MENJAGA WAKTU SHOLAT",
        "waktu": None,
        "arab": "إِنَّ الصَّلَاةَ كَانَتْ عَلَى الْمُؤْمِنِينَ كِتَابًا مَّوْقُوتًا",
        "arti": "“Sungguh, sholat itu adalah kewajiban yang ditentukan waktunya atas orang-orang yang beriman.”",
        "sumber": "QS. An-Nisa' [4]: 103"
    },
    {
        "kategori": "ANCAMAN MELALAIKAN SHOLAT",
        "waktu": None,
        "arab": "فَوَيْلٌ لِّلْمُصَلِّينَ ﴿٤﴾ الَّذِينَ هُمْ عَن صَلَاتِهِمْ سَاهُونَ ﴿٥﴾",
        "arti": "“Maka celakalah orang-orang yang sholat, (yaitu) orang-orang yang lalai terhadap sholatnya.”",
        "sumber": "QS. Al-Ma'un [107]: 4–5"
    },
    {
        "kategori": "PERINGATAN MENINGGALKAN SHOLAT",
        "waktu": None,
        "arab": "الْعَهْدُ الَّذِي بَيْنَنَا وَبَيْنَهُمُ الصَّلاَةُ، فَمَنْ تَرَكَهَا فَقَدْ كَفَرَ",
        "arti": "“Perjanjian antara kami dan mereka adalah sholat. Barangsiapa meninggalkannya, maka sungguh ia telah kafir.”",
        "sumber": "HR. Tirmidzi no. 2621 & An-Nasa'i no. 463"
    },
    {
        "kategori": "CAHAYA & KESELAMATAN DI HARI KIAMAT",
        "waktu": None,
        "arab": "مَنْ حَافَظَ عَلَيْهَا كَانَتْ لَهُ نُورًا وَبُرْهَانًا وَنَجَاةً يَوْمَ الْقِيَامَةِ",
        "arti": "“Barangsiapa menjaga sholatnya, maka sholat itu akan menjadi cahaya, bukti nyata, dan keselamatan baginya pada hari kiamat.”",
        "sumber": "HR. Ahmad no. 6576"
    },
    {
        "kategori": "MEMELIHARA SHOLAT WUSTHA (ASHAR)",
        "waktu": "Ashar",
        "arab": "حَافِظُوا عَلَى الصَّلَوَاتِ وَالصَّلَاةِ الْوُسْطَىٰ وَقُومُوا لِلَّهِ قَانِتِينَ",
        "arti": "“Peliharalah semua sholat dan sholat Wustha (Ashar). Dan laksanakanlah sholat karena Allah dengan khusyuk.”",
        "sumber": "QS. Al-Baqarah [2]: 238"
    },
    {
        "kategori": "BAHAYA MENUNDA SHOLAT ASHAR",
        "waktu": "Ashar",
        "arab": "الَّذِي تَفُوتُهُ صَلاَةُ الْعَصْرِ كَأَنَّمَا وُتِرَ أَهْلَهُ وَمَالَهُ",
        "arti": "“Orang yang terlewat dari sholat Ashar, seakan-akan ia telah kehilangan seluruh keluarga dan hartanya.”",
        "sumber": "HR. Bukhari no. 552 & Muslim no. 626"
    },
    {
        "kategori": "AMALAN PERTAMA YANG DIHISAB",
        "waktu": None,
        "arab": "إِنَّ أَوَّلَ مَا يُحَاسَبُ بِهِ الْعَبْدُ يَوْمَ الْقِيَامَةِ مِنْ عَمَلِهِ صَلَاتُهُ",
        "arti": "“Sesungguhnya amal hamba yang pertama kali akan dihisab pada hari kiamat adalah sholatnya. Jika sholatnya baik, sungguh ia beruntung dan selamat.”",
        "sumber": "HR. Tirmidzi no. 413"
    },
    {
        "kategori": "JAMINAN SURGA BAGI PENJAGA SHOLAT",
        "waktu": None,
        "arab": "خَمْسُ صَلَوَاتٍ افْتَرَضَهُنَّ اللَّهُ... مَنْ جَاءَ بِهِنَّ كَانَ لَهُ عِنْدَ اللَّهِ عَهْدٌ أَنْ يُدْخِلَهُ اللَّهُ الْجَنَّةَ",
        "arti": "“Lima sholat yang Allah wajibkan... Barangsiapa menjaganya dengan baik, ia memiliki janji di sisi Allah untuk dimasukkan ke dalam surga.”",
        "sumber": "HR. Abu Dawud no. 1420"
    },
    {
        "kategori": "SHOLAT MENCEGAH PERBUATAN KEJI & MUNGKAR",
        "waktu": None,
        "arab": "وَأَقِمِ الصَّلَاةَ ۖ إِنَّ الصَّلَاةَ تَنْهَىٰ عَنِ الْفَحْشَاءِ وَالْمُنكَرِ",
        "arti": "“Dan dirikanlah sholat. Sesungguhnya sholat itu mencegah dari perbuatan-perbuatan keji dan mungkar.”",
        "sumber": "QS. Al-'Ankabut [29]: 45"
    },
    {
        "kategori": "PEMBEDA ANTARA IMAN DAN KEKUFURAN",
        "waktu": None,
        "arab": "إِنَّ بَيْنَ الرَّجُلِ وَبَيْنَ الشِّرْكِ وَالْكُفْرِ تَرْكَ الصَّلاَةِ",
        "arti": "“Sesungguhnya batas pemisah antara seseorang dengan kesyirikan dan kekufuran adalah meninggalkan sholat.”",
        "sumber": "HR. Muslim no. 82"
    },
    {
        "kategori": "KEUTAMAAN SHOLAT BERJAMAAH",
        "waktu": None,
        "arab": "صَلاَةُ الْجَمَاعَةِ تَفْضُلُ صَلاَةَ الْفَذِّ بِسَبْعٍ وَعِشْرِينَ دَرَجَةً",
        "arti": "“Sholat berjamaah lebih utama dibandingkan sholat sendirian dengan dua puluh tujuh derajat.”",
        "sumber": "HR. Bukhari no. 645 & Muslim no. 650"
    },
    {
        "kategori": "PERTOLONGAN ALLAH LEWAT SABAR & SHOLAT",
        "waktu": None,
        "arab": "يَا أَيُّهَا الَّذِينَ آمَنُوا اسْتَعِينُوا بِالصَّبْرِ وَالصَّلَاةِ ۚ إِنَّ اللَّهَ مَعَ الصَّابِرِينَ",
        "arti": "“Wahai orang-orang yang beriman! Mohonlah pertolongan (kepada Allah) dengan sabar dan sholat. Sungguh, Allah beserta orang-orang yang sabar.”",
        "sumber": "QS. Al-Baqarah [2]: 153"
    },
    {
        "kategori": "AKIBAT MENYIA-NYIAKAN SHOLAT",
        "waktu": None,
        "arab": "فَخَلَفَ مِن بَعْدِهِمْ خَلْفٌ أَضَاعُوا الصَّلَاةَ وَاتَّبَعُوا الشَّهَوَاتِ ۖ فَسَوْفَ يَلْقَوْنَ غَيًّا",
        "arti": "“Kemudian datanglah setelah mereka generasi yang menyia-nyiakan sholat dan memperturutkan hawa nafsu, maka mereka kelak akan menemui kesesatan.”",
        "sumber": "QS. Maryam [19]: 59"
    },
    {
        "kategori": "SUNNAH FAJAR LEBIH BAIK DARI DUNIA",
        "waktu": "Subuh",
        "arab": "رَكْعَتَا الْفَجْرِ خَيْرٌ مِنَ الدُّنْيَا وَمَا فِيهَا",
        "arti": "“Dua rakaat sunnah fajar itu lebih baik daripada dunia dan segala isinya.”",
        "sumber": "HR. Muslim no. 725"
    },
    {
        "kategori": "SHOLAT SUBUH DALAM JAMINAN ALLAH",
        "waktu": "Subuh",
        "arab": "مَنْ صَلَّى الصُّبْحَ فَهُوَ فِي ذِمَّةِ اللَّهِ",
        "arti": "“Barangsiapa shalat Subuh, maka ia berada dalam jaminan Allah.”",
        "sumber": "HR. Muslim no. 657"
    },
    {
        "kategori": "SHOLAT SUBUH DISAKSIKAN MALAIKAT",
        "waktu": "Subuh",
        "arab": "إِنَّ قُرْآنَ الْفَجْرِ كَانَ مَشْهُودًا",
        "arti": "“Sesungguhnya shalat Subuh itu disaksikan (oleh malaikat).”",
        "sumber": "QS. Al-Isra' [17]: 78"
    },
    {
        "kategori": "DIRIKANLAH SHOLAT DARI TERGELINCIRNYA MATAHARI",
        "waktu": "Zuhur",
        "arab": "أَقِمِ الصَّلَاةَ لِدُلُوكِ الشَّمْسِ إِلَىٰ غَسَقِ اللَّيْلِ",
        "arti": "“Dirikanlah shalat dari tergelincirnya matahari sampai gelapnya malam.”",
        "sumber": "QS. Al-Isra' [17]: 78"
    },
    {
        "kategori": "TASBIH DI WAKTU PETANG (MAGHRIB)",
        "waktu": "Maghrib",
        "arab": "فَسُبْحَانَ اللَّهِ حِينَ تُمْسُونَ وَحِينَ تُصْبِحُونَ",
        "arti": "“Maka bertasbihlah kepada Allah ketika kamu berada di waktu petang dan ketika kamu berada di waktu subuh.”",
        "sumber": "QS. Ar-Rum [30]: 17"
    },
    {
        "kategori": "SHOLAT ISYA & SUBUH PALING BERAT BAGI MUNAFIK",
        "waktu": "Isya",
        "arab": "أَثْقَلُ الصَّلَوَاتِ عَلَى الْمُنَافِقِينَ صَلَاةُ الْعِشَاءِ وَصَلَاةُ الْفَجْرِ",
        "arti": "“Shalat yang paling berat bagi orang munafik adalah shalat Isya dan shalat Subuh.”",
        "sumber": "HR. Bukhari no. 657 & Muslim no. 651"
    },
    {
        "kategori": "ISYA BERJAMAAH SEPERTI SHOLAT SEPARUH MALAM",
        "waktu": "Isya",
        "arab": "مَنْ صَلَّى الْعِشَاءَ فِي جَمَاعَةٍ فَكَأَنَّمَا قَامَ نِصْفَ اللَّيْلِ",
        "arti": "“Barangsiapa shalat Isya berjamaah, seakan-akan ia telah shalat separuh malam.”",
        "sumber": "HR. Muslim no. 656"
    },
    {
        "kategori": "MENDIRIKAN SHOLAT UNTUK MENGINGAT ALLAH",
        "waktu": None,
        "arab": "وَأَقِمِ الصَّلَاةَ لِذِكْرِي",
        "arti": "“Dan dirikanlah shalat untuk mengingat-Ku.”",
        "sumber": "QS. Thaha [20]: 14"
    },
    {
        "kategori": "PERINTAH SHOLAT, ZAKAT & TAAT RASUL",
        "waktu": None,
        "arab": "وَأَقِيمُوا الصَّلَاةَ وَآتُوا الزَّكَاةَ وَأَطِيعُوا الرَّسُولَ لَعَلَّكُمْ تُرْحَمُونَ",
        "arti": "“Dan dirikanlah shalat, tunaikanlah zakat, dan taatilah Rasul agar kamu diberi rahmat.”",
        "sumber": "QS. An-Nur [24]: 56"
    }
]


# ==========================================
# LOW-LEVEL WINDOWS KEYBOARD BLOCKER (CTYPES)
# ==========================================
class WindowsKeyboardBlocker:
    """Memblokir semua input keyboard & system shortcut Windows saat layar kunci aktif."""
    WH_KEYBOARD_LL = 13

    def __init__(self):
        self.hook_id = None
        self.user32 = ctypes.windll.user32
        self.kernel32 = ctypes.windll.kernel32
        self.HOOKPROC = ctypes.WINFUNCTYPE(
            ctypes.c_long, ctypes.c_int, wintypes.WPARAM, wintypes.LPARAM
        )
        self.pointer = self.HOOKPROC(self._hook_callback)

    def _hook_callback(self, nCode, wParam, lParam):
        if nCode >= 0:
            return 1
        return self.user32.CallNextHookEx(self.hook_id, nCode, wParam, lParam)

    def start(self):
        if self.hook_id is not None:
            return
        try:
            h_mod = self.kernel32.GetModuleHandleW(None)
            self.hook_id = self.user32.SetWindowsHookExW(
                self.WH_KEYBOARD_LL, self.pointer, h_mod, 0
            )
        except Exception:
            self.hook_id = None

    def stop(self):
        if self.hook_id is not None:
            try:
                self.user32.UnhookWindowsHookEx(self.hook_id)
            except Exception:
                pass
            self.hook_id = None


# ==========================================
# HELPER WINDOWS STARTUP REGISTRY
# ==========================================
def is_startup_enabled() -> bool:
    for reg_name in (APP_REG_NAME, APP_REG_NAME_LEGACY):
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, STARTUP_REG_KEY, 0, winreg.KEY_READ) as key:
                winreg.QueryValueEx(key, reg_name)
                return True
        except OSError:
            continue
    return False


def set_windows_startup(enable: bool):
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, STARTUP_REG_KEY, 0, winreg.KEY_SET_VALUE) as key:
            if enable:
                if getattr(sys, "frozen", False):
                    cmd = f'"{sys.executable}"'
                else:
                    script_path = os.path.abspath(__file__)
                    pythonw = sys.executable.replace("python.exe", "pythonw.exe")
                    exe = pythonw if os.path.exists(pythonw) else sys.executable
                    cmd = f'"{exe}" "{script_path}"'
                winreg.SetValueEx(key, APP_REG_NAME, 0, winreg.REG_SZ, cmd)
            else:
                try:
                    winreg.DeleteValue(key, APP_REG_NAME)
                except FileNotFoundError:
                    pass
            # Bersihkan entri startup dari nama lama agar tidak dobel
            try:
                winreg.DeleteValue(key, APP_REG_NAME_LEGACY)
            except OSError:
                pass
    except Exception:
        pass


# ==========================================
# HELPER IKON PUTIH REFRESH VEKTOR
# ==========================================
def create_white_refresh_icon(size=18, angle=0) -> QIcon:
    pix = QPixmap(size, size)
    pix.fill(Qt.GlobalColor.transparent)
    p = QPainter(pix)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.translate(size / 2, size / 2)
    p.rotate(angle)
    p.translate(-size / 2, -size / 2)

    pen = QPen(QColor("#FFFFFF"), 1.8, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap)
    p.setPen(pen)

    margin = 3.5
    rect = QRectF(margin, margin, size - 2 * margin, size - 2 * margin)
    p.drawArc(rect, 45 * 16, 290 * 16)

    p.setBrush(QColor("#FFFFFF"))
    p.setPen(Qt.PenStyle.NoPen)
    arrow = QPolygonF([
        QPointF(size - 3.0, size * 0.25),
        QPointF(size - 7.0, size * 0.25),
        QPointF(size - 3.0, size * 0.48)
    ])
    p.drawPolygon(arrow)
    p.end()
    return QIcon(pix)


# ==========================================
# WORKERS AHMAD SANUSI API (JADWAL SHOLAT & KALENDER)
# ==========================================
class ApiSignals(QObject):
    schedule_ready = pyqtSignal(dict)
    schedule_error = pyqtSignal(str, str, str)
    calendar_ready = pyqtSignal(dict)
    calendar_error = pyqtSignal(str)


# Waktu tambahan dari API (opsional). Nama dinormalisasi: huruf kecil, tanpa spasi/underscore.
OPTIONAL_TIME_FIELDS = {
    "Sunrise": ("terbit", "syuruq", "sunrise"),
    "Midnight": ("tengahmalam", "midnight"),
}
PRAYER_ORDER = ["Subuh", "Zuhur", "Ashar", "Maghrib", "Isya"]
TRACK_PARTS = ["Awal", "Tengah", "Akhir"]


def build_prayer_windows(day_times, extra, next_subuh=None):
    """Rentang setiap sholat wajib dan pembagiannya menjadi tiga bagian yang sama panjang.
    Subuh berakhir saat terbit, Isya berakhir tengah malam, sholat lain berakhir saat sholat berikutnya."""
    windows = []
    for i, name in enumerate(PRAYER_ORDER):
        start = day_times.get(name)
        if start is None:
            continue
        if name == "Subuh":
            end = extra.get("Terbit") or day_times.get("Zuhur")
            approx = extra.get("Terbit") is None
        elif name == "Isya":
            end = extra.get("Tengah Malam") or next_subuh
            approx = extra.get("Tengah Malam") is None
        else:
            end = day_times.get(PRAYER_ORDER[i + 1])
            approx = False
        if end is None or end <= start:
            continue
        total = (end - start).total_seconds()
        bounds = [start + datetime.timedelta(seconds=total * k / 3) for k in range(4)]
        parts = [(TRACK_PARTS[k], bounds[k], bounds[k + 1]) for k in range(3)]
        windows.append({"name": name, "start": start, "end": end, "parts": parts, "approx": approx})
    return windows


def summarize_track(track, valid_keys):
    """Menghitung jumlah per sholat untuk tanggal-tanggal yang punya jadwal."""
    result = {name: {"Jadwal": 0, "Awal": 0, "Tengah": 0, "Akhir": 0, "Tidak": 0, "Qadha": 0, "Dicatat": 0}
              for name in PRAYER_ORDER}
    for d_key in valid_keys:
        day = track.get(d_key, {})
        for name in PRAYER_ORDER:
            res = result[name]
            res["Jadwal"] += 1
            entry = day.get(name)
            if not entry:
                continue
            res["Dicatat"] += 1
            if entry.get("status") == "tidak":
                res["Tidak"] += 1
            elif entry.get("status") == "dikerjakan":
                part = entry.get("part")
                if part in TRACK_PARTS:
                    res[part] += 1
                if entry.get("qadha"):
                    res["Qadha"] += 1
    return result


def load_track():
    return load_json_file(TRACK_FILE)


def save_track(track):
    save_json_file(TRACK_FILE, track)


def app_icon():
    """Icon aplikasi. Saat jadi exe, diambil dari file exe itu sendiri (sama dengan icon exe).
    Saat dijalankan dari .py, memakai icon.ico di folder yang sama bila ada."""
    if getattr(sys, "frozen", False):
        icon = QFileIconProvider().icon(QFileInfo(sys.executable))
        if not icon.isNull():
            return icon
    ico = os.path.join(os.path.dirname(os.path.abspath(__file__)), "icon.ico")
    if os.path.isfile(ico):
        return QIcon(ico)
    return None


def api_get_json(path: str, params: dict | None = None, api_key: str | None = None, base_url: str | None = None):
    query = urllib.parse.urlencode(params or {})
    url = f"{(base_url or API_SETTINGS['base_url'])}{path}"
    if query:
        url = f"{url}?{query}"
    headers = {"User-Agent": "AwwalWaqt/1.0"}
    if api_key:
        headers["X-API-Key"] = api_key
    req = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=8) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        if e.code in (401, 403):
            raise RuntimeError("API key tidak valid atau tidak memiliki akses.") from e
        body = ""
        try:
            body = e.read().decode("utf-8", "replace")[:200]
        except Exception:
            pass
        raise RuntimeError(f"API mengembalikan HTTP {e.code}." + (f" Respons: {body}" if body else "")) from e

    if not isinstance(payload, dict) or payload.get("status", "success") != "success" or "data" not in payload:
        detail = payload.get("detail") or payload.get("message") if isinstance(payload, dict) else None
        if not detail:
            detail = f"Format respons API tidak valid. Respons: {str(payload)[:200]}"
        raise RuntimeError(str(detail))
    return payload["data"]


def get_api_key() -> str:
    if API_SETTINGS.get("api_key"):
        return API_SETTINGS["api_key"]
    api_key = os.environ.get(API_KEY_ENV_VAR, "").strip()
    if api_key:
        return api_key

    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment", 0, winreg.KEY_READ) as key:
            api_key, _ = winreg.QueryValueEx(key, API_KEY_ENV_VAR)
    except FileNotFoundError:
        return ""
    except OSError as e:
        raise RuntimeError(f"Tidak dapat membaca environment variable {API_KEY_ENV_VAR}: {e}") from e

    return str(api_key).strip()


def resolve_location_code(city_query: str, api_key: str) -> str:
    locations = api_get_json(
        "/v1/sholat/wilayah/search",
        params={"q": city_query},
        api_key=api_key
    )
    if isinstance(locations, dict):
        for key in ("wilayah", "results", "items"):
            if isinstance(locations.get(key), list):
                locations = locations[key]
                break
        else:
            locations = [locations] if locations.get("kode") or locations.get("code") else []
    if not isinstance(locations, list) or not locations:
        raise RuntimeError(f"Wilayah '{city_query}' tidak ditemukan di API.")

    query_normalized = city_query.casefold().replace("kota ", "").replace("kabupaten ", "").replace("kab. ", "").strip()

    def location_name(location):
        if not isinstance(location, dict):
            return ""
        return str(location.get("nama") or location.get("name") or location.get("wilayah") or "")

    exact_matches = [
        location for location in locations
        if location_name(location).casefold().replace("kota ", "").replace("kabupaten ", "").replace("kab. ", "").strip() == query_normalized
    ]
    matching_locations = exact_matches or [
        location for location in locations
        if query_normalized in location_name(location).casefold()
    ]
    selected_location = (matching_locations or locations)[0]
    if not isinstance(selected_location, dict):
        raise RuntimeError(f"Format wilayah untuk '{city_query}' tidak valid.")
    location_code = selected_location.get("kode") or selected_location.get("code")
    if not location_code:
        raise RuntimeError(f"Kode wilayah untuk '{city_query}' tidak tersedia.")
    return location_code


def extract_timings(schedule_data) -> dict:
    if isinstance(schedule_data, dict):
        schedule = (
            schedule_data.get("waktu") or
            schedule_data.get("jadwal") or
            schedule_data.get("timings")
        )
    else:
        schedule = None
    if not isinstance(schedule, dict):
        raise RuntimeError("Data jadwal sholat tidak ditemukan dalam respons API.")

    time_fields = {
        "Fajr": ("fajr", "subuh"),
        "Dhuhr": ("dzuhur", "zuhur", "dhuhr"),
        "Asr": ("asr", "ashar"),
        "Maghrib": ("maghrib",),
        "Isha": ("isha", "isya")
    }
    timings = {}
    for prayer_name, candidates in time_fields.items():
        value = next((schedule[key] for key in candidates if schedule.get(key)), None)
        if not isinstance(value, str):
            raise RuntimeError(f"Waktu {prayer_name} tidak tersedia dalam respons API.")
        timings[prayer_name] = value
    normalized = {str(k).lower().replace("_", "").replace(" ", ""): v for k, v in schedule.items()}
    for key_name, candidates in OPTIONAL_TIME_FIELDS.items():
        value = next((normalized[c] for c in candidates
                      if isinstance(normalized.get(c), str) and normalized.get(c).strip()), None)
        if value:
            timings[key_name] = value
    return timings


def worker_fetch_schedule(city_query: str, date_obj: datetime.date, signals: ApiSignals):
    try:
        api_key = get_api_key()
        if not api_key:
            raise RuntimeError(
                f"API key belum diatur. Buat key di {API_BASE_URL} lalu atur environment variable {API_KEY_ENV_VAR}."
            )

        location_code = resolve_location_code(city_query, api_key)

        schedule_data = api_get_json(
            f"/v1/sholat/{urllib.parse.quote(str(location_code), safe='.')}",
            params={"tanggal": date_obj.isoformat()},
            api_key=api_key
        )
        timings = extract_timings(schedule_data)

        signals.schedule_ready.emit({
            "date_key": date_obj.strftime("%Y-%m-%d"),
            "city_query": city_query,
            "data": {"timings": timings}
        })
    except Exception as e:
        signals.schedule_error.emit(date_obj.strftime("%Y-%m-%d"), city_query, str(e))


def worker_fetch_calendar(date_obj: datetime.date, signals: ApiSignals):
    try:
        calendar_data = api_get_json(
            "/v1/kalender/konversi",
            params={"tanggal": date_obj.isoformat()}
        )
        hijri = calendar_data.get("hijri") if isinstance(calendar_data, dict) else None
        if not isinstance(hijri, dict):
            raise RuntimeError("Data kalender Hijriah tidak ditemukan dalam respons API.")
        signals.calendar_ready.emit({
            "date_key": date_obj.isoformat(),
            "hijri": hijri
        })
    except Exception as e:
        signals.calendar_error.emit(str(e))


class OfflinePackSignals(QObject):
    progress = pyqtSignal(str)
    item = pyqtSignal(str, str, object)   # jenis ("schedule"/"calendar"), tanggal, payload
    finished_pack = pyqtSignal(bool, str)


def load_json_file(path):
    try:
        if os.path.exists(path):
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
                return data if isinstance(data, dict) else {}
    except Exception:
        pass
    return {}


def save_json_file(path, data):
    try:
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(data, f)
        os.replace(tmp, path)
    except Exception:
        pass


def audio_local_path(url):
    name = os.path.basename(urllib.parse.urlparse(url).path)
    return os.path.join(AUDIO_DIR, name) if name else None


def audio_qurl(url):
    """Pakai file lokal bila sudah diunduh, jika tidak pakai URL CDN."""
    local = audio_local_path(url)
    if local and os.path.isfile(local):
        return QUrl.fromLocalFile(local)
    return QUrl(url)


def download_adzan_files(signals):
    done = 0
    for info in ADZAN_ALADHAN_CDN.values():
        url = info.get("url", "NONE")
        if url == "NONE":
            continue
        local = audio_local_path(url)
        if os.path.isfile(local) and os.path.getsize(local) > 0:
            done += 1
            continue
        try:
            signals.progress.emit(f"Mengunduh audio adzan: {os.path.basename(local)}")
            req = urllib.request.Request(url, headers={"User-Agent": "AwwalWaqt/1.0"})
            with urllib.request.urlopen(req, timeout=30) as resp:
                data = resp.read()
            if data:
                tmp = local + ".part"
                with open(tmp, "wb") as f:
                    f.write(data)
                os.replace(tmp, local)
                done += 1
        except Exception as e:
            signals.progress.emit(f"Gagal mengunduh audio: {e}")
    return done


def worker_build_offline_pack(city_query, days, have_schedule, have_calendar, stop, signals):
    """Mengunduh jadwal & kalender untuk beberapa hari ke depan, plus audio adzan, lalu disimpan lokal."""
    try:
        api_key = get_api_key()
        if not api_key:
            raise RuntimeError("API key belum diatur.")
        code = resolve_location_code(city_query, api_key)
        today = datetime.date.today()
        dates = [today + datetime.timedelta(days=i) for i in range(days)]
        todo_sched = [d for d in dates if d.isoformat() not in have_schedule]
        todo_cal = [d for d in dates if d.isoformat() not in have_calendar]
        total = len(todo_sched) + len(todo_cal)
        signals.progress.emit(f"Mengunduh {total} data offline...")

        failures_in_row = 0
        saved = 0
        last_err = None
        for kind, todo in (("schedule", todo_sched), ("calendar", todo_cal)):
            for d in todo:
                if stop["flag"] or failures_in_row >= 5:
                    break
                try:
                    if kind == "schedule":
                        data = api_get_json(
                            f"/v1/sholat/{urllib.parse.quote(str(code), safe='.')}",
                            params={"tanggal": d.isoformat()}, api_key=api_key)
                        timings = extract_timings(data)
                        payload = {"date_key": d.isoformat(), "city_query": city_query,
                                   "data": {"timings": timings}}
                    else:
                        data = api_get_json("/v1/kalender/konversi", params={"tanggal": d.isoformat()})
                        hijri = data.get("hijri") if isinstance(data, dict) else None
                        if not isinstance(hijri, dict):
                            raise RuntimeError("Data kalender Hijriah tidak valid.")
                        payload = hijri
                    signals.item.emit(kind, d.isoformat(), payload)
                    failures_in_row = 0
                    saved += 1
                except Exception as e_item:
                    failures_in_row += 1
                    last_err = e_item
                time.sleep(0.35)
            if stop["flag"] or failures_in_row >= 5:
                break

        audio_ok = download_adzan_files(signals)
        if stop["flag"]:
            signals.finished_pack.emit(False, "Unduhan offline dihentikan.")
        elif failures_in_row >= 5 and isinstance(last_err, urllib.error.URLError):
            signals.finished_pack.emit(False, f"{OFFLINE_MSG}. Akan dicoba lagi otomatis ({saved} data tersimpan).")
        elif failures_in_row >= 5:
            signals.finished_pack.emit(False, f"Tertunda ({saved} data tersimpan). API tidak merespons, akan dicoba lagi nanti.")
        else:
            signals.finished_pack.emit(True, f"Data offline siap: {saved} data baru, audio {audio_ok} file.")
    except urllib.error.URLError:
        signals.finished_pack.emit(False, f"{OFFLINE_MSG}. Akan dicoba lagi otomatis.")
    except Exception as e:
        signals.finished_pack.emit(False, f"Gagal mengunduh data offline: {e}")


# ==========================================
# TES KONEKSI API (DARI PENGATURAN)
# ==========================================
class ConnTestSignals(QObject):
    result = pyqtSignal(bool, str)


def worker_test_connection(api_key, base_url, city_query, signals):
    try:
        if not api_key:
            raise RuntimeError("API key belum diisi.")
        if not base_url:
            raise RuntimeError("URL API belum diisi.")
        started = time.perf_counter()
        data = api_get_json(
            "/v1/sholat/wilayah/search",
            params={"q": city_query},
            api_key=api_key,
            base_url=base_url
        )
        elapsed_ms = (time.perf_counter() - started) * 1000
        if data:
            signals.result.emit(True, f"Koneksi berhasil ({elapsed_ms:.0f} ms). API key valid dan wilayah '{city_query}' ditemukan.")
        else:
            signals.result.emit(True, f"Koneksi berhasil ({elapsed_ms:.0f} ms), tetapi wilayah '{city_query}' tidak ditemukan.")
    except urllib.error.URLError as e:
        signals.result.emit(False, f"Tidak dapat terhubung ke server API: {e.reason}")
    except Exception as e:
        signals.result.emit(False, f"Gagal: {e}\nURL: {base_url}")


# ==========================================
# DETEKSI LOKASI OTOMATIS (WINDOWS LOCATION)
# ==========================================
LOCATION_CONSENT_KEY = r"Software\Microsoft\Windows\CurrentVersion\CapabilityAccessManager\ConsentStore\location"

# Meminta izin lokasi ke Windows lalu membaca koordinat.
# Output selalu satu baris JSON agar mudah di-parse dari Python.
LOCATION_PS_SCRIPT = r"""
$ErrorActionPreference = 'Stop'
try {
    Add-Type -AssemblyName System.Runtime.WindowsRuntime
    $null = [Windows.Devices.Geolocation.Geolocator, Windows.Devices.Geolocation, ContentType = WindowsRuntime]
    $asTaskGeneric = ([System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object {
        $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and
        $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1'
    })[0]
    function Await-WinRT($WinRtTask, $ResultType) {
        $asTask = $asTaskGeneric.MakeGenericMethod($ResultType)
        $netTask = $asTask.Invoke($null, @($WinRtTask))
        $null = $netTask.Wait(-1)
        return $netTask.Result
    }
    $access = Await-WinRT ([Windows.Devices.Geolocation.Geolocator]::RequestAccessAsync()) ([Windows.Devices.Geolocation.GeolocationAccessStatus])
    if ($access -ne [Windows.Devices.Geolocation.GeolocationAccessStatus]::Allowed) {
        @{ ok = $false; status = [string]$access } | ConvertTo-Json -Compress
        exit 0
    }
    $geolocator = New-Object Windows.Devices.Geolocation.Geolocator
    $pos = Await-WinRT ($geolocator.GetGeopositionAsync()) ([Windows.Devices.Geolocation.Geoposition])
    $c = $pos.Coordinate
    @{ ok = $true; lat = $c.Point.Position.Latitude; lon = $c.Point.Position.Longitude; accuracy = $c.Accuracy } | ConvertTo-Json -Compress
} catch {
    @{ ok = $false; error = $_.Exception.Message } | ConvertTo-Json -Compress
}
"""


class LocationSignals(QObject):
    location_ready = pyqtSignal(float, float, float)  # lat, lon, akurasi (meter)
    location_error = pyqtSignal(str, str)             # kode ("denied" / "error"), pesan


def windows_location_denied_by_registry() -> bool:
    """Cek cepat di registry: apakah izin lokasi untuk pengguna/aplikasi desktop ditolak."""
    for sub in ("", "\\NonPackaged"):
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, LOCATION_CONSENT_KEY + sub, 0, winreg.KEY_READ) as key:
                value, _ = winreg.QueryValueEx(key, "Value")
                if str(value).lower() == "deny":
                    return True
        except OSError:
            continue
    return False


def worker_detect_location(signals: LocationSignals):
    try:
        if windows_location_denied_by_registry():
            signals.location_error.emit("denied", "Akses lokasi untuk aplikasi desktop dinonaktifkan di Windows.")
            return

        encoded = base64.b64encode(LOCATION_PS_SCRIPT.encode("utf-16-le")).decode("ascii")
        proc = subprocess.run(
            ["powershell", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-EncodedCommand", encoded],
            capture_output=True, text=True, timeout=30,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)
        )
        json_lines = [line.strip() for line in (proc.stdout or "").splitlines() if line.strip().startswith("{")]
        if not json_lines:
            raise RuntimeError("Layanan lokasi Windows tidak memberikan respons.")
        result = json.loads(json_lines[-1])

        if not result.get("ok"):
            status = str(result.get("status") or "")
            if status:  # Denied / Unspecified dari API lokasi Windows
                signals.location_error.emit("denied", f"Status izin lokasi Windows: {status}.")
            else:
                signals.location_error.emit("error", str(result.get("error") or "Gagal membaca lokasi dari Windows."))
            return

        signals.location_ready.emit(float(result["lat"]), float(result["lon"]), float(result.get("accuracy") or 0))
    except subprocess.TimeoutExpired:
        signals.location_error.emit("error", "Waktu habis saat mengambil lokasi.")
    except Exception as e:
        signals.location_error.emit("error", str(e))


def haversine_km(lat1, lon1, lat2, lon2) -> float:
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = p2 - p1
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def find_nearest_city(lat, lon):
    """Mengembalikan (label, api_query, jarak_km) untuk kota terdekat dari daftar KOTA_INDONESIA."""
    best = None
    for label, api_city in KOTA_INDONESIA:
        coords = CITY_COORDS.get(api_city)
        if not coords:
            continue
        dist = haversine_km(lat, lon, coords[0], coords[1])
        if best is None or dist < best[2]:
            best = (label, api_city, dist)
    return best


# ==========================================
# NOTIFIKASI PENGINGAT TENGAH LAYAR (5 DETIK)
# ==========================================
class PreAdzanToast(QWidget):
    def __init__(self, prayer_name: str, minutes_before: int, prayer_time_str: str, duration_seconds: int = 5):
        super().__init__()
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint |
            Qt.WindowType.WindowStaysOnTopHint |
            Qt.WindowType.Tool |
            Qt.WindowType.WindowDoesNotAcceptFocus
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.setFixedSize(440, 130)

        screen = QApplication.primaryScreen().availableGeometry()
        x = screen.x() + (screen.width() - self.width()) // 2
        y = screen.y() + (screen.height() - self.height()) // 2
        self.move(x, y)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(10, 10, 10, 10)

        card = QFrame()
        card.setStyleSheet("""
            QFrame {
                background-color: rgba(15, 23, 42, 246);
                border: 1px solid rgba(251, 191, 36, 0.55);
                border-radius: 20px;
            }
        """)
        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(25)
        shadow.setColor(QColor(0, 0, 0, 180))
        card.setGraphicsEffect(shadow)

        lay = QVBoxLayout(card)
        lay.setContentsMargins(20, 14, 20, 14)
        lay.setSpacing(4)
        lay.setAlignment(Qt.AlignmentFlag.AlignCenter)

        lbl_top = QLabel(f"⏳ PENGINGAT SHOLAT  •  {minutes_before} MENIT LAGI")
        lbl_top.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lbl_top.setStyleSheet(f"color: #FBBF24; font-family: 'Segoe UI'; font-size: {fs(11)}px; font-weight: bold; letter-spacing: 1px; border: none; background: transparent;")

        lbl_main = QLabel(f"Menuju Sholat {prayer_name} ({prayer_time_str})")
        lbl_main.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lbl_main.setStyleSheet(f"color: #FFFFFF; font-family: 'Segoe UI'; font-size: {fs(16)}px; font-weight: 800; border: none; background: transparent;")

        lbl_sub = QLabel("Bersiaplah mengambil wudhu dan menghentikan pekerjaan sejenak.")
        lbl_sub.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lbl_sub.setStyleSheet(f"color: #94A3B8; font-family: 'Segoe UI'; font-size: {fs(11)}px; border: none; background: transparent;")

        lay.addWidget(lbl_top)
        lay.addWidget(lbl_main)
        lay.addWidget(lbl_sub)
        outer.addWidget(card)

        QTimer.singleShot(max(2, int(duration_seconds)) * 1000, self.safe_close)
        self.show()

    def safe_close(self):
        self.hide()
        self.deleteLater()


# ==========================================
# KOMPONEN LINGKARAN PROGRESS ANTI-ALIASED
# ==========================================
class CircularCountdown(QWidget):
    BASE_SIZE = 184

    def __init__(self, parent=None, size=184, show_info=True, count_scale=1.0):
        super().__init__(parent)
        self.show_info = show_info
        self.count_scale = count_scale
        self.scale = size / self.BASE_SIZE
        self.setFixedSize(size, size)
        self.progress = 1.0
        self.prayer_name = "DZUHUR"
        self.label_text = None
        self.countdown_str = "00:00:00"
        self.now_str = "00:00:00"
        self.accent_color = QColor("#10B981")

    def update_state(self, progress, prayer_name, countdown_str, now_str, color_hex, label_text=None):
        self.progress = max(0.0, min(1.0, progress))
        self.prayer_name = prayer_name.upper()
        self.label_text = label_text
        self.countdown_str = countdown_str
        self.now_str = now_str
        self.accent_color = QColor(color_hex)
        self.update()

    def paintEvent(self, event):
        s = self.scale
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        margin = 15 * s
        rect = QRectF(margin, margin, self.width() - 2 * margin, self.height() - 2 * margin)

        bg_pen = QPen(QColor(255, 255, 255, 22), 10 * s, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap)
        painter.setPen(bg_pen)
        painter.drawEllipse(rect)

        glow_color = QColor(self.accent_color)
        glow_color.setAlpha(45)
        glow_pen = QPen(glow_color, 17 * s, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap)
        painter.setPen(glow_pen)
        span_angle = int(-self.progress * 360 * 16)
        painter.drawArc(rect, 90 * 16, span_angle)

        fg_pen = QPen(self.accent_color, 10 * s, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap)
        painter.setPen(fg_pen)
        painter.drawArc(rect, 90 * 16, span_angle)

        label_font = QFont("Segoe UI")
        label_font.setPointSizeF(8 * s)
        label_font.setWeight(QFont.Weight.Bold)
        painter.setPen(QColor("#94A3B8"))
        painter.setFont(label_font)
        if self.show_info:
            caption = self.label_text or f"WAKTU {self.prayer_name}"
            painter.drawText(QRectF(0, 44 * s, self.width(), 20 * s), Qt.AlignmentFlag.AlignCenter, caption)

        count_font = QFont("Consolas")
        count_font.setPointSizeF(17 * s * self.count_scale)
        count_font.setWeight(QFont.Weight.Bold)
        painter.setPen(QColor("#F8FAFC"))
        painter.setFont(count_font)
        painter.drawText(QRectF(0, 66 * s, self.width(), 32 * s), Qt.AlignmentFlag.AlignCenter, self.countdown_str)

        now_font = QFont("Segoe UI")
        now_font.setPointSizeF(8 * s)
        now_font.setWeight(QFont.Weight.DemiBold)
        painter.setPen(self.accent_color)
        painter.setFont(now_font)
        if self.show_info:
            painter.drawText(QRectF(0, 104 * s, self.width(), 20 * s), Qt.AlignmentFlag.AlignCenter, f"Pukul {self.now_str}")


# ==========================================
# LAYAR BLOKIR FULL MONITOR + KEYBOARD HOOK
# ==========================================
class FullscreenLockdown(QWidget):
    def __init__(self, prayer_name, sub_title, duration_minutes, adzan_url, muadzin_name, dalil_item, on_finish, arabic_font="Traditional Arabic"):
        super().__init__()
        self.prayer_name = prayer_name
        self.arabic_font = arabic_font or "Traditional Arabic"
        self.sub_title = sub_title
        self.total_seconds = max(1, int(duration_minutes * 60))
        self.remaining_seconds = self.total_seconds
        self.dalil = dalil_item
        self.on_finish = on_finish
        self.is_closing = False
        self.player = None
        self.audio_output = None

        self.kb_blocker = WindowsKeyboardBlocker()
        self.kb_blocker.start()

        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint |
            Qt.WindowType.WindowStaysOnTopHint |
            Qt.WindowType.BypassWindowManagerHint |
            Qt.WindowType.Tool
        )

        full_screen_rect = QApplication.primaryScreen().geometry()
        self.setGeometry(full_screen_rect)

        self.setup_ui(adzan_url, muadzin_name)
        self.setup_audio(adzan_url)

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.tick)
        self.timer.start(1000)

        self.guard_timer = QTimer(self)
        self.guard_timer.timeout.connect(self.enforce_lock)
        self.guard_timer.start(150)

        self.showFullScreen()
        self.setGeometry(full_screen_rect)
        self.activateWindow()
        self.raise_()
        self.grabKeyboard()
        self.grabMouse()

    def setup_audio(self, adzan_url):
        if adzan_url and adzan_url != "NONE":
            self.player = QMediaPlayer(self)
            self.audio_output = QAudioOutput(self)
            self.audio_output.setVolume(0.85)
            self.player.setAudioOutput(self.audio_output)
            self.player.setSource(audio_qurl(adzan_url))
            self.player.play()

    def cleanup_audio_safely(self):
        if self.player is not None:
            try:
                self.player.blockSignals(True)
                self.player.pause()
                self.player.setSource(QUrl())
                self.player.deleteLater()
            except Exception:
                pass
            self.player = None
        if self.audio_output is not None:
            try:
                self.audio_output.deleteLater()
            except Exception:
                pass
            self.audio_output = None

    def setup_ui(self, adzan_url, muadzin_name):
        screen_rect = QApplication.primaryScreen().availableGeometry()
        card_width = max(320, min(1000, screen_rect.width() - 60))

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)

        card = QFrame()
        card.setObjectName("lockCard")
        card.setFixedWidth(card_width)
        card.setStyleSheet(
            "QFrame#lockCard { background-color: rgba(15, 23, 42, 244);"
            " border: 1px solid rgba(255, 255, 255, 36); border-radius: 30px; }"
            "QFrame#dalilPanel { background-color: rgba(30, 41, 59, 200);"
            " border: 1px solid rgba(56, 189, 248, 64); border-radius: 20px; }"
            "QLabel { background: transparent; border: none; }"
        )
        cl = QVBoxLayout(card)
        cl.setContentsMargins(44, 34, 44, 30)
        cl.setSpacing(10)

        title = QLabel(f"Waktunya Shalat {self.prayer_name}")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet(f"color: #FFFFFF; font-family: 'Segoe UI'; font-size: {fs(40)}px; font-weight: 800;")
        cl.addWidget(title)

        if self.sub_title:
            lbl_sub = QLabel(self.sub_title)
            lbl_sub.setWordWrap(True)
            lbl_sub.setAlignment(Qt.AlignmentFlag.AlignCenter)
            lbl_sub.setStyleSheet(f"color: #94A3B8; font-family: 'Segoe UI'; font-size: {fs(15)}px; font-weight: 500;")
            cl.addWidget(lbl_sub)

        cl.addSpacing(8)
        self.lock_circle = CircularCountdown(size=240, show_info=False, count_scale=1.75)
        cl.addWidget(self.lock_circle, alignment=Qt.AlignmentFlag.AlignCenter)
        cl.addSpacing(10)
        self.update_timer_text()

        panel = QFrame()
        panel.setObjectName("dalilPanel")
        pl = QVBoxLayout(panel)
        pl.setContentsMargins(36, 24, 36, 26)
        pl.setSpacing(10)

        lbl_kat = QLabel(f"📖 {self.dalil['kategori']}")
        lbl_kat.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lbl_kat.setStyleSheet(f"color: #38BDF8; font-family: 'Segoe UI'; font-size: {fs(13)}px; font-weight: bold; letter-spacing: 1.5px;")
        pl.addWidget(lbl_kat)

        lbl_arab = QLabel(self.dalil["arab"])
        lbl_arab.setWordWrap(True)
        lbl_arab.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lbl_arab.setStyleSheet(f"color: #F8FAFC; font-family: '{self.arabic_font}', 'Segoe UI'; font-size: {fs(30)}px; padding: 6px 0px;")
        pl.addWidget(lbl_arab)

        lbl_arti = QLabel(self.dalil["arti"])
        lbl_arti.setWordWrap(True)
        lbl_arti.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lbl_arti.setStyleSheet(f"color: #E2E8F0; font-family: 'Segoe UI'; font-size: {fs(16)}px; font-style: italic;")
        pl.addWidget(lbl_arti)

        lbl_sumber = QLabel(f"— {self.dalil['sumber']} —")
        lbl_sumber.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lbl_sumber.setStyleSheet(f"color: #34D399; font-family: 'Segoe UI'; font-size: {fs(14)}px; font-weight: bold;")
        pl.addWidget(lbl_sumber)
        cl.addWidget(panel)

        footer_text = f"🔊 Mu'adzin: {muadzin_name}" if (adzan_url and adzan_url != "NONE") else "🔇 Mode Hening (Tanpa Suara Adzan)"
        footer = QLabel(footer_text)
        footer.setAlignment(Qt.AlignmentFlag.AlignCenter)
        footer.setStyleSheet(f"color: #94A3B8; font-family: 'Segoe UI'; font-size: {fs(13)}px; font-weight: 600; margin-top: 6px;")
        cl.addWidget(footer)

        # Tinggi card dihitung dari isi sebenarnya, bukan dipaksa mengikuti viewport,
        # sehingga label tidak pernah terpotong.
        needed = max(cl.totalHeightForWidth(card_width), cl.sizeHint().height())
        card.setFixedHeight(needed)

        scroll_area = QScrollArea()
        scroll_area.setFrameShape(QFrame.Shape.NoFrame)
        scroll_area.setWidgetResizable(False)
        scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll_area.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        scroll_area.setFixedWidth(card_width + 4)
        view_h = min(needed + 4, screen_rect.height() - 40)
        scroll_area.setMinimumHeight(view_h)
        scroll_area.setMaximumHeight(view_h)
        scroll_area.setStyleSheet(
            "QScrollArea { background: transparent; border: none; }"
            "QScrollBar:vertical { background: transparent; width: 8px; margin: 4px 0; }"
            "QScrollBar::handle:vertical { background: #334155; border-radius: 4px; min-height: 40px; }"
            "QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }"
            "QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical { background: transparent; }"
        )
        scroll_area.viewport().setStyleSheet("background: transparent;")
        scroll_area.setWidget(card)

        outer.addStretch(1)
        outer.addWidget(scroll_area, alignment=Qt.AlignmentFlag.AlignCenter)
        outer.addStretch(1)

    def paintEvent(self, event):
        painter = QPainter(self)
        grad = QLinearGradient(0, 0, self.width(), self.height())
        grad.setColorAt(0.0, QColor("#020617"))
        grad.setColorAt(0.5, QColor("#0F172A"))
        grad.setColorAt(1.0, QColor("#064E3B"))
        painter.fillRect(self.rect(), grad)

    def update_timer_text(self):
        remaining = max(0, self.remaining_seconds)
        mins, secs = divmod(remaining, 60)
        ratio = remaining / self.total_seconds
        if ratio > 0.5:
            color = "#10B981"
        elif ratio > 0.25:
            color = "#F59E0B"
        else:
            color = "#EF4444"
        self.lock_circle.update_state(
            progress=ratio,
            prayer_name=self.prayer_name,
            countdown_str=f"{mins:02d}:{secs:02d}",
            now_str=datetime.datetime.now().strftime("%H:%M:%S"),
            color_hex=color
        )

    def enforce_lock(self):
        if self.is_closing:
            return
        full_rect = QApplication.primaryScreen().geometry()
        if self.geometry() != full_rect:
            self.setGeometry(full_rect)
        self.raise_()
        self.activateWindow()

    def tick(self):
        if self.is_closing:
            return
        self.remaining_seconds -= 1
        if self.remaining_seconds <= 0:
            self.finish_and_unlock()
            return
        self.update_timer_text()

    def finish_and_unlock(self):
        if self.is_closing:
            return
        self.is_closing = True
        self.timer.stop()
        self.guard_timer.stop()

        self.kb_blocker.stop()
        try:
            self.releaseKeyboard()
            self.releaseMouse()
        except Exception:
            pass

        self.hide()
        self.cleanup_audio_safely()
        QTimer.singleShot(50, self._finalize_close)

    def _finalize_close(self):
        self.on_finish()
        self.deleteLater()

    def closeEvent(self, event):
        if not self.is_closing and self.remaining_seconds > 0:
            event.ignore()
        else:
            self.kb_blocker.stop()
            event.accept()

    def keyPressEvent(self, event):
        event.ignore()

    def keyReleaseEvent(self, event):
        event.ignore()


# ==========================================
# DIALOG PENGATURAN MODERN (DROPDOWN KOTA)
# ==========================================
def prune_old_keys(cache, keep_days_back=30):
    """Menghapus data tanggal lama agar file cache tidak membesar terus."""
    cutoff = (datetime.date.today() - datetime.timedelta(days=keep_days_back)).isoformat()
    return {k: v for k, v in cache.items() if str(k) >= cutoff}


def offline_summary(city_query):
    sched = {d: p for d, p in load_json_file(CACHE_FILE).items() if p.get("city_query") == city_query}
    cal = load_json_file(CALENDAR_CACHE_FILE)
    total_audio = sum(1 for info in ADZAN_ALADHAN_CDN.values() if info.get("url", "NONE") != "NONE")
    last = max(sched.keys()) if sched else "-"
    have_audio = total_audio - sum(
        1 for info in ADZAN_ALADHAN_CDN.values()
        if info.get("url", "NONE") != "NONE" and not (
            audio_local_path(info["url"]) and os.path.isfile(audio_local_path(info["url"])))
    )
    return (f"Jadwal tersimpan: {len(sched)} hari (sampai {last}) · Kalender: {len(cal)} hari · "
            f"Audio: {have_audio}/{total_audio} file")


class SpinnerWidget(QWidget):
    """Indikator putar kecil untuk proses yang sedang berjalan."""

    def __init__(self, size=16, parent=None):
        super().__init__(parent)
        self._size = size
        self._angle = 0
        self.setFixedSize(size, size)
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._tick)
        self.hide()

    def start(self):
        self._angle = 0
        self.show()
        self._timer.start(30)

    def stop(self):
        self._timer.stop()
        self.hide()

    def _tick(self):
        self._angle = (self._angle + 12) % 360
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect = QRectF(2.5, 2.5, self._size - 5, self._size - 5)
        painter.setPen(QPen(QColor(255, 255, 255, 40), 2.5))
        painter.drawEllipse(rect)
        painter.setPen(QPen(QColor("#34D399"), 2.5, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        painter.drawArc(rect, self._angle * 16, 100 * 16)
        painter.end()


def _white_label(text):
    lbl = QLabel(text)
    lbl.setStyleSheet("color: #FFFFFF;")
    return lbl


class TrackDialog(QDialog):
    MONTHS = ["Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli",
              "Agustus", "September", "Oktober", "November", "Desember"]

    def __init__(self, main, parent=None):
        super().__init__(parent or main)
        self.main = main
        self.setWindowTitle("Track Sholat")
        self.setFixedWidth(560)
        self.setMinimumHeight(600)
        self.setStyleSheet("""
            QDialog { background-color: #0F172A; }
            QLabel { color: #E2E8F0; font-family: 'Segoe UI'; background: transparent; }
            QTabWidget::pane { border: 1px solid #1E293B; border-radius: 10px; background: #111C33; top: -1px; }
            QTabBar::tab { background: #1E293B; color: #94A3B8; padding: 8px 20px; margin-right: 4px;
                           border-top-left-radius: 8px; border-top-right-radius: 8px; font-weight: bold; }
            QTabBar::tab:selected { background: #10B981; color: #020617; }
            QFrame#trackRow { background-color: #111C33; border: 1px solid #1E293B; border-radius: 12px; }
            QPushButton { background-color: #1E293B; color: #E2E8F0; border: 1px solid #334155;
                          border-radius: 8px; padding: 6px 4px; font-weight: bold; font-size: 11px; }
            QPushButton:hover { background-color: #334155; }
            QPushButton:checked { background-color: #10B981; color: #020617; border-color: #10B981; }
            QPushButton#tidak:checked { background-color: #EF4444; color: #FFFFFF; border-color: #EF4444; }
            QPushButton:disabled { color: #475569; background-color: #162033; border-color: #1E293B; }
            QCheckBox { color: #CBD5E1; spacing: 6px; }
            QCheckBox:disabled { color: #475569; }
        """)
        self.selected_date = datetime.date.today()

        root = QVBoxLayout(self)
        root.setContentsMargins(18, 16, 18, 16)
        self.tabs = QTabWidget()
        self.tab_day = QWidget()
        self.tab_stats = QWidget()
        self.tabs.addTab(self.tab_day, "Harian")
        self.tabs.addTab(self.tab_stats, "Statistik")
        root.addWidget(self.tabs)

        self.build_day_tab()
        self.stats_lay = QVBoxLayout(self.tab_stats)
        self.stats_lay.setContentsMargins(16, 14, 16, 14)
        self.stats_lay.setSpacing(10)
        self.tabs.currentChanged.connect(lambda i: self.refresh_stats() if i == 1 else None)

        self.refresh_day()

    # ----- tab harian -----
    def build_day_tab(self):
        lay = QVBoxLayout(self.tab_day)
        lay.setContentsMargins(14, 14, 14, 14)
        lay.setSpacing(10)

        nav = QHBoxLayout()
        self.btn_prev = QPushButton("◀")
        self.btn_next = QPushButton("▶")
        self.btn_today = QPushButton("Hari ini")
        self.lbl_date = QLabel()
        self.lbl_date.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_date.setStyleSheet("font-size: 14px; font-weight: bold; color: #FFFFFF;")
        self.btn_prev.clicked.connect(lambda: self.shift_day(-1))
        self.btn_next.clicked.connect(lambda: self.shift_day(1))
        self.btn_today.clicked.connect(self.go_today)
        nav.addWidget(self.btn_prev)
        nav.addWidget(self.lbl_date, 1)
        nav.addWidget(self.btn_next)
        nav.addWidget(self.btn_today)
        lay.addLayout(nav)

        self.lbl_empty = QLabel("")
        self.lbl_empty.setWordWrap(True)
        self.lbl_empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_empty.setStyleSheet("color: #94A3B8; font-size: 12px;")
        lay.addWidget(self.lbl_empty)

        # Daftar sholat di dalam scroll area agar setiap baris punya tinggi aslinya
        self.day_container = QWidget()
        self.day_container.setObjectName("dayContainer")
        self.day_box = QVBoxLayout(self.day_container)
        self.day_box.setContentsMargins(0, 0, 0, 0)
        self.day_box.setSpacing(10)
        self.day_box.addStretch()
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setStyleSheet("QScrollArea { background: transparent; border: none; }"
                             "QWidget#dayContainer { background: transparent; }"
                             "QScrollBar:vertical { background: transparent; width: 8px; margin: 4px 0; }"
                             "QScrollBar::handle:vertical { background: #334155; border-radius: 4px; min-height: 40px; }"
                             "QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }"
                             "QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical { background: transparent; }")
        scroll.viewport().setStyleSheet("background: transparent;")
        scroll.setWidget(self.day_container)
        lay.addWidget(scroll, 1)

        hint = QLabel("Pilih bagian waktu saat sholat dikerjakan. Sholat yang belum masuk waktunya belum bisa dicatat. "
                      "Klik bagian yang sama lagi untuk membatalkan catatan.")
        hint.setWordWrap(True)
        hint.setStyleSheet("color: #64748B; font-size: 11px;")
        lay.addWidget(hint)

    def shift_day(self, delta):
        target = self.selected_date + datetime.timedelta(days=delta)
        self.selected_date = min(target, datetime.date.today())
        self.refresh_day()

    def go_today(self):
        self.selected_date = datetime.date.today()
        self.refresh_day()

    def date_label(self, d):
        return f"{d.day} {self.MONTHS[d.month - 1]} {d.year}"

    def refresh_day(self):
        while self.day_box.count() > 1:
            item = self.day_box.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        today = datetime.date.today()
        self.btn_next.setEnabled(self.selected_date < today)
        self.btn_today.setEnabled(self.selected_date != today)
        self.lbl_date.setText(("Hari ini, " if self.selected_date == today else "") + self.date_label(self.selected_date))

        date_key = self.selected_date.isoformat()
        windows = {w["name"]: w for w in self.main.prayer_windows_for(self.selected_date)}
        self.lbl_empty.setText("" if windows else
                               "Jadwal untuk tanggal ini belum tersedia. Buka aplikasi saat online agar jadwal terunduh.")
        if not windows:
            return
        track_day = load_track().get(date_key, {})
        now = datetime.datetime.now()
        for name in PRAYER_ORDER:
            w = windows.get(name)
            if w:
                self.day_box.insertWidget(self.day_box.count() - 1,
                                          self.make_row(date_key, w, track_day.get(name), now, today))

    def make_row(self, date_key, w, entry, now, today):
        frame = QFrame()
        frame.setObjectName("trackRow")
        lay = QVBoxLayout(frame)
        lay.setContentsMargins(14, 10, 14, 12)
        lay.setSpacing(8)

        head = QHBoxLayout()
        title = QLabel(w["name"])
        title.setStyleSheet("font-size: 15px; font-weight: bold; color: #FFFFFF;")
        rng = f"{w['start']:%H:%M} – {w['end']:%H:%M}" + ("  (perkiraan)" if w["approx"] else "")
        lbl_rng = QLabel(rng)
        lbl_rng.setStyleSheet("color: #94A3B8; font-size: 11px;")
        head.addWidget(title)
        head.addStretch()
        head.addWidget(lbl_rng)
        lay.addLayout(head)

        locked = self.selected_date > today or (self.selected_date == today and w["start"] > now)
        cur_part = entry.get("part") if entry and entry.get("status") == "dikerjakan" else None
        is_tidak = bool(entry and entry.get("status") == "tidak")

        row = QHBoxLayout()
        row.setSpacing(6)
        group = QButtonGroup(frame)
        group.setExclusive(True)
        for part, ps, pe in w["parts"]:
            b = QPushButton(f"{part}\n{ps:%H:%M}–{pe:%H:%M}")
            b.setCheckable(True)
            b.setChecked(cur_part == part)
            b.setEnabled(not locked)
            b.setMinimumHeight(44)
            b.clicked.connect(lambda _=False, p=part: self.on_part(date_key, w["name"], p))
            group.addButton(b)
            row.addWidget(b)
        bt = QPushButton("Tidak\ndikerjakan")
        bt.setObjectName("tidak")
        bt.setCheckable(True)
        bt.setChecked(is_tidak)
        bt.setEnabled(not locked)
        bt.setMinimumHeight(44)
        bt.clicked.connect(lambda: self.on_tidak(date_key, w["name"]))
        group.addButton(bt)
        row.addWidget(bt)
        lay.addLayout(row)

        chk = QCheckBox("Qadha (dikerjakan di luar waktunya)")
        chk.setChecked(bool(entry and entry.get("qadha")))
        chk.setEnabled(cur_part is not None and not locked)
        chk.toggled.connect(lambda on, d=date_key, n=w["name"]: self.on_qadha(d, n, on))
        lay.addWidget(chk)
        return frame

    def on_part(self, date_key, name, part):
        track = load_track()
        day = track.setdefault(date_key, {})
        entry = day.get(name)
        if entry and entry.get("status") == "dikerjakan" and entry.get("part") == part:
            day.pop(name, None)
        else:
            qadha = bool(entry and entry.get("status") == "dikerjakan" and entry.get("qadha"))
            day[name] = {"status": "dikerjakan", "part": part, "qadha": qadha}
        self._save_day(track, date_key)
        self.refresh_day()

    def on_tidak(self, date_key, name):
        track = load_track()
        day = track.setdefault(date_key, {})
        entry = day.get(name)
        if entry and entry.get("status") == "tidak":
            day.pop(name, None)
        else:
            day[name] = {"status": "tidak", "part": None, "qadha": False}
        self._save_day(track, date_key)
        self.refresh_day()

    def on_qadha(self, date_key, name, on):
        track = load_track()
        entry = track.get(date_key, {}).get(name)
        if entry and entry.get("status") == "dikerjakan":
            entry["qadha"] = bool(on)
            self._save_day(track, date_key)

    def _save_day(self, track, date_key):
        if not track.get(date_key):
            track.pop(date_key, None)
        save_track(track)

    # ----- tab statistik -----
    def refresh_stats(self):
        while self.stats_lay.count():
            item = self.stats_lay.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        track = load_track()
        today = datetime.date.today()
        for days in (7, 30):
            keys = []
            for i in range(days):
                key = (today - datetime.timedelta(days=i)).isoformat()
                if self.main.daily_timings.get(key):
                    keys.append(key)
            self.stats_lay.addWidget(self.make_stats_table(f"{days} hari terakhir", summarize_track(track, keys)))
        self.stats_lay.addStretch()

    def make_stats_table(self, title, summary):
        box = QFrame()
        box.setObjectName("trackRow")
        lay = QVBoxLayout(box)
        lay.setContentsMargins(14, 10, 14, 12)
        lay.setSpacing(6)
        lbl = QLabel(title)
        lbl.setStyleSheet("font-size: 13px; font-weight: bold; color: #38BDF8;")
        lay.addWidget(lbl)

        grid = QGridLayout()
        grid.setHorizontalSpacing(12)
        grid.setVerticalSpacing(6)
        headers = ["Sholat", "Awal", "Tengah", "Akhir", "Tidak", "Qadha", "Dicatat"]
        for col, h in enumerate(headers):
            cell = QLabel(h)
            cell.setStyleSheet("color: #64748B; font-size: 11px; font-weight: bold;")
            cell.setAlignment(Qt.AlignmentFlag.AlignCenter if col else Qt.AlignmentFlag.AlignLeft)
            grid.addWidget(cell, 0, col)
        for r, name in enumerate(PRAYER_ORDER, start=1):
            res = summary[name]
            jadwal = res["Jadwal"]
            name_cell = QLabel(name)
            name_cell.setStyleSheet("color: #FFFFFF; font-size: 12px; font-weight: bold;")
            grid.addWidget(name_cell, r, 0)
            for col, key in enumerate(["Awal", "Tengah", "Akhir", "Tidak", "Qadha"], start=1):
                n = res[key]
                pct = f" ({n * 100 // jadwal}%)" if jadwal else ""
                cell = QLabel(f"{n}{pct}")
                cell.setAlignment(Qt.AlignmentFlag.AlignCenter)
                cell.setStyleSheet("color: #E2E8F0; font-size: 11px;")
                grid.addWidget(cell, r, col)
            dicatat = QLabel(f"{res['Dicatat']}/{jadwal}")
            dicatat.setAlignment(Qt.AlignmentFlag.AlignCenter)
            dicatat.setStyleSheet("color: #E2E8F0; font-size: 11px;")
            grid.addWidget(dicatat, r, 6)
        lay.addLayout(grid)
        return box


class CreditsDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle(f"Tentang {APP_NAME}")
        self.setFixedWidth(400)
        self.setStyleSheet("""
            QDialog { background-color: #0F172A; }
            QLabel { color: #CBD5E1; font-family: 'Segoe UI'; border: none; background: transparent; }
            QFrame#divider { background-color: #334155; border: none; max-height: 1px; min-height: 1px; }
        """)

        lay = QVBoxLayout(self)
        lay.setContentsMargins(28, 24, 28, 22)
        lay.setSpacing(10)

        lbl_title = QLabel(APP_NAME)
        lbl_title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lbl_title.setStyleSheet("color: #FFFFFF; font-size: 22px; font-weight: 800;")
        lay.addWidget(lbl_title)

        lbl_by = QLabel("Dibuat oleh")
        lbl_by.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lbl_by.setStyleSheet("color: #94A3B8; font-size: 12px;")
        lay.addWidget(lbl_by)

        lbl_author = QLabel("Bayu Restu F")
        lbl_author.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lbl_author.setStyleSheet("color: #34D399; font-size: 16px; font-weight: bold;")
        lay.addWidget(lbl_author)

        divider = QFrame()
        divider.setObjectName("divider")
        lay.addSpacing(6)
        lay.addWidget(divider)
        lay.addSpacing(6)

        lbl_thanks_head = QLabel("Ucapan Terima Kasih")
        lbl_thanks_head.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lbl_thanks_head.setStyleSheet("color: #FBBF24; font-size: 13px; font-weight: bold; letter-spacing: 1px;")
        lay.addWidget(lbl_thanks_head)

        thanks = [
            ("Ahmad Sanusi API", "api.ahmadsanusi.com",
             "atas penyediaan API jadwal sholat yang menjadi sumber data utama aplikasi ini."),
            ("AlAdhan", "aladhan.com",
             "atas penyediaan audio adzan melalui CDN-nya."),
        ]
        for name, site, desc in thanks:
            lbl = QLabel(f"<b style='color:#F8FAFC'>{name}</b> ({site})<br>{desc}")
            lbl.setTextFormat(Qt.TextFormat.RichText)
            lbl.setWordWrap(True)
            lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            lbl.setStyleSheet("color: #CBD5E1; font-size: 12px;")
            lay.addWidget(lbl)

        lbl_note = QLabel("Terima kasih telah menggunakan Awwal Waqt. Semoga membantu menjaga waktu sholat.")
        lbl_note.setWordWrap(True)
        lbl_note.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lbl_note.setStyleSheet("color: #64748B; font-size: 11px; font-style: italic;")
        lay.addWidget(lbl_note)

        btn_close = QPushButton("Tutup")
        btn_close.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_close.setStyleSheet("""
            QPushButton {
                background-color: #10B981; color: #020617; border: none; border-radius: 8px;
                padding: 9px 16px; font-weight: bold;
            }
            QPushButton:hover { background-color: #34D399; }
        """)
        btn_close.clicked.connect(self.accept)
        lay.addSpacing(4)
        lay.addWidget(btn_close)


class SettingsDialog(QDialog):
    def __init__(self, config, on_save, on_test, parent=None):
        super().__init__(parent)
        self.config = config
        self.on_save = on_save
        self.on_test = on_test

        self.preview_player = None
        self.preview_audio = None

        self.setWindowTitle(f"Pengaturan {APP_NAME}")
        self.setFixedWidth(860)
        self.setStyleSheet("""
            QDialog { background-color: #0F172A; color: #F8FAFC; font-family: 'Segoe UI'; }
            QLabel { color: #CBD5E1; font-size: 12px; font-weight: 600; }
            QLineEdit, QComboBox {
                background-color: #1E293B; color: #FFFFFF; border: 1px solid #334155;
                border-radius: 8px; padding: 8px 10px; font-size: 12px;
            }
            QLineEdit:focus, QComboBox:focus { border: 1px solid #10B981; }
            QComboBox QAbstractItemView {
                background-color: #1E293B; color: #FFFFFF; selection-background-color: #10B981;
            }
            QCheckBox { color: #E2E8F0; font-size: 12px; font-weight: 600; spacing: 8px; }
            QCheckBox::indicator { width: 16px; height: 16px; border-radius: 4px; border: 1px solid #475569; background: #1E293B; }
            QCheckBox::indicator:checked { background: #10B981; border-color: #10B981; }
        """)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        content = QWidget()
        content.setObjectName("dlgContent")
        content.setStyleSheet("QWidget#dlgContent { background-color: #0F172A; }")
        layout = QVBoxLayout(content)
        layout.setContentsMargins(22, 20, 22, 12)
        layout.setSpacing(12)

        header = QLabel(f"⚙ Pengaturan {APP_NAME} & Layar Blokir")
        header.setStyleSheet("font-size: 14px; font-weight: bold; color: #FFFFFF;")
        layout.addWidget(header)

        form = QFormLayout()
        form2 = QFormLayout()
        form.setSpacing(10)

        # Dropdown kota/kabupaten yang dicari melalui endpoint wilayah API
        self.combo_city = QComboBox()
        for label, api_city in KOTA_INDONESIA:
            self.combo_city.addItem(label, api_city)

        saved_label = config.get("city_label", "Kota Cimahi, Jawa Barat")
        c_idx = self.combo_city.findText(saved_label)
        if c_idx >= 0:
            self.combo_city.setCurrentIndex(c_idx)

        self.in_subtitle = QLineEdit(str(config.get("lock_subtitle", "Tinggalkan aktivitas sejenak, mari tunaikan sholat tepat waktu.")))
        self.in_remind = QLineEdit(str(config.get("remind_minutes_before", 5)))
        self.in_lock = QLineEdit(str(config["lock_minutes"]))
        self.in_ring = QLineEdit(str(config["ring_window_minutes"]))

        self.combo_adzan = QComboBox()
        for label in ADZAN_ALADHAN_CDN.keys():
            self.combo_adzan.addItem(label)

        saved_preset = config.get("adzan_preset", "Adzan Ahmad Al-Nafees")
        idx = self.combo_adzan.findText(saved_preset)
        if idx >= 0:
            self.combo_adzan.setCurrentIndex(idx)
        self.combo_adzan.currentTextChanged.connect(self.stop_preview_audio)

        audio_ctrl = QHBoxLayout()
        self.btn_play_preview = QPushButton("▶ Tes Suara Adzan")
        self.btn_play_preview.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_play_preview.setStyleSheet("""
            QPushButton {
                background-color: #1E293B; color: #38BDF8; border: 1px solid #334155;
                border-radius: 6px; padding: 5px 12px; font-size: 11px; font-weight: bold;
            }
            QPushButton:hover { background-color: #334155; }
        """)
        self.btn_play_preview.clicked.connect(self.toggle_preview_audio)
        audio_ctrl.addWidget(self.btn_play_preview)
        audio_ctrl.addStretch()

        form.addRow("Pilih Kota / Kabupaten", self.combo_city)
        form.addRow("Sub-Judul Layar Blokir", self.in_subtitle)
        form.addRow("Pengingat Sebelum Adzan (Menit)", self.in_remind)
        form.addRow("Durasi Blokir Layar (Menit)", self.in_lock)
        form.addRow("Skala Lingkaran (Menit)", self.in_ring)
        form.addRow("Suara Adzan (AlAdhan CDN)", self.combo_adzan)
        form.addRow("", audio_ctrl)
        # --- Koneksi API & font Arab ---
        self.in_api_url = QLineEdit(str(config.get("api_base_url") or API_BASE_URL))
        self.in_api_key = QLineEdit(str(config.get("api_key", "")))
        self.in_api_key.setEchoMode(QLineEdit.EchoMode.Password)
        self.chk_show_key = QCheckBox("Lihat")
        self.chk_show_key.toggled.connect(
            lambda on: self.in_api_key.setEchoMode(
                QLineEdit.EchoMode.Normal if on else QLineEdit.EchoMode.Password
            )
        )
        key_row = QHBoxLayout()
        key_row.addWidget(self.in_api_key)
        key_row.addWidget(self.chk_show_key)

        self.combo_arab_font = QComboBox()
        self.combo_arab_font.setEditable(True)
        self.combo_arab_font.addItems(ARABIC_FONT_OPTIONS)
        self.combo_arab_font.setCurrentText(str(config.get("arabic_font", "Traditional Arabic")))

        self.btn_test_conn = QPushButton("Cek Koneksi API")
        self.btn_test_conn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_test_conn.setStyleSheet("""
            QPushButton {
                background-color: #1E293B; color: #34D399; border: 1px solid #334155;
                border-radius: 6px; padding: 5px 12px; font-size: 11px; font-weight: bold;
            }
            QPushButton:hover { background-color: #334155; }
        """)
        self.btn_test_conn.clicked.connect(self.run_connection_test)
        self.lbl_conn = QLabel("")
        self.lbl_conn.setWordWrap(True)
        self.conn_signals = ConnTestSignals()
        self.conn_signals.result.connect(self.on_conn_result)

        self.slider_font_scale = QSlider(Qt.Orientation.Horizontal)
        self.slider_font_scale.setRange(80, 160)
        self.slider_font_scale.setSingleStep(5)
        self.slider_font_scale.setPageStep(10)
        self.slider_font_scale.setValue(int(config.get("ui_font_scale", 100)))
        self.slider_font_scale.setStyleSheet(
            "QSlider::groove:horizontal { height: 6px; background: #334155; border-radius: 3px; }"
            "QSlider::sub-page:horizontal { background: #10B981; border-radius: 3px; }"
            "QSlider::handle:horizontal { background: #FFFFFF; width: 16px; height: 16px; margin: -6px 0; border-radius: 8px; }"
        )
        self.lbl_font_scale = QLabel(f"{self.slider_font_scale.value()}%")
        self.lbl_font_scale.setMinimumWidth(52)
        self.lbl_font_scale.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self.lbl_font_scale.setStyleSheet("color: #FFFFFF; font-weight: bold;")
        self.slider_font_scale.valueChanged.connect(lambda v: self.lbl_font_scale.setText(f"{v}%"))
        font_row = QHBoxLayout()
        font_row.setSpacing(10)
        font_row.addWidget(self.slider_font_scale, 1)
        font_row.addWidget(self.lbl_font_scale)
        form.addRow(_white_label("Ukuran Font (Blokir & Notif)"), font_row)

        self.in_notif = QLineEdit(str(config.get("notif_duration_seconds", 5)))
        form.addRow(_white_label("Durasi Notifikasi (Detik)"), self.in_notif)
        form2.addRow("URL API", self.in_api_url)
        form2.addRow("API Key", key_row)
        form2.addRow("Font Teks Arab", self.combo_arab_font)
        self.lbl_offline = QLabel(offline_summary(config.get("city_query", "")))
        self.lbl_offline.setWordWrap(True)
        self.lbl_offline.setStyleSheet("color: #94A3B8; font-size: 11px;")
        self.btn_offline = QPushButton("Unduh Data Offline")
        self.btn_offline.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_offline.setStyleSheet("""
            QPushButton {
                background-color: #1E293B; color: #38BDF8; border: 1px solid #334155;
                border-radius: 6px; padding: 5px 12px; font-size: 11px; font-weight: bold;
            }
            QPushButton:hover { background-color: #334155; }
        """)
        self.btn_offline.clicked.connect(self.start_offline_download)
        form2.addRow("Mode offline", self.lbl_offline)
        form2.addRow("", self.btn_offline)
        form2.addRow("", self.btn_test_conn)
        conn_row = QHBoxLayout()
        conn_row.setContentsMargins(0, 0, 0, 0)
        conn_row.setSpacing(8)
        self.conn_spinner = SpinnerWidget(16)
        conn_row.addWidget(self.conn_spinner, 0, Qt.AlignmentFlag.AlignTop)
        conn_row.addWidget(self.lbl_conn, 1)
        form2.addRow("", conn_row)
        cols = QHBoxLayout()
        cols.setSpacing(22)
        cols.addLayout(form, 1)
        cols.addLayout(form2, 1)
        layout.addLayout(cols)

        self.chk_startup = QCheckBox("Jalankan otomatis saat Windows menyala (Startup)")
        self.chk_startup.setChecked(is_startup_enabled())
        layout.addWidget(self.chk_startup)

        btn_layout = QHBoxLayout()
        btn_credits = QPushButton("Kredit")
        btn_credits.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_credits.setStyleSheet("""
            QPushButton {
                background-color: #1E293B; color: #E2E8F0; border: 1px solid #334155;
                border-radius: 8px; padding: 9px 14px; font-weight: bold;
            }
            QPushButton:hover { background-color: #334155; }
        """)
        btn_credits.clicked.connect(self.open_credits)
        btn_test = QPushButton("Tes Layar Blokir")
        btn_test.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_test.setStyleSheet("""
            QPushButton {
                background-color: rgba(245, 158, 11, 0.15); color: #FBBF24;
                border: 1px solid rgba(251, 191, 36, 0.4); border-radius: 8px;
                padding: 9px 14px; font-weight: bold;
            }
            QPushButton:hover { background-color: rgba(245, 158, 11, 0.28); }
        """)
        btn_test.clicked.connect(self.trigger_test)

        btn_save = QPushButton("Simpan Perubahan")
        btn_save.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_save.setStyleSheet("""
            QPushButton {
                background-color: #10B981; color: #020617;
                border: none; border-radius: 8px;
                padding: 9px 16px; font-weight: bold;
            }
            QPushButton:hover { background-color: #34D399; }
        """)
        btn_save.clicked.connect(self.save_data)

        btn_layout.addWidget(btn_credits)
        btn_layout.addWidget(btn_test)
        btn_layout.addStretch()
        btn_layout.addWidget(btn_save)

        footer = QWidget()
        footer.setObjectName("dlgFooter")
        footer.setStyleSheet("QWidget#dlgFooter { background-color: #0F172A; }")
        footer_layout = QVBoxLayout(footer)
        footer_layout.setContentsMargins(22, 8, 22, 18)
        footer_layout.addLayout(btn_layout)

        outer.addWidget(content, 1)
        outer.addWidget(footer)

        # Tinggi dialog disesuaikan dengan layar agar tidak tertutup taskbar
        screen = QApplication.primaryScreen().availableGeometry()
        wanted = content.sizeHint().height() + footer.sizeHint().height()
        self.resize(860, min(wanted, screen.height() - 80))

    def open_credits(self):
        CreditsDialog(self).exec()

    def start_offline_download(self):
        main = self.parent()
        if main is not None and hasattr(main, "start_offline_pack"):
            main.start_offline_pack(manual=True)
            self.lbl_offline.setText("Unduhan berjalan di latar belakang. Buka lagi dialog ini untuk melihat ringkasannya.")

    def run_connection_test(self):
        self.btn_test_conn.setEnabled(False)
        self.conn_spinner.start()
        self.lbl_conn.setStyleSheet("color: #94A3B8; font-size: 11px; font-weight: bold;")
        self.lbl_conn.setText("Menguji koneksi...")
        threading.Thread(
            target=worker_test_connection,
            args=(
                self.in_api_key.text().strip(),
                (self.in_api_url.text().strip() or API_BASE_URL).rstrip("/"),
                self.combo_city.currentData() or "Cimahi",
                self.conn_signals
            ),
            daemon=True
        ).start()

    def on_conn_result(self, ok, message):
        self.btn_test_conn.setEnabled(True)
        self.conn_spinner.stop()
        color = "#34D399" if ok else "#F87171"
        self.lbl_conn.setStyleSheet(f"color: {color}; font-size: 11px; font-weight: bold;")
        self.lbl_conn.setText(message)

    def stop_preview_audio(self):
        if self.preview_player is not None:
            try:
                self.preview_player.blockSignals(True)
                self.preview_player.pause()
                self.preview_player.setSource(QUrl())
                self.preview_player.deleteLater()
            except Exception:
                pass
            self.preview_player = None
        if self.preview_audio is not None:
            try:
                self.preview_audio.deleteLater()
            except Exception:
                pass
            self.preview_audio = None
        self.btn_play_preview.setText("▶ Tes Suara Adzan")

    def toggle_preview_audio(self):
        if self.preview_player is not None:
            self.stop_preview_audio()
            return

        preset_name = self.combo_adzan.currentText()
        info = ADZAN_ALADHAN_CDN.get(preset_name, {"url": "NONE"})
        src = info["url"]
        if not src or src == "NONE":
            QMessageBox.information(self, "Mode Hening", "Pilihan saat ini adalah tanpa suara.")
            return

        self.preview_player = QMediaPlayer(self)
        self.preview_audio = QAudioOutput(self)
        self.preview_audio.setVolume(0.8)
        self.preview_player.setAudioOutput(self.preview_audio)
        self.preview_player.setSource(audio_qurl(src))
        self.preview_player.play()
        self.btn_play_preview.setText("⏹ Stop Suara")

    def closeEvent(self, event):
        self.stop_preview_audio()
        super().closeEvent(event)

    def save_data(self):
        try:
            self.stop_preview_audio()
            self.config["city_label"] = self.combo_city.currentText()
            self.config["city_query"] = self.combo_city.currentData()
            self.config["lock_subtitle"] = self.in_subtitle.text().strip()
            self.config["remind_minutes_before"] = max(0, int(float(self.in_remind.text())))
            self.config["lock_minutes"] = float(self.in_lock.text())
            self.config["ring_window_minutes"] = float(self.in_ring.text())
            self.config["adzan_preset"] = self.combo_adzan.currentText()
            self.config["api_base_url"] = (self.in_api_url.text().strip() or API_BASE_URL).rstrip("/")
            self.config["api_key"] = self.in_api_key.text().strip()
            self.config["arabic_font"] = self.combo_arab_font.currentText().strip() or "Traditional Arabic"
            self.config["ui_font_scale"] = self.slider_font_scale.value()
            try:
                notif = int(float(self.in_notif.text().strip()))
            except ValueError:
                notif = 5
            self.config["notif_duration_seconds"] = max(2, min(60, notif))
            set_windows_startup(self.chk_startup.isChecked())
            self.on_save()
            self.accept()
        except ValueError:
            QMessageBox.warning(self, "Input Tidak Valid", "Pastikan menit pengingat dan durasi berupa angka.")

    def trigger_test(self):
        self.save_data()
        self.on_test()


# ==========================================
# WIDGET UTAMA DESKTOP MODERN
# ==========================================
class ModernSholatWidget(QWidget):
    def __init__(self):
        super().__init__()
        self.is_first_run = not os.path.exists(CONFIG_FILE)
        self.config = self.load_config()
        self.apply_api_settings()
        self.triggered_today = set()
        self.reminded_today = set()
        self.last_dalil_index = -1
        self.lock_window = None
        self.toast_window = None
        self.drag_pos = QPoint()
        self.is_hovered = False

        if self.is_first_run:
            set_windows_startup(True)

        self.show_hijri_calendar = True
        self.hijri_info = {"day": "--", "month": "Hijriah", "year": "----"}
        self.gregorian_info = {"day": "--", "month": "Masehi", "year": "----"}

        self.daily_timings = {}
        self.daily_extra = {}
        self.extra_refreshed = set()
        self.fetching_dates = set()
        self.failed_dates = set()
        self.refreshing_dates = set()
        self.refresh_angle = 0
        self.location_busy = False
        self.refresh_animation_timer = QTimer(self)
        self.refresh_animation_timer.setInterval(50)
        self.refresh_animation_timer.timeout.connect(self.animate_refresh_icon)
        self.last_schedule_error = None
        self.calendar_requested_date = None
        self.calendar_loaded_date = None
        self.last_calendar_error = None

        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint |
            Qt.WindowType.Tool
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setFixedSize(325, 575)
        self.setWindowTitle(APP_NAME)

        screen = QApplication.primaryScreen().availableGeometry()
        self.move(screen.width() - self.width() - 24, 24)

        self.init_ui()
        self.init_tray_icon()
        self.setup_signals()
        self.load_cached_schedule()

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_data)
        self.timer.start(500)

        self.focus_timer = QTimer(self)
        self.focus_timer.timeout.connect(self.update_transparency)
        self.focus_timer.start(200)

        self.fetch_schedule_for_date(datetime.date.today())
        self.fetch_schedule_for_date(datetime.date.today() + datetime.timedelta(days=1))
        self.fetch_calendar_for_date(datetime.date.today())
        self.update_data()

    def load_config(self):
        default = {
            "city_label": "Kota Cimahi, Jawa Barat",
            "city_query": "Cimahi",
            "lock_subtitle": "Tinggalkan aktivitas sejenak, mari tunaikan sholat tepat waktu.",
            "remind_minutes_before": 5,
            "lock_minutes": 10,
            "ring_window_minutes": 60,
            "adzan_preset": "Adzan Ahmad Al-Nafees",
            "api_key": "",
            "api_base_url": API_BASE_URL,
            "arabic_font": "Traditional Arabic",
            "ui_font_scale": 100,
            "notif_duration_seconds": 5
        }
        if os.path.exists(CONFIG_FILE):
            try:
                with open(CONFIG_FILE, "r") as f:
                    default.update(json.load(f))
            except Exception:
                pass
        return default

    def apply_api_settings(self):
        API_SETTINGS["api_key"] = str(self.config.get("api_key", "")).strip()
        API_SETTINGS["base_url"] = str(self.config.get("api_base_url") or API_BASE_URL).strip().rstrip("/")
        UI_SCALE["factor"] = max(0.8, min(1.6, int(self.config.get("ui_font_scale", 100)) / 100.0))

    def save_config(self):
        self.apply_api_settings()
        with open(CONFIG_FILE, "w") as f:
            json.dump(self.config, f, indent=4)
        self.city_label.setText(f"📍 {self.config['city_label']}")
        self.city_label.setToolTip(self.config["city_label"])
        self.daily_timings.clear()
        self.refresh_schedule_now()

    def init_tray_icon(self):
        self.tray_icon = QSystemTrayIcon(self)

        pix = QPixmap(64, 64)
        pix.fill(Qt.GlobalColor.transparent)
        p = QPainter(pix)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setBrush(QColor("#10B981"))
        p.setPen(Qt.PenStyle.NoPen)
        p.drawEllipse(6, 6, 52, 52)
        p.setBrush(QColor("#0F172A"))
        p.drawEllipse(20, 4, 44, 44)
        p.end()

        self.tray_icon.setIcon(app_icon() or QIcon(pix))
        self.tray_icon.setToolTip(f"{APP_NAME} (Ahmad Sanusi API)")

        tray_menu = QMenu()
        tray_menu.setStyleSheet("""
            QMenu {
                background-color: #0F172A; color: #F8FAFC;
                border: 1px solid #334155; padding: 6px; font-family: 'Segoe UI'; font-size: 12px;
            }
            QMenu::item { padding: 7px 20px; border-radius: 6px; }
            QMenu::item:selected { background-color: #10B981; color: #020617; font-weight: bold; }
        """)

        act_settings = QAction("⚙  Pengaturan", self)
        act_settings.triggered.connect(self.open_settings)

        act_credits = QAction("ℹ  Tentang & Kredit", self)
        act_credits.triggered.connect(self.open_credits)

        act_quit = QAction("✕  Keluar", self)
        act_quit.triggered.connect(self.quit_application)

        tray_menu.addAction(act_settings)
        tray_menu.addAction(act_credits)
        tray_menu.addSeparator()
        tray_menu.addAction(act_quit)

        self.tray_icon.setContextMenu(tray_menu)
        self.tray_icon.activated.connect(self.on_tray_activated)
        self.tray_icon.show()

    def quit_application(self):
        self.tray_icon.hide()
        QApplication.instance().quit()

    def on_tray_activated(self, reason):
        if reason in (QSystemTrayIcon.ActivationReason.Trigger, QSystemTrayIcon.ActivationReason.DoubleClick):
            if self.isVisible():
                self.hide()
            else:
                self.show()
                self.activateWindow()
                self.raise_()

    def setup_signals(self):
        self.signals = ApiSignals()
        self.signals.schedule_ready.connect(self.on_schedule_received)
        self.signals.schedule_error.connect(self.on_schedule_failed)
        self.signals.calendar_ready.connect(self.on_calendar_received)
        self.signals.calendar_error.connect(self.on_calendar_failed)
        self.offline_worker = None
        self.offline_stop = {"flag": False}
        self.offline_manual = False
        self.offline_timer = QTimer(self)
        self.offline_timer.timeout.connect(self.start_offline_pack)
        self.offline_timer.start(12 * 60 * 60 * 1000)  # cek ulang tiap 12 jam
        QTimer.singleShot(4000, self.start_offline_pack)
        self.location_signals = LocationSignals()
        self.location_signals.location_ready.connect(self.on_location_ready)
        self.location_signals.location_error.connect(self.on_location_error)

    def refresh_schedule_now(self):
        today = datetime.date.today()
        schedule_dates = (today, today + datetime.timedelta(days=1))
        self.refreshing_dates = {
            (date_obj.isoformat(), self.config["city_query"])
            for date_obj in schedule_dates
        }
        self.daily_timings.clear()
        self.load_cached_schedule()  # tetap tampilkan data tersimpan bila API tidak bisa diakses
        self.failed_dates.clear()
        self.last_schedule_error = None
        self.start_refresh_animation()
        for date_obj in schedule_dates:
            self.fetch_schedule_for_date(date_obj, force=True)
        self.calendar_requested_date = None
        self.last_calendar_error = None
        self.start_offline_pack()
        self.fetch_calendar_for_date(today, force=True)

    def start_refresh_animation(self):
        self.btn_refresh.setEnabled(False)
        self.btn_refresh.setToolTip("Memperbarui jadwal kota...")
        self.refresh_animation_timer.start()

    def animate_refresh_icon(self):
        self.refresh_angle = (self.refresh_angle + 24) % 360
        self.btn_refresh.setIcon(create_white_refresh_icon(15, self.refresh_angle))

    def finish_refresh_date(self, d_key, city_query):
        self.refreshing_dates.discard((d_key, city_query))
        if self.refreshing_dates or self.location_busy:
            return
        self.refresh_animation_timer.stop()
        self.btn_refresh.setIcon(create_white_refresh_icon(15))
        self.btn_refresh.setEnabled(True)
        self.btn_refresh.setToolTip(LOCATION_BUTTON_TOOLTIP)

    def start_location_refresh(self):
        if self.location_busy:
            return
        self.location_busy = True
        self.start_refresh_animation()
        self.btn_refresh.setToolTip("Mendeteksi lokasi Anda...")
        threading.Thread(
            target=worker_detect_location,
            args=(self.location_signals,),
            daemon=True
        ).start()

    def on_location_ready(self, lat, lon, accuracy):
        self.location_busy = False
        nearest = find_nearest_city(lat, lon)
        if nearest is None:
            self.reset_refresh_button()
            QMessageBox.warning(self, "Wilayah Tidak Dikenali", "Lokasi terdeteksi, tetapi tidak dapat dicocokkan dengan daftar kota.")
            return

        label, query, dist_km = nearest
        self.config["city_label"] = label
        self.config["city_query"] = query
        try:
            with open(CONFIG_FILE, "w") as f:
                json.dump(self.config, f, indent=4)
        except Exception:
            pass
        self.city_label.setText(f"📍 {label}")
        self.city_label.setToolTip(f"{label} (terdeteksi otomatis, sekitar {dist_km:.0f} km dari pusat kota)")
        self.refresh_schedule_now()

    def on_location_error(self, code, message):
        self.location_busy = False
        if code == "denied":
            self.prompt_location_permission(message)
            return
        self.reset_refresh_button()
        QMessageBox.warning(
            self, "Gagal Mendeteksi Lokasi",
            f"{message}\n\nPastikan Location services aktif di Windows, lalu coba lagi.\n"
            f"Wilayah tetap: {self.config.get('city_label', '')}"
        )

    def prompt_location_permission(self, detail=""):
        box = QMessageBox(self)
        box.setIcon(QMessageBox.Icon.Warning)
        box.setWindowTitle("Izin Lokasi Belum Aktif")
        box.setText(f"{APP_NAME} membutuhkan izin lokasi untuk mendeteksi wilayah Anda secara otomatis.")
        box.setInformativeText(
            f"{detail}\n\n"
            "Cara mengaktifkan di Windows:\n"
            "1. Buka Settings → Privacy & security → Location\n"
            "2. Aktifkan 'Location services'\n"
            "3. Aktifkan 'Let desktop apps access your location'\n\n"
            "Setelah diaktifkan, klik 'Sudah Aktif, Cek Ulang'."
        )
        btn_open = box.addButton("Buka Pengaturan Lokasi", QMessageBox.ButtonRole.ActionRole)
        btn_retry = box.addButton("Sudah Aktif, Cek Ulang", QMessageBox.ButtonRole.AcceptRole)
        box.addButton("Batal", QMessageBox.ButtonRole.RejectRole)
        box.exec()

        clicked = box.clickedButton()
        if clicked is btn_open:
            try:
                os.startfile("ms-settings:privacy-location")
            except OSError:
                pass
            # Tampilkan lagi verifikasinya setelah Pengaturan terbuka
            QTimer.singleShot(1500, lambda: self.prompt_location_permission(detail))
        elif clicked is btn_retry:
            self.start_location_refresh()
        else:
            self.reset_refresh_button()

    def reset_refresh_button(self):
        if self.refreshing_dates or self.location_busy:
            return
        self.refresh_animation_timer.stop()
        self.btn_refresh.setIcon(create_white_refresh_icon(15))
        self.btn_refresh.setEnabled(True)
        self.btn_refresh.setToolTip(LOCATION_BUTTON_TOOLTIP)

    def resolve_active_prayer_for_lock(self, fallback_name=None):
        now = datetime.datetime.now()
        # Jadwal bisa sedang dimuat ulang (mis. setelah Pengaturan disimpan): pakai cache lokal
        if now.strftime("%Y-%m-%d") not in self.daily_timings:
            self.load_cached_schedule()
        return self.get_active_prayer(now) or fallback_name or "Sholat"

    def get_active_prayer(self, now):
        """Nama waktu sholat yang sedang aktif menurut jadwal API (None jika jadwal belum tersedia)."""
        today_times = self.daily_timings.get(now.strftime("%Y-%m-%d"))
        if not today_times:
            return None
        active = None
        for name, p_time in sorted(today_times.items(), key=lambda item: item[1]):
            if p_time <= now:
                active = name
        return active or "Isya"

    def fetch_schedule_for_date(self, date_obj: datetime.date, force=False):
        d_key = date_obj.strftime("%Y-%m-%d")
        request_key = (d_key, self.config["city_query"])
        if not force and (
            d_key in self.daily_timings or
            request_key in self.fetching_dates or
            request_key in self.failed_dates
        ):
            return
        if force:
            self.failed_dates.discard(request_key)
        self.fetching_dates.add(request_key)
        threading.Thread(
            target=worker_fetch_schedule,
            args=(self.config["city_query"], date_obj, self.signals),
            daemon=True
        ).start()

    def fetch_calendar_for_date(self, date_obj: datetime.date, force=False):
        d_key = date_obj.isoformat()
        cached_hijri = load_json_file(CALENDAR_CACHE_FILE).get(d_key)
        if cached_hijri and not force:
            self.on_calendar_received({"date_key": d_key, "hijri": cached_hijri})
            return
        if not force and (
            d_key == self.calendar_loaded_date or
            d_key == self.calendar_requested_date
        ):
            return
        self.calendar_requested_date = d_key
        threading.Thread(
            target=worker_fetch_calendar,
            args=(date_obj, self.signals),
            daemon=True
        ).start()

    def start_offline_pack(self, manual=False):
        if self.offline_worker is not None and self.offline_worker.is_alive():
            if manual:
                QMessageBox.information(self, APP_NAME, "Unduhan data offline sedang berjalan.")
            return
        if not get_api_key():
            if manual:
                QMessageBox.warning(self, APP_NAME, "API key belum diatur. Isi di Pengaturan terlebih dahulu.")
            return
        city = self.config["city_query"]
        have_schedule = {
            d for d, p in load_json_file(CACHE_FILE).items()
            if p.get("city_query") == city and p.get("data", {}).get("timings", {}).get("Sunrise")
        }
        have_calendar = set(load_json_file(CALENDAR_CACHE_FILE).keys())
        if not manual and len(have_schedule) >= OFFLINE_DAYS - 2 and len(have_calendar) >= OFFLINE_DAYS - 2 \
                and self.audio_missing_count() == 0:
            return  # sudah lengkap, tidak perlu unduh ulang

        self.offline_manual = manual
        self.offline_stop = {"flag": False}
        self.offline_signals = OfflinePackSignals()
        self.offline_signals.progress.connect(self.on_offline_progress)
        self.offline_signals.item.connect(self.on_offline_item)
        self.offline_signals.finished_pack.connect(self.on_offline_finished)
        self.offline_worker = threading.Thread(
            target=worker_build_offline_pack,
            args=(city, OFFLINE_DAYS, have_schedule, have_calendar, self.offline_stop, self.offline_signals),
            daemon=True
        )
        self.offline_worker.start()

    def audio_missing_count(self):
        missing = 0
        for info in ADZAN_ALADHAN_CDN.values():
            url = info.get("url", "NONE")
            if url != "NONE":
                local = audio_local_path(url)
                if not (local and os.path.isfile(local)):
                    missing += 1
        return missing

    def on_offline_progress(self, text):
        self.offline_status_text = text

    def on_offline_item(self, kind, d_key, payload):
        if kind == "schedule":
            if payload.get("city_query") != self.config.get("city_query"):
                return
            cache = load_json_file(CACHE_FILE)
            cache[d_key] = payload
            save_json_file(CACHE_FILE, prune_old_keys(cache))
            if d_key in (datetime.date.today().isoformat(),
                         (datetime.date.today() + datetime.timedelta(days=1)).isoformat()):
                self.parse_and_store_schedule(d_key, payload["data"])
        else:
            cache = load_json_file(CALENDAR_CACHE_FILE)
            cache[d_key] = payload
            save_json_file(CALENDAR_CACHE_FILE, prune_old_keys(cache))
            if d_key == datetime.date.today().isoformat():
                self.on_calendar_received({"date_key": d_key, "hijri": payload})

    def on_offline_finished(self, ok, msg):
        self.offline_status_text = msg
        is_offline = (not ok) and msg.startswith(OFFLINE_MSG)
        if self.offline_manual:
            if ok:
                QMessageBox.information(self, APP_NAME, msg)
            else:
                QMessageBox.warning(self, APP_NAME, msg)
        elif is_offline:
            # Sedang tidak ada internet: tidak perlu notifikasi, coba lagi sebentar lagi
            QTimer.singleShot(15 * 60 * 1000, self.start_offline_pack)
        elif not ok and hasattr(self, "tray_icon"):
            self.tray_icon.showMessage(APP_NAME, msg, QSystemTrayIcon.MessageIcon.Information, 4000)

    def on_schedule_received(self, payload):
        d_key = payload["date_key"]
        city_query = payload["city_query"]
        request_key = (d_key, city_query)
        self.fetching_dates.discard(request_key)
        self.failed_dates.discard(request_key)
        if city_query != self.config["city_query"]:
            return
        self.parse_and_store_schedule(d_key, payload["data"])

        try:
            cache = {}
            if os.path.exists(CACHE_FILE):
                with open(CACHE_FILE, "r") as f:
                    cache = json.load(f)
            cache[d_key] = payload
            save_json_file(CACHE_FILE, prune_old_keys(cache))
        except Exception:
            pass
        self.finish_refresh_date(d_key, city_query)

    def on_schedule_failed(self, d_key, city_query, err):
        request_key = (d_key, city_query)
        self.fetching_dates.discard(request_key)
        self.failed_dates.add(request_key)
        if city_query != self.config["city_query"]:
            return
        self.finish_refresh_date(d_key, city_query)
        if d_key in self.daily_timings:  # data sudah tersimpan, anggap mode offline
            return
        if err != self.last_schedule_error:
            self.last_schedule_error = err
            QMessageBox.warning(self, "Gagal memuat jadwal sholat", err)

    def on_calendar_received(self, payload):
        d_key = payload["date_key"]
        cal_cache = load_json_file(CALENDAR_CACHE_FILE)
        if cal_cache.get(d_key) != payload["hijri"]:
            cal_cache[d_key] = payload["hijri"]
            save_json_file(CALENDAR_CACHE_FILE, prune_old_keys(cal_cache))
        self.calendar_loaded_date = d_key
        self.calendar_requested_date = d_key
        if d_key != datetime.date.today().isoformat():
            return

        hijri = payload["hijri"]
        today = datetime.date.fromisoformat(d_key)
        self.hijri_info = {
            "day": str(hijri.get("day", "--")),
            "month": hijri.get("month_name", ""),
            "year": f"{hijri.get('year', '')} H"
        }
        self.gregorian_info = {
            "day": today.strftime("%d"),
            "month": today.strftime("%B"),
            "year": f"{today.year} M"
        }
        self.update_calendar_card()

    def on_calendar_failed(self, err):
        # Saat offline, jangan ganggu dengan popup bila kalender hari ini sudah tersimpan
        if datetime.date.today().isoformat() in load_json_file(CALENDAR_CACHE_FILE):
            return
        if err != self.last_calendar_error:
            self.last_calendar_error = err
            QMessageBox.warning(self, "Gagal memuat kalender", err)

    def load_cached_schedule(self):
        if not os.path.exists(CACHE_FILE):
            return
        try:
            with open(CACHE_FILE, "r") as f:
                cache = json.load(f)
            for d_key, payload in cache.items():
                if payload.get("city_query") == self.config["city_query"]:
                    self.parse_and_store_schedule(d_key, payload["data"])
        except Exception:
            pass

    def prayer_windows_for(self, date_obj):
        d_key = date_obj.isoformat()
        day_times = self.daily_timings.get(d_key)
        if not day_times:
            return []
        next_key = (date_obj + datetime.timedelta(days=1)).isoformat()
        next_subuh = self.daily_timings.get(next_key, {}).get("Subuh")
        return build_prayer_windows(day_times, self.daily_extra.get(d_key, {}), next_subuh)

    def parse_and_store_schedule(self, d_key, data_obj):
        timings = data_obj.get("timings", {})
        date_parts = [int(x) for x in d_key.split("-")]
        d_date = datetime.date(date_parts[0], date_parts[1], date_parts[2])

        mapping = {
            "Subuh": timings["Fajr"],
            "Zuhur": timings["Dhuhr"],
            "Ashar": timings["Asr"],
            "Maghrib": timings["Maghrib"],
            "Isya": timings["Isha"]
        }

        parsed = {}
        for indo_name, raw_time in mapping.items():
            clean_hm = raw_time.split()[0]
            hh, mm = [int(x) for x in clean_hm.split(":")[:2]]
            parsed[indo_name] = datetime.datetime(d_date.year, d_date.month, d_date.day, hh, mm, 0)

        self.daily_timings[d_key] = parsed

        extra = {}
        for key_name, label in (("Sunrise", "Terbit"), ("Midnight", "Tengah Malam")):
            raw = timings.get(key_name)
            if raw:
                try:
                    hh, mm = [int(x) for x in raw.split()[0].split(":")[:2]]
                except ValueError:
                    continue
                dt = datetime.datetime(d_date.year, d_date.month, d_date.day, hh, mm, 0)
                if key_name == "Midnight" and dt <= parsed["Isya"]:
                    dt += datetime.timedelta(days=1)  # tengah malam jatuh di hari berikutnya
                extra[label] = dt
        self.daily_extra[d_key] = extra

        if d_key == datetime.date.today().strftime("%Y-%m-%d"):
            date_meta = data_obj.get("date", {})
            hijri = date_meta.get("hijri", {})
            greg = date_meta.get("gregorian", {})
            if hijri and greg:
                self.hijri_info = {
                    "day": hijri.get("day", "--"),
                    "month": hijri.get("month", {}).get("en", ""),
                    "year": f"{hijri.get('year', '')} H"
                }
                self.gregorian_info = {
                    "day": greg.get("day", "--"),
                    "month": greg.get("month", {}).get("en", ""),
                    "year": f"{greg.get('year', '')} M"
                }
                self.update_calendar_card()

    def enterEvent(self, event):
        self.is_hovered = True
        self.setWindowOpacity(1.0)
        super().enterEvent(event)

    def leaveEvent(self, event):
        self.is_hovered = False
        self.update_transparency()
        super().leaveEvent(event)

    def update_transparency(self):
        if self.isActiveWindow() or self.is_hovered:
            self.setWindowOpacity(1.0)
        else:
            self.setWindowOpacity(0.35)

    def init_ui(self):
        outer = QVBoxLayout(self)
        outer.setContentsMargins(10, 10, 10, 10)

        self.container = QFrame()
        self.container.setObjectName("MainContainer")
        self.container.setStyleSheet("""
            #MainContainer {
                background-color: rgba(15, 23, 42, 245);
                border: 1px solid rgba(255, 255, 255, 0.12);
                border-radius: 24px;
            }
        """)

        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(24)
        shadow.setXOffset(0)
        shadow.setYOffset(8)
        shadow.setColor(QColor(0, 0, 0, 150))
        self.container.setGraphicsEffect(shadow)

        main_layout = QVBoxLayout(self.container)
        main_layout.setContentsMargins(18, 16, 18, 16)
        main_layout.setSpacing(9)

        header = QHBoxLayout()
        header.setSpacing(6)

        self.city_label = QLabel(f"📍 {self.config['city_label']}")
        self.city_label.setToolTip(self.config["city_label"])
        self.city_label.setMaximumWidth(195)
        self.city_label.setStyleSheet("color: #E2E8F0; font-family: 'Segoe UI'; font-size: 11px; font-weight: bold;")
        header.addWidget(self.city_label)
        header.addStretch()

        btn_style = """
            QPushButton {
                background-color: rgba(255, 255, 255, 0.08);
                color: #FFFFFF;
                border: none;
                border-radius: 8px;
                font-size: 12px;
                padding: 4px 7px;
            }
            QPushButton:hover { background-color: rgba(255, 255, 255, 0.20); }
        """

        self.btn_refresh = QPushButton()
        self.btn_refresh.setIcon(create_white_refresh_icon(15))
        self.btn_refresh.setIconSize(QSize(15, 15))
        self.btn_refresh.setToolTip(LOCATION_BUTTON_TOOLTIP)
        self.btn_refresh.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_refresh.setStyleSheet(btn_style)
        self.btn_refresh.clicked.connect(self.start_location_refresh)

        btn_settings = QPushButton("⚙")
        btn_settings.setToolTip("Pengaturan")
        btn_settings.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_settings.setStyleSheet(btn_style)
        btn_settings.clicked.connect(self.open_settings)

        btn_track = QPushButton("📋")
        btn_track.setToolTip("Track Sholat")
        btn_track.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_track.setStyleSheet(btn_style)
        btn_track.clicked.connect(self.open_track)

        btn_hide = QPushButton("—")
        btn_hide.setToolTip("Sembunyikan ke System Tray")
        btn_hide.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_hide.setStyleSheet(btn_style)
        btn_hide.clicked.connect(self.hide)

        header.addWidget(self.btn_refresh)
        header.addWidget(btn_track)
        header.addWidget(btn_settings)
        header.addWidget(btn_hide)
        main_layout.addLayout(header)

        self.circle = CircularCountdown()
        main_layout.addWidget(self.circle, alignment=Qt.AlignmentFlag.AlignCenter)

        self.rows = {}
        for name in ["Subuh", "Zuhur", "Ashar", "Maghrib", "Isya"]:
            row_frame = QFrame()
            row_layout = QHBoxLayout(row_frame)
            row_layout.setContentsMargins(14, 6, 14, 6)

            lbl_name = QLabel(name)
            lbl_time = QLabel("--:--")

            row_layout.addWidget(lbl_name)
            row_layout.addStretch()
            row_layout.addWidget(lbl_time)

            main_layout.addWidget(row_frame)
            self.rows[name] = (row_frame, lbl_name, lbl_time)

        cal_card = QFrame()
        cal_card.setStyleSheet("""
            QFrame {
                background-color: rgba(2, 6, 23, 0.75);
                border: 1px solid rgba(56, 189, 248, 0.22);
                border-radius: 14px;
            }
        """)
        cal_layout = QHBoxLayout(cal_card)
        cal_layout.setContentsMargins(14, 10, 12, 10)
        cal_layout.setSpacing(8)

        cal_text_col = QVBoxLayout()
        cal_text_col.setSpacing(2)

        self.lbl_cal_mode = QLabel("🌙 KALENDER HIJRIAH")
        self.lbl_cal_mode.setStyleSheet("color: #38BDF8; font-family: 'Segoe UI'; font-size: 9px; font-weight: bold; letter-spacing: 1px; border: none; background: transparent;")

        self.lbl_cal_date = QLabel("Memuat tanggal...")
        self.lbl_cal_date.setStyleSheet("color: #F8FAFC; font-family: 'Segoe UI'; font-size: 12px; font-weight: bold; border: none; background: transparent;")

        cal_text_col.addWidget(self.lbl_cal_mode)
        cal_text_col.addWidget(self.lbl_cal_date)

        self.btn_switch_cal = QPushButton("⇄ Masehi")
        self.btn_switch_cal.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_switch_cal.setStyleSheet("""
            QPushButton {
                background-color: rgba(56, 189, 248, 0.15);
                color: #38BDF8;
                border: 1px solid rgba(56, 189, 248, 0.35);
                border-radius: 8px;
                font-family: 'Segoe UI';
                font-size: 10px;
                font-weight: bold;
                padding: 5px 9px;
            }
            QPushButton:hover { background-color: rgba(56, 189, 248, 0.28); color: #FFFFFF; }
        """)
        self.btn_switch_cal.clicked.connect(self.toggle_calendar_mode)

        cal_layout.addLayout(cal_text_col)
        cal_layout.addStretch()
        cal_layout.addWidget(self.btn_switch_cal)
        main_layout.addWidget(cal_card)

        outer.addWidget(self.container)

    def toggle_calendar_mode(self):
        self.show_hijri_calendar = not self.show_hijri_calendar
        self.update_calendar_card()

    def update_calendar_card(self):
        if self.show_hijri_calendar:
            info = self.hijri_info
            self.lbl_cal_mode.setText("🌙 KALENDER HIJRIAH")
            self.lbl_cal_date.setText(f"{info['day']} {info['month']} {info['year']}")
            self.btn_switch_cal.setText("⇄ Masehi")
        else:
            info = self.gregorian_info
            self.lbl_cal_mode.setText("📅 KALENDER MASEHI")
            self.lbl_cal_date.setText(f"{info['day']} {info['month']} {info['year']}")
            self.btn_switch_cal.setText("⇄ Hijriah")

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.drag_pos = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
            event.accept()

    def mouseMoveEvent(self, event):
        if event.buttons() == Qt.MouseButton.LeftButton:
            self.move(event.globalPosition().toPoint() - self.drag_pos)
            event.accept()

    def get_active_adzan_info(self):
        preset = self.config.get("adzan_preset", "Adzan Ahmad Al-Nafees")
        return ADZAN_ALADHAN_CDN.get(preset, {"url": "NONE", "muadzin": "Tanpa Suara"})

    def get_random_dalil(self, prayer_name=None):
        # Dalil khusus (waktu tertentu) hanya tampil saat waktu sholat tersebut;
        # dalil umum (waktu None) boleh tampil di waktu sholat mana pun.
        eligible = [i for i, d in enumerate(DALIL_SHOLAT) if d.get("waktu") in (None, prayer_name)]
        candidates = [i for i in eligible if i != self.last_dalil_index] or eligible
        chosen_idx = random.choice(candidates)
        self.last_dalil_index = chosen_idx
        return DALIL_SHOLAT[chosen_idx]

    def open_credits(self):
        CreditsDialog(self).exec()

    def open_track(self):
        TrackDialog(self).exec()

    def open_settings(self):
        dlg = SettingsDialog(
            self.config,
            on_save=self.save_config,
            on_test=lambda: self.trigger_lockdown(None),
            parent=self
        )
        dlg.exec()

    def trigger_lockdown(self, prayer_name):
        if self.lock_window is not None:
            return
        # Nama waktu di layar blokir mengikuti waktu sholat yang aktif sekarang (sumber: API)
        active_prayer = self.resolve_active_prayer_for_lock(prayer_name)
        adzan_info = self.get_active_adzan_info()
        self.lock_window = FullscreenLockdown(
            prayer_name=active_prayer,
            sub_title=self.config.get("lock_subtitle", ""),
            duration_minutes=self.config["lock_minutes"],
            adzan_url=adzan_info["url"],
            muadzin_name=adzan_info["muadzin"],
            dalil_item=self.get_random_dalil(active_prayer),
            on_finish=self.on_unlock,
            arabic_font=self.config.get("arabic_font", "Traditional Arabic")
        )

    def on_unlock(self):
        self.lock_window = None

    def current_prayer_state(self, now):
        """Menentukan status saat ini berdasarkan rentang sholat wajib.
        Mengembalikan (window_aktif, nama_sholat_berikutnya, waktu_berikutnya)."""
        yesterday = now.date() - datetime.timedelta(days=1)
        for w in self.prayer_windows_for(yesterday) + self.prayer_windows_for(now.date()):
            if w["start"] <= now < w["end"]:
                return w, None, None

        upcoming = []
        for day in (now.date(), now.date() + datetime.timedelta(days=1)):
            for name, p_time in self.daily_timings.get(day.isoformat(), {}).items():
                if p_time > now:
                    upcoming.append((p_time, name))
        if upcoming:
            next_time, next_name = min(upcoming)
        else:
            next_time, next_name = now + datetime.timedelta(hours=1), "Subuh"
        return None, next_name, next_time

    def update_data(self):
        now = datetime.datetime.now()
        today_key = now.strftime("%Y-%m-%d")
        tomorrow_date = now.date() + datetime.timedelta(days=1)
        tomorrow_key = tomorrow_date.strftime("%Y-%m-%d")

        if self.calendar_loaded_date != today_key:
            self.fetch_calendar_for_date(now.date())

        if today_key not in self.daily_timings:
            self.fetch_schedule_for_date(now.date())
            return
        if tomorrow_key not in self.daily_timings:
            self.fetch_schedule_for_date(tomorrow_date)

        if "Terbit" not in self.daily_extra.get(today_key, {}) and today_key not in self.extra_refreshed:
            # Cache lama belum punya waktu terbit/tengah malam: ambil ulang agar rentang Subuh & Isya benar
            self.extra_refreshed.add(today_key)
            self.fetch_schedule_for_date(now.date(), force=True)

        today_times = self.daily_timings[today_key]
        current_prayer = None
        next_time = None
        remind_mins = int(self.config.get("remind_minutes_before", 5))

        for name, p_time in today_times.items():
            _, _, lbl_time = self.rows[name]
            lbl_time.setText(p_time.strftime("%H:%M"))

            if remind_mins > 0:
                remind_target = p_time - datetime.timedelta(minutes=remind_mins)
                diff_rem = (now - remind_target).total_seconds()
                rem_key = f"{today_key}_{name}_rem_{remind_mins}"
                if 0 <= diff_rem <= 2 and rem_key not in self.reminded_today:
                    self.reminded_today.add(rem_key)
                    self.toast_window = PreAdzanToast(
                        name, remind_mins, p_time.strftime("%H:%M"),
                        duration_seconds=int(self.config.get("notif_duration_seconds", 5))
                    )

            diff = (now - p_time).total_seconds()
            key = f"{today_key}_{name}"
            if 0 <= diff <= 2 and key not in self.triggered_today:
                self.triggered_today.add(key)
                self.trigger_lockdown(name)

            if p_time <= now:
                current_prayer = name
            elif next_time is None:
                next_time = p_time

        active_window, next_name, next_start = self.current_prayer_state(now)
        if active_window is not None:
            current_prayer = active_window["name"]
            next_time = active_window["end"]
            ring_total = max(60, int((active_window["end"] - active_window["start"]).total_seconds()))
            caption = f"WAKTU {current_prayer.upper()}"
        else:
            current_prayer = None
            next_time = next_start
            ring_total = None
            caption = f"MENUNGGU {next_name.upper()}"

        for name, (frame, lbl_name, lbl_time) in self.rows.items():
            if name == current_prayer:
                frame.setStyleSheet("""
                    QFrame {
                        background-color: rgba(16, 185, 129, 0.18);
                        border-radius: 12px;
                        border: 1px solid rgba(16, 185, 129, 0.45);
                    }
                """)
                lbl_name.setStyleSheet("color: #FFFFFF; font-family: 'Segoe UI'; font-size: 12px; font-weight: bold; border: none; background: transparent;")
                lbl_time.setStyleSheet("color: #34D399; font-family: 'Consolas'; font-size: 13px; font-weight: bold; border: none; background: transparent;")
            else:
                frame.setStyleSheet("""
                    QFrame {
                        background-color: rgba(30, 41, 59, 0.55);
                        border-radius: 12px;
                        border: 1px solid rgba(255, 255, 255, 0.04);
                    }
                """)
                lbl_name.setStyleSheet("color: #94A3B8; font-family: 'Segoe UI'; font-size: 12px; font-weight: 600; border: none; background: transparent;")
                lbl_time.setStyleSheet("color: #E2E8F0; font-family: 'Consolas'; font-size: 13px; font-weight: bold; border: none; background: transparent;")

        remaining = max(0, int((next_time - now).total_seconds()))
        h, rem = divmod(remaining, 3600)
        m, s = divmod(rem, 60)

        if ring_total is not None:
            # Sedang dalam rentang sholat: ring mengikuti sisa waktu rentang tersebut
            ratio = remaining / ring_total
            color = "#10B981" if ratio > 0.5 else ("#F59E0B" if ratio > 0.25 else "#EF4444")
        else:
            # Menunggu sholat berikutnya: ring mengikuti jendela peringatan
            window_sec = max(60, self.config["ring_window_minutes"] * 60)
            if remaining >= window_sec:
                ratio = 1.0
                color = "#10B981"
            else:
                ratio = remaining / window_sec
                color = "#F59E0B" if ratio > 0.25 else "#EF4444"

        self.circle.update_state(
            progress=max(0.0, min(1.0, ratio)),
            prayer_name=current_prayer or next_name,
            countdown_str=f"{h:02d}:{m:02d}:{s:02d}",
            now_str=now.strftime("%H:%M:%S"),
            color_hex=color,
            label_text=caption
        )


if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setQuitOnLastWindowClosed(False)
    ic = app_icon()
    if ic is not None:
        app.setWindowIcon(ic)
    widget = ModernSholatWidget()
    widget.show()
    sys.exit(app.exec())