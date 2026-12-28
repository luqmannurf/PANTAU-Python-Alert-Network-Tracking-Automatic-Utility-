import sqlite3
import pandas as pd
import streamlit as st
import time
import plotly.express as px
import plotly.graph_objects as go
import database
import io
import cv2
import urllib.parse
import math
from PIL import Image, ImageDraw
from streamlit_autorefresh import st_autorefresh
from streamlit_image_coordinates import streamlit_image_coordinates

# 1. KONFIGURASI HALAMAN UTAMA
st.set_page_config(
    page_title="PANTAU | Command Center", 
    page_icon="💠", 
    layout="wide",
    initial_sidebar_state="collapsed"
)

# 2. INJEKSI KUSTOM CSS (CYBER-GLASSMORPHISM THEME)
st.markdown("""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;500;600;700;800&display=swap');
    
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    header {visibility: hidden;}
    
    html, body, [class*="css"] {
        font-family: 'Outfit', sans-serif !important;
    }
    
    /* Background Mesh Gradient Gelap & Elegan */
    .stApp { 
        background-color: #0b0f19;
        background-image: 
            radial-gradient(at 0% 0%, rgba(30, 58, 138, 0.2) 0px, transparent 50%),
            radial-gradient(at 100% 0%, rgba(139, 92, 246, 0.15) 0px, transparent 50%),
            radial-gradient(at 100% 100%, rgba(16, 185, 129, 0.1) 0px, transparent 50%);
        background-attachment: fixed;
        color: #e2e8f0;
    }

    /* Override Tab Streamlit ke Tema Gelap */
    .stTabs [data-baseweb="tab-list"] { gap: 15px; background-color: transparent; }
    .stTabs [data-baseweb="tab"] { 
        height: 45px; 
        padding: 10px 20px; 
        border-radius: 10px;
        font-weight: 600;
        color: #94a3b8;
        background: rgba(255, 255, 255, 0.03);
        border: 1px solid rgba(255, 255, 255, 0.05);
        backdrop-filter: blur(10px);
    }
    .stTabs [aria-selected="true"] {
        background: rgba(99, 102, 241, 0.15) !important;
        color: #818cf8 !important;
        border: 1px solid rgba(99, 102, 241, 0.3) !important;
        box-shadow: 0 0 15px rgba(99, 102, 241, 0.2);
    }

    /* Efek Kaca (Glassmorphism Panel) */
    .glass-panel {
        background: rgba(15, 23, 42, 0.6);
        backdrop-filter: blur(16px);
        -webkit-backdrop-filter: blur(16px);
        border-radius: 24px;
        padding: 24px;
        box-shadow: 0 4px 30px rgba(0, 0, 0, 0.3);
        border: 1px solid rgba(255, 255, 255, 0.07);
        height: 100%;
        position: relative;
        overflow: hidden;
    }
    
    /* Cahaya tipis di atas panel kaca */
    .glass-panel::before {
        content: ""; position: absolute; top: 0; left: 0; right: 0; height: 1px;
        background: linear-gradient(90deg, transparent, rgba(255,255,255,0.2), transparent);
    }
    
    .panel-header {
        display: flex; justify-content: space-between; align-items: center;
        margin-bottom: 20px; padding-bottom: 15px;
        border-bottom: 1px solid rgba(255, 255, 255, 0.05);
    }
    .panel-title { font-size: 18px; font-weight: 700; color: #f8fafc; margin: 0; letter-spacing: 0.5px;}
    
    /* Teks Neon Kustom */
    .neon-text {
        background: linear-gradient(to right, #38bdf8, #818cf8, #c084fc);
        -webkit-background-clip: text; -webkit-text-fill-color: transparent;
        font-weight: 800; font-size: 32px; letter-spacing: 1px;
    }

    /* Animasi Lampu Radar/Ping */
    @keyframes pulse-green {
        0% { box-shadow: 0 0 0 0 rgba(16, 185, 129, 0.7); }
        70% { box-shadow: 0 0 0 6px rgba(16, 185, 129, 0); }
        100% { box-shadow: 0 0 0 0 rgba(16, 185, 129, 0); }
    }
    @keyframes pulse-red {
        0% { box-shadow: 0 0 0 0 rgba(239, 68, 68, 0.7); }
        70% { box-shadow: 0 0 0 8px rgba(239, 68, 68, 0); }
        100% { box-shadow: 0 0 0 0 rgba(239, 68, 68, 0); }
    }
    .dot-up {
        width: 10px; height: 10px; background-color: #10b981; border-radius: 50%; display: inline-block; animation: pulse-green 2s infinite;
    }
    .dot-down {
        width: 10px; height: 10px; background-color: #ef4444; border-radius: 50%; display: inline-block; animation: pulse-red 1.5s infinite;
    }
    
    /* Item List Perangkat bergaya Cyber */
    .cyber-list-item {
        background: rgba(255, 255, 255, 0.02);
        border: 1px solid rgba(255, 255, 255, 0.04);
        border-radius: 12px; padding: 16px; margin-bottom: 12px;
        transition: all 0.3s ease;
    }
    .cyber-list-item:hover {
        background: rgba(255, 255, 255, 0.05);
        transform: scale(1.01);
        border-color: rgba(99, 102, 241, 0.3);
        box-shadow: 0 0 15px rgba(99, 102, 241, 0.1);
    }
    </style>
""", unsafe_allow_html=True)

