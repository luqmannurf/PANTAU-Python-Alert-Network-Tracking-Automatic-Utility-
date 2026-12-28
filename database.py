import sqlite3
import time

# Kita naikkan toleransi antreannya menjadi 20 detik (defaultnya hanya 5 detik)
DB_NAME = 'cctv_monitoring.db'
TIMEOUT_SECS = 20

def get_connection():
    # Fungsi bantuan agar semua koneksi otomatis memakai aturan timeout
    conn = sqlite3.connect(DB_NAME, timeout=TIMEOUT_SECS)
    
    # === SOLUSI ANTI DATABASE LOCKED (WAL MODE) ===
    # Mengizinkan proses Read (Dashboard) & Write (Monitor Ping) terjadi secara bersamaan!
    try:
        conn.execute('PRAGMA journal_mode=WAL;')
        conn.execute('PRAGMA synchronous=NORMAL;')
    except Exception as e:
        print(f"Warning saat set PRAGMA: {e}")
    # ==============================================
    
    return conn

def init_db():
    conn = get_connection()
    cursor = conn.cursor()
    
    # 1. Tabel Devices
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS devices (
            ip_address TEXT PRIMARY KEY,
            site_name TEXT NOT NULL
        )
    ''')
    
    # --- FITUR MIGRASI: Tambah kolom kategori jika belum ada (Data aman) ---
    cursor.execute("PRAGMA table_info(devices)")
    columns = [column[1] for column in cursor.fetchall()]
    if 'kategori' not in columns:
        cursor.execute("ALTER TABLE devices ADD COLUMN kategori TEXT DEFAULT 'CCTV'")
        conn.commit()
        
    # --- FITUR MIGRASI BARU: Tambah kolom latency jika belum ada (Data aman) ---
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS cctv_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            waktu TEXT NOT NULL,
            ip_address TEXT NOT NULL,
            site_name TEXT NOT NULL,
            status INTEGER NOT NULL
        )
    ''')
    
    cursor.execute("PRAGMA table_info(cctv_logs)")
    columns_logs = [column[1] for column in cursor.fetchall()]
    if 'latency' not in columns_logs:
        cursor.execute("ALTER TABLE cctv_logs ADD COLUMN latency REAL DEFAULT 0.0")
        conn.commit()
    
    # Memasukkan data bawaan HANYA JIKA database masih benar-benar kosong
    cursor.execute("SELECT COUNT(*) FROM devices")
    if cursor.fetchone()[0] == 0:
        default_devices = [
            ("172.16.200.17", "CCTV ROM"),
            ("172.16.200.16", "CCTV Timbangan - View Operator"),
            ("172.16.200.15", "CCTV ROM 1"),
            ("172.16.200.14", "CCTV Crusher Area"),
            ("172.16.200.13", "CCTV Crusher"),
            ("172.16.200.18", "CCTV Stockpile"),
            ("172.16.200.20", "CCTV Chute"),
            ("172.16.200.19", "CCTV Fuel-WH-WS"),
            ("172.16.200.30", "CCTV CV2-CV3"),
            ("172.16.200.31", "CCTV CV2-CV1"),
            ("172.16.200.32", "CCTV CV1-CV2"),
            ("172.16.200.33", "CCTV CV3 Stockpile 1"),
            ("172.16.200.34", "CCTV CV3 Stockpile 2"),
            ("172.16.200.35", "CCTV CV3-CV2"),
            ("172.16.200.170", "CCTV Timbangan View Samping"),
            ("172.16.200.37", "CCTV Feeder"),
            ("172.16.200.172", "CCTV Timbangan View Vessel"),
            ("172.16.200.39", "CCTV Office External"), 
            ("172.16.200.12", "CCTV Office Area"),
            ("172.16.200.11", "Site Barging Chute - Panel Box FO"),
            ("172.16.201.15", "Server QNAP (Tujuan Qsync)")
        ]
        # Memasukkan data default beserta kategori 'CCTV' (kecuali Server QNAP yang diset 'Server')
        for ip, site in default_devices:
            kat = "Server" if "Server" in site else "CCTV"
            cursor.execute("INSERT OR IGNORE INTO devices (ip_address, site_name, kategori) VALUES (?, ?, ?)", (ip, site, kat))
        conn.commit()
        
    conn.close()

def get_devices():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT ip_address, site_name, kategori FROM devices")
    devices = [{"ip": row[0], "site": row[1], "kategori": row[2] if row[2] else "CCTV"} for row in cursor.fetchall()]
    conn.close()
    return devices

def add_device(ip, site, kategori="CCTV"):
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("INSERT INTO devices (ip_address, site_name, kategori) VALUES (?, ?, ?)", (ip, site, kategori))
        conn.commit()
        conn.close()
        return True
    except sqlite3.IntegrityError:
        return False 

def delete_device(ip):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM devices WHERE ip_address = ?", (ip,))
    conn.commit()
    conn.close()

def insert_log(ip, site, status, latency=0.0):
    # === SISTEM RETRY (Darurat jika masih apes kena lock) ===
    max_retries = 3
    for attempt in range(max_retries):
        try:
            conn = get_connection()
            cursor = conn.cursor()
            waktu_sekarang = time.strftime('%Y-%m-%d %H:%M:%S')
            cursor.execute(
                "INSERT INTO cctv_logs (waktu, ip_address, site_name, status, latency) VALUES (?, ?, ?, ?, ?)",
                (waktu_sekarang, ip, site, status, latency)
            )
            conn.commit()
            conn.close()
            break # Berhasil, keluar dari loop retry
        except sqlite3.OperationalError as e:
            if "locked" in str(e) and attempt < max_retries - 1:
                time.sleep(0.5) # Tunggu setengah detik lalu coba lagi
            else:
                pass # Relakan log detik ini jika memang sistem sedang super padat