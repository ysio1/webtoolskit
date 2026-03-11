================================
  BB TOOLKIT - SETUP GUIDE
================================

STRUKTUR FILE:
  bbtoolkit/
  ├── server.py       → jalanin di Termux
  ├── toolkit.html    → buka di browser HP
  └── README.txt      → ini

--------------------------------
LANGKAH SETUP DI TERMUX:
--------------------------------

1. Install dependencies:
   pkg update && pkg upgrade
   pkg install python curl nmap dnsutils
   pip install flask flask-cors requests

2. Copy folder bbtoolkit ke Termux:
   - Taruh folder ini di storage HP
   - Di Termux: cp -r /sdcard/bbtoolkit ~/

3. Jalanin server:
   cd ~/bbtoolkit
   python server.py

4. Buka toolkit.html di browser HP
   - Server otomatis terdeteksi
   - Status hijau = TERMUX ONLINE

--------------------------------
OPTIONAL (tools tambahan):
--------------------------------

Install sqlmap:
   pip install sqlmap

Install subfinder:
   pkg install golang
   go install github.com/projectdiscovery/subfinder/v2/cmd/subfinder@latest

--------------------------------
TROUBLESHOOTING:
--------------------------------

Web tidak terjangkau?
→ Pastikan server.py sudah running di Termux
→ Cek server URL di toolkit: http://localhost:5000
→ Coba ping dulu di toolkit

CORS error?
→ Sudah dihandle oleh flask-cors
→ Pastikan pip install flask-cors sudah dijalanin

Port sudah dipakai?
→ Edit server.py baris terakhir, ganti port=5000 ke port=5001
→ Update server URL di toolkit jadi http://localhost:5001

================================
for authorized testing only!
================================