# ==========================================
# FUNGSI POP-UP CAMERA (LIVE PREVIEW)
# ==========================================
@st.dialog("📡 Live Preview Kamera", width="large")
def buka_kamera_cctv(ip_address, site_name):
    st.markdown(f"### {site_name}")
    st.caption(f"Target IP: `{ip_address}` | Protocol: RTSP")
    
    cctv_user = "admin"
    cctv_pass = "n3t49mb55r" 
    safe_pass = urllib.parse.quote(cctv_pass)
    rtsp_link = f"rtsp://{cctv_user}:{safe_pass}@{ip_address}:554/Streaming/Channels/101"
    
    frame_placeholder = st.empty()
    stop_button = st.button("⏹️ Tutup Preview", type="primary", key=f"stop_{ip_address}")
    
    if not stop_button:
        try:
            cap = cv2.VideoCapture(rtsp_link)
            if not cap.isOpened():
                st.error(f"Gagal terhubung ke Kamera ({ip_address}). Pastikan jaringan aman.")
                return
                
            st.info("Koneksi video berjalan... (Klik 'Tutup Preview' untuk menghentikan)")
            while not stop_button:
                ret, frame = cap.read()
                if not ret:
                    st.warning("Video stream terputus.")
                    break
                frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                frame_placeholder.image(frame, channels="RGB", use_container_width=True)
            cap.release()
        except Exception as e:
            st.error(f"Terjadi kesalahan teknis: {e}")

# Inisialisasi Database
try:
    database.init_db()
except Exception as e:
    st.error(f"Error inisialisasi database: {e}")
    st.stop()

# Cache data loading to speed up tab switching
@st.cache_data(ttl=60)
def load_data():
    conn = database.get_connection()
    query = "SELECT * FROM cctv_logs"
    df = pd.read_sql(query, conn)
    conn.close()
    return df

@st.cache_data(ttl=60)
def load_devices():
    return database.get_devices()

try:
    data = load_data()
    current_devices = load_devices()
    kategori_map = {d["ip"]: d.get("kategori", "CCTV") for d in current_devices}
    if not data.empty:
        data['kategori'] = data['ip_address'].map(kategori_map).fillna('CCTV')
except Exception as e:
    st.error(f"Terjadi kesalahan memuat data: {e}")
    st.stop()

# Header Dashboard (Logo Cyber)
col_logo, col_title = st.columns([1, 15])
with col_title:
    st.markdown("""
<div style="display: flex; align-items: center; gap: 15px; margin-bottom: 25px; margin-top: 15px;">
<div style="font-size: 38px; filter: drop-shadow(0px 0px 10px rgba(56, 189, 248, 0.8));">💠</div>
<h2 class="neon-text" style="margin:0;">PANTAU</h2>
<div style='font-weight:400; font-size:13px; color:#94a3b8; border-left: 1px solid #334155; padding-left: 15px; margin-left: 5px; text-transform: uppercase; letter-spacing: 2px;'>Intelligent Network Operations Center</div>
</div>
""", unsafe_allow_html=True)

