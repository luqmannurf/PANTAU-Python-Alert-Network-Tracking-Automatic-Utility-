Langkah 1: Nyalakan Jembatan WhatsApp (Node.js)
Ini harus dinyalakan pertama kali agar saat mesin pinger menemukan CCTV mati, jalur untuk lapor ke WA Anda sudah siap sedia.

Buka folder wa_server di Windows Explorer.

Buka Command Prompt (CMD) di folder tersebut (ketik cmd di address bar atas lalu Enter).

Ketik perintah: node server_wa.js lalu tekan Enter.

Pastikan muncul notifikasi "✅ WhatsApp Berhasil Terhubung ke Server Lokal!" (Asumsi Anda sudah scan QR code sebelumnya).
📌 Catatan: Jendela CMD hitam ini tidak boleh di-close, tapi boleh Anda minimize ke Taskbar.

Langkah 2: Nyalakan Mesin Pinger Siluman (Python + VBS)
Ini adalah "otak pekerja" yang akan menge-ping seluruh IP setiap menit dan mencatat hasilnya ke database SQLite.

Buka folder utama proyek Anda (D:\1_Folder Kerja\Project\CCTV).

Cari file start_monitor.vbs.

Klik dua kali (Run) file tersebut.
📌 Catatan: Tidak akan ada jendela atau tampilan apa pun yang muncul karena dia sengaja disembunyikan (background process). Jangan khawatir, dia sudah bekerja di balik layar!

Langkah 3: Buka Dashboard Visual (Streamlit)
Langkah terakhir adalah membuka layar monitor untuk melihat hasil kerja mesin di atas.

Buka VS Code (pastikan sedang berada di folder proyek utama).

Buka terminal baru (Ctrl + `).

Ketik perintah wajib ini: streamlit run app.py lalu tekan Enter.

Browser akan otomatis terbuka (atau klik link http://localhost:8501) dan menampilkan dashboard Anda.
📌 Catatan: Terminal VS Code ini juga harus dibiarkan terbuka (bisa di-minimize) selama Anda ingin mengakses web dashboard.

streamlit run app.py

