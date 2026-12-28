import time
import datetime
import requests
from ping3 import ping
import database
from concurrent.futures import ThreadPoolExecutor

NOMOR_WA_TUJUAN = "6288211172254"

# State Management (Memory)
status_terakhir = {}
waktu_alert_terakhir = {}  # Mencatat kapan terakhir kali WA error dikirim untuk IP tertentu
tanggal_laporan_terakhir = None # Mencatat agar laporan pagi tidak terkirim dua kali

# Konfigurasi Cerdas
COOLDOWN_MENIT = 15  # Tunggu 15 menit sebelum mengirim reminder WA jika alat masih mati
JAM_DAILY_BRIEF = 8  # Jam berapa laporan harian dikirim (Format 24 jam)

def kirim_wa(pesan):
    url = "http://localhost:3000/send"
    payload = {
        'target': NOMOR_WA_TUJUAN, 
        'message': pesan
    }
    try:
        requests.post(url, json=payload, timeout=5)
    except Exception as e:
        print(f"Gagal mengirim WA lokal: {e}")

def cek_dan_kirim_daily_brief():
    global tanggal_laporan_terakhir
    sekarang = datetime.datetime.now()
    hari_ini = sekarang.strftime("%Y-%m-%d")
    
    # Jika sekarang jam 8 pagi DAN laporan belum dikirim hari ini
    if sekarang.hour == JAM_DAILY_BRIEF and tanggal_laporan_terakhir != hari_ini:
        print("\n[INFO] Menyusun Laporan Pagi (Daily Brief)...")
        cctv_list = database.get_devices()
        
        if not cctv_list:
            return
            
        up_count = 0
        down_count = 0
        down_sites = []
        
        for dev in cctv_list:
            ip = dev['ip']
            # Default anggap UP jika belum pernah dicek
            status = status_terakhir.get(ip, 1) 
            if status == 1:
                up_count += 1
            else:
                down_count += 1
                down_sites.append(dev['site'])
                
        # Susun Format Pesan Laporan Pagi
        pesan = f"📊 *DAILY BRIEF SENTRY*\nTanggal: {sekarang.strftime('%d %B %Y')}\n\n"
        pesan += f"Total Aset Dipantau: {len(cctv_list)}\n"
        pesan += f"🟢 ONLINE: {up_count}\n"
        pesan += f"🔴 OFFLINE: {down_count}\n"
        
        if down_count > 0:
            pesan += "\n*⚠️ Rincian Perangkat Down:*\n"
            for s in down_sites:
                pesan += f"- {s}\n"
            pesan += "\nMohon tim IT segera menjadwalkan pengecekan."
        else:
            pesan += "\n*Semua infrastruktur terpantau NORMAL & AMAN.* Mantap! 👍"
            
        kirim_wa(pesan)
        print("✅ [WA SENT] Laporan Pagi Berhasil Dikirim!")
        
        # Kunci agar tidak terkirim lagi di menit berikutnya pada jam 8
        tanggal_laporan_terakhir = hari_ini

def check_single_cctv(cctv):
    ip = cctv["ip"]
    site = cctv["site"]
    
    # Ping perangkat dan dapatkan nilai waktu respons
    response = ping(ip, timeout=2)
    
    # Jika sukses, response akan berisi nilai float dalam detik
    if response is not None and response is not False:
        current_status = 1
        latency_ms = round(response * 1000, 2) # Ubah ke milidetik (ms)
    else:
        current_status = 0
        latency_ms = 0.0
        
    prev_status = status_terakhir.get(ip, 1)
    
    # LOGIKA 1: PERANGKAT BARU SAJA MATI
    if current_status == 0 and prev_status == 1:
        pesan = f"🚨 *NOTIFIKASI DOWNTIME*\n\nSite: {site}\nIP: {ip}\nStatus: OFFLINE (RTO)\nWaktu: {time.strftime('%H:%M:%S')}"
        kirim_wa(pesan)
        print(f"❌ [WA SENT] {site} is DOWN")
        
        # Catat waktu alert ini dikirim
        waktu_alert_terakhir[ip] = time.time()
        
    # LOGIKA 2: PERANGKAT MASIH MATI (FITUR REMINDER ANTI-SPAM)
    elif current_status == 0 and prev_status == 0:
        last_alert = waktu_alert_terakhir.get(ip, 0)
        selisih_waktu = time.time() - last_alert
        
        # Jika sudah lewat batas cooldown (misal 15 menit), kirim reminder
        if selisih_waktu >= (COOLDOWN_MENIT * 60):
            pesan = f"⚠️ *REMINDER ESKALASI*\n\nSite: {site}\nIP: {ip}\nStatus: *Masih OFFLINE*\nDurasi Mati: > {COOLDOWN_MENIT} Menit.\n\nMohon atensi tim di lapangan."
            kirim_wa(pesan)
            print(f"⚠️ [WA REMINDER SENT] {site} masih DOWN")
            
            # Reset timer agar menunggu 15 menit lagi untuk reminder selanjutnya
            waktu_alert_terakhir[ip] = time.time()

    # LOGIKA 3: PERANGKAT BARU SAJA HIDUP (RECOVERY)
    elif current_status == 1 and prev_status == 0:
        pesan = f"✅ *NOTIFIKASI RECOVERY*\n\nSite: {site}\nIP: {ip}\nStatus: ONLINE (UP)\nLatency: {latency_ms} ms\nWaktu: {time.strftime('%H:%M:%S')}"
        kirim_wa(pesan)
        print(f"✅ [WA SENT] {site} is UP")
        
        # Bersihkan timer memori karena alat sudah hidup
        if ip in waktu_alert_terakhir:
            del waktu_alert_terakhir[ip]

    # Simpan status ke memori dan database (tambahkan latency)
    status_terakhir[ip] = current_status
    database.insert_log(ip, site, current_status, latency_ms)

def check_and_log():
    waktu_sekarang = time.strftime('%Y-%m-%d %H:%M:%S')
    cctv_list = database.get_devices()
    
    if not cctv_list:
        print("[WARN] Tidak ada perangkat di database untuk dicek.")
        return

    print(f"\n[INFO] Mengecek {len(cctv_list)} perangkat pada {waktu_sekarang}...")
    
    # Cek apakah waktunya kirim laporan pagi
    cek_dan_kirim_daily_brief()
    
    with ThreadPoolExecutor(max_workers=20) as executor:
        executor.map(check_single_cctv, cctv_list)

if __name__ == '__main__':
    database.init_db()
    print("==================================================")
    print("🛡️ SENTRY PING ENGINE AKTIF")
    print("Mode: Anti-Spam (15 Menit) & Daily Brief (08:00)")
    print("==================================================")
    
    try:
        while True:
            start_time = time.time()
            check_and_log()
            execution_time = time.time() - start_time
            sleep_time = max(0, 60 - execution_time)
            time.sleep(sleep_time)
    except KeyboardInterrupt:
        print("\nSistem dihentikan oleh user.")