# TAB MENU
tab_monitor, tab_map, tab_wall, tab_settings = st.tabs([
    "💠 COMMAND CENTER", 
    "🗺️ TACTICAL MAP", 
    "🎛️ VIDEO WALL", 
    "⚙️ SYSTEM CONFIG"
])

# ==========================================
# TAB 1: EXECUTIVE SLA OVERVIEW
# ==========================================
with tab_monitor:
    st_autorefresh(interval=60000, key="data_refresh_monitor")
    
    total_devices = len(current_devices)
    
    if data.empty:
        st.warning("Menunggu data log terkumpul. Menampilkan daftar perangkat saat ini.")
        laporan_summary = []
        for dev in current_devices:
            laporan_summary.append({
                "Site": dev['site'], "IP": dev['ip'], "SLA": 0.0, "Ping": 0.0, 
                "Online": False, "Kategori": dev['kategori'], "Up_m": 0, "Down_m": 0
            })
        online_count = 0
        offline_count = total_devices
        global_sla = 0.0
        avg_ping = 0.0
    else:
        # Perbaikan 1: Menghitung status berdasarkan SEMUA perangkat yang terdaftar (termasuk yang baru)
        latest_logs = data.sort_values(by='waktu').drop_duplicates(subset=['ip_address'], keep='last')
        status_dict = dict(zip(latest_logs['ip_address'], latest_logs['status']))
        ping_dict = dict(zip(latest_logs['ip_address'], latest_logs['latency']))
        
        online_count = 0
        offline_count = 0
        laporan_summary = []
        
        for dev in current_devices:
            ip = dev['ip']
            site = dev['site']
            kat = dev['kategori']
            
            # Cek apakah device ini sudah ada log-nya
            site_data = data[data['ip_address'] == ip]
            
            if not site_data.empty:
                total_c = len(site_data)
                up_c = len(site_data[site_data['status'] == 1])
                down_c = total_c - up_c
                sla = (up_c / total_c) * 100 if total_c > 0 else 0
                is_on = status_dict.get(ip, 0) == 1
                lat = ping_dict.get(ip, 0.0)
            else:
                # Perbaikan 3: Jika alat baru belum di-ping, set default 0/Offline
                sla = 0.0
                up_c = 0
                down_c = 0
                is_on = False
                lat = 0.0
                
            if is_on:
                online_count += 1
            else:
                offline_count += 1
                
            laporan_summary.append({
                "Site": site, "IP": ip, "SLA": sla, "Ping": lat, "Online": is_on, "Kategori": kat, 
                "Up_m": up_c, "Down_m": down_c
            })
            
        total_checks_all = len(data)
        uptime_checks_all = len(data[data['status'] == 1])
        global_sla = (uptime_checks_all / total_checks_all * 100) if total_checks_all > 0 else 0
        avg_ping = latest_logs['latency'].mean() if 'latency' in latest_logs.columns else 0

    val_offline = f"<span style='color:#f87171'>{offline_count}</span> <span style='font-size:16px; color:#64748b'>/ {online_count} UP</span>"
    val_ping = f"{avg_ping:.1f} <span style='font-size:16px; color:#64748b'>ms</span>"
    val_sla = f"<span style='color: {'#4ade80' if global_sla >= 98 else '#facc15'};'>{global_sla:.2f}%</span>"

    # --- SCORECARD ATAS (GLASSMORPHISM CARDS) ANTI ERROR SPASI ---
    kpi_html = '<div style="display: flex; gap: 20px; margin-bottom: 30px; flex-wrap: wrap;">'
    
    kpi_html += '<div class="glass-panel" style="flex: 1; min-width: 200px; padding: 25px; border-bottom: 3px solid #3b82f6;">'
    kpi_html += '<div style="font-size: 12px; font-weight: 600; color: #94a3b8; text-transform: uppercase; letter-spacing: 1px;">Total Assets</div>'
    kpi_html += f'<div style="font-size: 40px; font-weight: 700; color: #f8fafc; margin: 5px 0; text-shadow: 0 0 15px #3b82f640;">{total_devices}</div>'
    kpi_html += '<div style="font-size: 11px; color: #64748b; font-weight: 400;">All Registered Nodes</div>'
    kpi_html += '<div style="position: absolute; right: 15px; top: 20px; font-size: 24px; opacity: 0.8; filter: drop-shadow(0 0 5px #3b82f6);">🖥️</div></div>'
    
    kpi_html += '<div class="glass-panel" style="flex: 1; min-width: 200px; padding: 25px; border-bottom: 3px solid #ef4444;">'
    kpi_html += '<div style="font-size: 12px; font-weight: 600; color: #94a3b8; text-transform: uppercase; letter-spacing: 1px;">Critical Down</div>'
    kpi_html += f'<div style="font-size: 40px; font-weight: 700; color: #f8fafc; margin: 5px 0; text-shadow: 0 0 15px #ef444440;">{val_offline}</div>'
    kpi_html += '<div style="font-size: 11px; color: #64748b; font-weight: 400;">Requires Immediate Action</div>'
    kpi_html += '<div style="position: absolute; right: 15px; top: 20px; font-size: 24px; opacity: 0.8; filter: drop-shadow(0 0 5px #ef4444);">⚠️</div></div>'
    
    kpi_html += '<div class="glass-panel" style="flex: 1; min-width: 200px; padding: 25px; border-bottom: 3px solid #8b5cf6;">'
    kpi_html += '<div style="font-size: 12px; font-weight: 600; color: #94a3b8; text-transform: uppercase; letter-spacing: 1px;">Network Latency</div>'
    kpi_html += f'<div style="font-size: 40px; font-weight: 700; color: #f8fafc; margin: 5px 0; text-shadow: 0 0 15px #8b5cf640;">{val_ping}</div>'
    kpi_html += '<div style="font-size: 11px; color: #64748b; font-weight: 400;">Average Response Time</div>'
    kpi_html += '<div style="position: absolute; right: 15px; top: 20px; font-size: 24px; opacity: 0.8; filter: drop-shadow(0 0 5px #8b5cf6);">⚡</div></div>'
    
    kpi_html += '<div class="glass-panel" style="flex: 1; min-width: 200px; padding: 25px; border-bottom: 3px solid #10b981;">'
    kpi_html += '<div style="font-size: 12px; font-weight: 600; color: #94a3b8; text-transform: uppercase; letter-spacing: 1px;">Global SLA</div>'
    kpi_html += f'<div style="font-size: 40px; font-weight: 700; color: #f8fafc; margin: 5px 0; text-shadow: 0 0 15px #10b98140;">{val_sla}</div>'
    kpi_html += '<div style="font-size: 11px; color: #64748b; font-weight: 400;">Target: 99.00%</div>'
    kpi_html += '<div style="position: absolute; right: 15px; top: 20px; font-size: 24px; opacity: 0.8; filter: drop-shadow(0 0 5px #10b981);">🎯</div></div>'
    
    kpi_html += '</div>'
    st.markdown(kpi_html, unsafe_allow_html=True)
    
    # --- DUA KOLOM UTAMA BAWAH ---
    col_left, col_right = st.columns([1.6, 1])
    
    # PANEL KIRI: Data Terperinci (Cyber List)
    with col_left:
        st.markdown('<div class="glass-panel" style="padding: 0;">', unsafe_allow_html=True)
        st.markdown('<div style="padding: 24px 24px 10px 24px; border-bottom: 1px solid rgba(255,255,255,0.05); display: flex; justify-content: space-between;"><h3 style="margin:0; font-size:16px; color:#f8fafc; font-weight:600;">📡 Live Node Status</h3><span style="font-size:11px; background:rgba(16,185,129,0.1); color:#34d399; padding:4px 10px; border-radius:4px; border:1px solid rgba(16,185,129,0.2);"><span class="dot-up" style="width:6px; height:6px; margin-right:4px;"></span>REAL-TIME SYNC</span></div>', unsafe_allow_html=True)
        
        st.markdown('<div style="padding: 20px; max-height: 550px; overflow-y: auto;">', unsafe_allow_html=True)
        
        for item in sorted(laporan_summary, key=lambda x: x['SLA']):
            if item['SLA'] >= 98:
                sla_color = "#34d399" # Emerald
            elif item['SLA'] >= 90:
                sla_color = "#fbbf24" # Amber
            else:
                sla_color = "#f87171" # Red
                
            status_anim = "dot-up" if item['Online'] else "dot-down"
            status_text = "ONLINE" if item['Online'] else "OFFLINE"
            status_color = "#34d399" if item['Online'] else "#f87171"
            
            list_html = '<div class="cyber-list-item"><div style="display: flex; justify-content: space-between; align-items: center;"><div style="flex: 1;">'
            list_html += f'<div style="font-weight: 600; color: #f8fafc; font-size: 15px; display: flex; align-items: center; gap: 10px;">{item["Site"]} <span style="font-size: 9px; font-weight:700; letter-spacing:1px; background: rgba(255,255,255,0.1); color: #cbd5e1; padding: 2px 6px; border-radius: 4px;">{item["Kategori"]}</span></div>'
            list_html += f'<div style="font-size: 12px; color: #64748b; margin-top: 6px; font-family: monospace;">{item["IP"]} // PING: {item["Ping"]}ms</div>'
            list_html += f'<div style="width: 70%; background: rgba(0,0,0,0.5); height: 4px; border-radius: 4px; margin-top: 8px; overflow: hidden; border: 1px solid rgba(255,255,255,0.05);"><div style="width: {item["SLA"]}%; background: {sla_color}; height: 100%; box-shadow: 0 0 10px {sla_color};"></div></div></div>'
            list_html += f'<div style="text-align: right; display: flex; flex-direction: column; align-items: flex-end; gap: 8px; padding-right: 10px;"><div style="font-size: 18px; font-weight: 700; color: {sla_color}; font-family: monospace;">{item["SLA"]:.2f}%</div><div style="font-size: 11px; font-weight: 700; color: {status_color}; letter-spacing: 1px; display: flex; align-items: center; gap: 6px;"><span class="{status_anim}"></span> {status_text}</div></div></div></div>'
            
            col_text, col_btn = st.columns([7, 1])
            with col_text:
                st.markdown(list_html, unsafe_allow_html=True)
            with col_btn:
                st.write("")
                st.write("")
                if item['Kategori'] == "CCTV" and item['Online']:
                     if st.button("👁️", key=f"btn_vid_{item['IP']}", help="Akses Stream Kamera", use_container_width=True):
                         buka_kamera_cctv(item['IP'], item['Site'])
        
        st.markdown('</div></div>', unsafe_allow_html=True)

    # PANEL KANAN: Visualisasi (Dark Plotly)
    with col_right:
        # Donut Chart
        st.markdown('<div class="glass-panel" style="margin-bottom: 20px;">', unsafe_allow_html=True)
        st.markdown('<h3 style="margin:0 0 15px 0; font-size:15px; color:#f8fafc; font-weight:600;">📊 Node Distribution</h3>', unsafe_allow_html=True)
        
        labels = ['Online Nodes', 'Offline Nodes']
        values = [online_count, offline_count]
        colors = ['#10b981', '#ef4444'] 

        fig_donut = go.Figure(data=[go.Pie(
            labels=labels, values=values, hole=.75,
            marker_colors=colors, textinfo='none', 
            hoverinfo='label+percent+value'
        )])
        fig_donut.update_layout(
            showlegend=True, 
            legend=dict(orientation="h", yanchor="bottom", y=-0.2, xanchor="center", x=0.5, font=dict(color="#cbd5e1")),
            margin=dict(t=0, b=0, l=0, r=0), height=220,
            paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)',
            annotations=[dict(text=f"<span style='font-size:32px; font-weight:700; color:#f8fafc;'>{global_sla:.1f}%</span><br><span style='font-size:11px; color:#64748b;'>AVG SLA</span>", x=0.5, y=0.5, showarrow=False)]
        )
        st.plotly_chart(fig_donut, use_container_width=True)
        st.markdown('</div>', unsafe_allow_html=True)
        
        # Line Chart (Neon Spline)
        st.markdown('<div class="glass-panel">', unsafe_allow_html=True)
        st.markdown('<h3 style="margin:0 0 5px 0; font-size:15px; color:#f8fafc; font-weight:600;">📈 Latency Telemetry</h3>', unsafe_allow_html=True)
        
        if not data.empty and 'latency' in data.columns:
            recent_trend = data.groupby('waktu')['latency'].mean().reset_index().tail(25)
            fig_line = px.area(recent_trend, x='waktu', y='latency', color_discrete_sequence=['#818cf8'])
            fig_line.update_traces(line_shape='spline', mode='lines', fillcolor='rgba(129, 140, 248, 0.1)', line=dict(width=3))
            fig_line.update_layout(
                xaxis_title=None, yaxis_title="Ping (ms)",
                margin=dict(t=10, b=10, l=0, r=0), height=220, showlegend=False,
                paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)',
                font=dict(color="#64748b")
            )
            fig_line.update_yaxes(gridcolor='rgba(255,255,255,0.05)', zerolinecolor='rgba(255,255,255,0.1)')
            fig_line.update_xaxes(showgrid=False, showticklabels=False)
            st.plotly_chart(fig_line, use_container_width=True)
        st.markdown('</div>', unsafe_allow_html=True)

# ==========================================
# TAB 2: PETA INTERAKTIF 
# ==========================================
with tab_map:
    st_autorefresh(interval=60000, key="data_refresh_map")
    st.markdown('<div class="glass-panel">', unsafe_allow_html=True)
    st.subheader("🗺️ Tactical Map Overlay")
    st.write("Klik pada titik indikator di peta satelit untuk mengakses *Live Feed* kamera pada sektor tersebut.")
    
    MAP_COORDINATES = {
        "172.16.200.16": (284, 868),  
        "172.16.200.13": (394, 649),  
        "172.16.200.20": (444, 142),  
        "172.16.200.12": (444, 215),  
        "172.16.200.39": (423, 240),  
        "172.16.200.33": (417, 328),  
        "172.16.200.31": (342, 442),  
        "172.16.200.32": (334, 600),  
        "172.16.200.19": (429, 380),  
    }

    try:
        original_img = Image.open("peta_site.jpg").convert("RGBA")
        TARGET_WIDTH = 800
        w_percent = (TARGET_WIDTH / float(original_img.size[0]))
        h_size = int((float(original_img.size[1]) * float(w_percent)))
        base_img = original_img.resize((TARGET_WIDTH, h_size), Image.Resampling.LANCZOS)
        
        draw = ImageDraw.Draw(base_img)
        
        if not data.empty:
            latest_logs = data.sort_values(by='waktu').drop_duplicates(subset=['ip_address'], keep='last')
            status_dict = dict(zip(latest_logs['ip_address'], latest_logs['status']))
        else:
            status_dict = {}

        radius = 12 
        for ip, (x, y) in MAP_COORDINATES.items():
            status = status_dict.get(ip, 1) 
            warna = (16, 185, 129, 255) if status == 1 else (239, 68, 68, 255)
            
            draw.ellipse((x-radius, y-radius, x+radius, y+radius), fill=warna, outline=(255,255,255,255), width=2)
            draw.ellipse((x-3, y-3, x+3, y+3), fill=(255,255,255,255))

        col_map1, col_map2 = st.columns([3, 1])
        with col_map1:
            clicked = streamlit_image_coordinates(base_img, key="site_map")
            
        with col_map2:
            st.info("💡 **Mode Kalibrasi Koordinat**\n\nCentang kotak di bawah, lalu klik area manapun di peta untuk mendapatkan koordinat (X, Y).")
            mode_kalibrasi = st.checkbox("🔍 Aktifkan Mode Kalibrasi")
            
            if clicked:
                click_x, click_y = clicked["x"], clicked["y"]
                if mode_kalibrasi:
                    st.success(f"📍 **Koordinat Klik:**\n\nX: `{click_x}`\nY: `{click_y}`")
                
                cctv_terdekat = None
                jarak_terdekat = 9999
                
                for ip, (x, y) in MAP_COORDINATES.items():
                    jarak = math.sqrt((click_x - x)**2 + (click_y - y)**2)
                    if jarak < jarak_terdekat and jarak <= (radius + 15): 
                        jarak_terdekat = jarak
                        cctv_terdekat = ip
                
                if cctv_terdekat:
                    site_name = next((d['site'] for d in current_devices if d['ip'] == cctv_terdekat), f"CCTV ({cctv_terdekat})")
                    buka_kamera_cctv(cctv_terdekat, site_name)

    except FileNotFoundError:
        st.error("⚠️ File **`peta_site.jpg`** tidak ditemukan!")
    st.markdown('</div>', unsafe_allow_html=True)

# ==========================================
# TAB 3: VIDEO WALL 
# ==========================================
with tab_wall:
    st.markdown('<div class="glass-panel">', unsafe_allow_html=True)
    st.subheader("🎛️ Multi-View Matrix (Video Wall)")
    st.write("Pilih hingga 4 kamera untuk memantau keamanan perimeter secara simultan.")
    
    cctv_list = [d for d in current_devices if d.get('kategori', 'CCTV') == 'CCTV']
    cctv_names = [d['site'] for d in cctv_list]
    
    pilihan_cctv = st.multiselect("Pilih maksimal 4 Channel CCTV:", options=cctv_names, max_selections=4)
    run_video_wall = st.toggle("▶️ INITIATE VIDEO WALL SYNC", value=False)
    
    if run_video_wall:
        if len(pilihan_cctv) == 0:
            st.warning("⚠️ Silakan pilih minimal 1 CCTV dari menu dropdown di atas.")
        else:
            st.success("Mengamankan koneksi stream... Standby.")
            selected_cameras = []
            for name in pilihan_cctv:
                for c in cctv_list:
                    if c['site'] == name:
                        selected_cameras.append({"name": c['site'], "ip": c['ip']})
                        break
                        
            num_cams = len(selected_cameras)
            cols = st.columns(2) if num_cams > 1 else st.columns(1)
            placeholders = []
            caps = []
            
            cctv_user = "admin"
            cctv_pass = "n3t49mb55r" 
            safe_pass = urllib.parse.quote(cctv_pass)
            
            for i, cam in enumerate(selected_cameras):
                rtsp_link = f"rtsp://{cctv_user}:{safe_pass}@{cam['ip']}:554/Streaming/Channels/101"
                cap = cv2.VideoCapture(rtsp_link)
                cap.set(cv2.CAP_PROP_BUFFERSIZE, 1) 
                caps.append(cap)
                
                col_index = i % 2 if num_cams > 1 else 0
                with cols[col_index]:
                    st.markdown(f"<div style='background:rgba(0,0,0,0.3); padding:5px 10px; border-radius:5px 5px 0 0; color:#38bdf8; font-family:monospace; font-size:12px; border:1px solid rgba(56,189,248,0.2);'>REC // {cam['name']} [{cam['ip']}]</div>", unsafe_allow_html=True)
                    placeholders.append(st.empty()) 
                    
            st.divider()
            
            try:
                while True:
                    for i, cap in enumerate(caps):
                        if cap.isOpened():
                            ret, frame = cap.read()
                            if ret:
                                frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                                placeholders[i].image(frame, channels="RGB", use_container_width=True)
                            else:
                                placeholders[i].error("SIGNAL LOST")
                        else:
                            placeholders[i].error("CONNECTION FAILED")
                    time.sleep(0.05) 
            except Exception as e:
                pass 
            finally:
                for cap in caps:
                    if cap is not None:
                        cap.release()
    st.markdown('</div>', unsafe_allow_html=True)

# ==========================================
# TAB 4: MANAJEMEN & EXPORT
# ==========================================
with tab_settings:
    st.markdown('<div class="glass-panel">', unsafe_allow_html=True)
    st.subheader("📥 Export Telemetry Log (Excel)")
    st.write("Unduh data performa jaringan dan rekaman SLA bulanan untuk pelaporan.")
    
    if not data.empty and 'laporan_summary' in locals():
        df_summary_export = pd.DataFrame(laporan_summary)
        
        buffer = io.BytesIO()
        with pd.ExcelWriter(buffer, engine='openpyxl') as writer:
            df_summary_export.to_excel(writer, sheet_name='Rangkuman SLA', index=False)
            df_raw = data.copy()
            df_raw['status'] = df_raw['status'].apply(lambda x: 'ONLINE' if x == 1 else 'OFFLINE')
            df_raw.to_excel(writer, sheet_name='Raw Log Detail', index=False)
            
        nama_file = f"Log_PANTAU_{time.strftime('%Y%m%d_%H%M')}.xlsx"
        st.download_button(
            label="📊 Download Excel Report",
            data=buffer.getvalue(),
            file_name=nama_file,
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            type="primary"
        )
    else:
        st.warning("Data belum tersedia untuk diunduh.")

    st.divider()
    
    st.subheader("➕ Register New Node")
    
    # === SOLUSI ANTI GHOST CLICK (CALLBACK) ===
    def submit_new_node():
        ip = st.session_state.get("reg_ip", "").strip()
        name = st.session_state.get("reg_name", "").strip()
        kat = st.session_state.get("reg_kat", "CCTV")
        
        if ip and name:
            if database.add_device(ip, name, kat):
                st.session_state['notif_sukses'] = f"✅ {kat} '{name}' ({ip}) Berhasil Ditambahkan!"
                # Mengosongkan form text secara paksa via session state
                st.session_state['reg_ip'] = ""
                st.session_state['reg_name'] = ""
            else:
                st.session_state['notif_gagal'] = f"❌ Gagal! IP {ip} sudah terdaftar."
        else:
            st.session_state['notif_peringatan'] = "⚠️ Mohon isi IP Address dan Node Name terlebih dahulu."

    # Render Notifikasi
    if 'notif_sukses' in st.session_state:
        st.success(st.session_state['notif_sukses'])
        del st.session_state['notif_sukses']
    elif 'notif_gagal' in st.session_state:
        st.error(st.session_state['notif_gagal'])
        del st.session_state['notif_gagal']
    elif 'notif_peringatan' in st.session_state:
        st.warning(st.session_state['notif_peringatan'])
        del st.session_state['notif_peringatan']

    # Layout Form Tanpa Menggunakan st.form (Mengandalkan key memory)
    col_ip, col_name, col_kat = st.columns([2, 2, 1])
    with col_ip:
        st.text_input("IP Address", placeholder="Contoh: 172.16.200.9", key="reg_ip")
    with col_name:
        st.text_input("Node Name", placeholder="Contoh: Switch Office", key="reg_name")
    with col_kat:
        st.selectbox("Category", ["CCTV", "Server", "Switch", "Router", "Access Point"], key="reg_kat")
        
    st.button("Deploy Node", type="primary", use_container_width=True, on_click=submit_new_node)
    # ==========================================

    st.divider()
    
    # Menarik ulang data segar dari database
    fresh_devices = database.get_devices()
    if fresh_devices:
        df_devices = pd.DataFrame(fresh_devices)
        df_devices.columns = ["IP Address", "Node Name", "Category"]
        
        # Membalik urutan agar inputan terbaru berada paling atas
        df_devices = df_devices.iloc[::-1].reset_index(drop=True)
        
        st.dataframe(df_devices, use_container_width=True, hide_index=True)
        
        st.subheader("🗑️ Revoke Node")
        ip_terpilih = st.selectbox("Pilih IP yang ingin dicabut dari pengawasan:", [d["ip"] for d in fresh_devices])
        if st.button("Delete Node", type="primary"):
            database.delete_device(ip_terpilih)
            st.toast(f"IP {ip_terpilih} berhasil dihapus.", icon="🗑️")
            time.sleep(0.5)
            st.rerun()
    st.markdown('</div>', unsafe_allow_html=True)