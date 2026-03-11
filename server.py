#!/usr/bin/env python3
"""
BB Toolkit Server - Run this in Termux
Install deps: pip install flask flask-cors requests
"""

from flask import Flask, request, jsonify, send_file
from flask_cors import CORS
import subprocess
import socket
import json
import os
import threading

app = Flask(__name__)
CORS(app)  # Allow browser to connect

# ─── SERVE HTML ───
@app.route("/")
def index():
    """Serve toolkit.html directly from Flask"""
    html_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "toolkit.html")
    if os.path.exists(html_path):
        return send_file(html_path)
    return "<h2>toolkit.html not found! Taruh toolkit.html di folder yang sama dengan server.py</h2>", 404


def run_cmd(cmd, timeout=30):
    """Run a shell command and return output"""
    try:
        result = subprocess.run(
            cmd, shell=True, capture_output=True,
            text=True, timeout=timeout
        )
        return {
            "stdout": result.stdout,
            "stderr": result.stderr,
            "returncode": result.returncode
        }
    except subprocess.TimeoutExpired:
        return {"stdout": "", "stderr": "timeout after {}s".format(timeout), "returncode": -1}
    except Exception as e:
        return {"stdout": "", "stderr": str(e), "returncode": -1}

def tool_exists(tool):
    result = run_cmd("which {}".format(tool))
    return result["returncode"] == 0

# ─── ROUTES ───────────────────────────────────────────

@app.route("/ping")
def ping():
    return jsonify({"status": "ok", "message": "BB Toolkit server running!"})

@app.route("/info")
def info():
    tools = ["sqlmap", "subfinder", "nmap", "curl", "whois", "dig", "nslookup", "amass", "httpx", "dnsx"]
    available = {t: tool_exists(t) for t in tools}
    return jsonify({"tools": available})

@app.route("/whois")
def whois():
    domain = request.args.get("domain", "")
    if not domain:
        return jsonify({"error": "domain required"}), 400
    
    if tool_exists("whois"):
        result = run_cmd("whois {}".format(domain))
    else:
        result = run_cmd("curl -s https://rdap.org/domain/{}".format(domain))
    
    return jsonify(result)

@app.route("/dns")
def dns():
    domain = request.args.get("domain", "")
    record = request.args.get("type", "A")
    if not domain:
        return jsonify({"error": "domain required"}), 400
    
    if tool_exists("dig"):
        result = run_cmd("dig {} {} +short".format(record, domain))
    else:
        result = run_cmd("nslookup -type={} {}".format(record, domain))
    
    return jsonify(result)

@app.route("/dns/all")
def dns_all():
    domain = request.args.get("domain", "")
    if not domain:
        return jsonify({"error": "domain required"}), 400
    
    types = ["A", "AAAA", "MX", "NS", "TXT", "CNAME"]
    results = {}
    for t in types:
        if tool_exists("dig"):
            r = run_cmd("dig {} {} +short".format(t, domain))
        else:
            r = run_cmd("nslookup -type={} {}".format(t, domain))
        results[t] = r["stdout"].strip()
    
    return jsonify(results)

@app.route("/headers")
def headers():
    url = request.args.get("url", "")
    if not url:
        return jsonify({"error": "url required"}), 400
    if not url.startswith("http"):
        url = "https://" + url
    
    result = run_cmd('curl -sI --max-time 10 "{}"'.format(url))
    return jsonify(result)

@app.route("/nmap")
def nmap():
    target = request.args.get("target", "")
    scan_type = request.args.get("type", "basic")
    if not target:
        return jsonify({"error": "target required"}), 400

    # Strip https:// http:// and trailing slashes/paths
    target = target.replace("https://", "").replace("http://", "").rstrip("/").split("/")[0]
    if not target:
        return jsonify({"error": "target invalid"}), 400

    if not tool_exists("nmap"):
        return jsonify({"error": "nmap not installed. Run: pkg install nmap"}), 400
    
    cmds = {
        "basic": "nmap -sV --open -T4 {}".format(target),
        "quick": "nmap -F {}".format(target),
        "ports": "nmap -p- --open -T4 {}".format(target),
        "udp": "nmap -sU --top-ports 100 {}".format(target),
        "vuln": "nmap --script vuln {}".format(target),
    }
    
    cmd = cmds.get(scan_type, cmds["basic"])
    result = run_cmd(cmd, timeout=120)
    return jsonify(result)

@app.route("/subfinder")
def subfinder():
    domain = request.args.get("domain", "")
    if not domain:
        return jsonify({"error": "domain required"}), 400
    
    if not tool_exists("subfinder"):
        return jsonify({"error": "subfinder not installed. Run: go install -v github.com/projectdiscovery/subfinder/v2/cmd/subfinder@latest"}), 400
    
    result = run_cmd("subfinder -d {} -silent".format(domain), timeout=60)
    return jsonify(result)

@app.route("/sqlmap")
def sqlmap():
    url = request.args.get("url", "")
    level = request.args.get("level", "1")
    risk = request.args.get("risk", "1")
    if not url:
        return jsonify({"error": "url required"}), 400
    
    if not tool_exists("sqlmap"):
        return jsonify({"error": "sqlmap not installed. Run: pip install sqlmap"}), 400
    
    cmd = 'sqlmap -u "{}" --level={} --risk={} --batch --output-dir=/tmp/sqlmap_out'.format(url, level, risk)
    result = run_cmd(cmd, timeout=120)
    return jsonify(result)

@app.route("/httpx")
def httpx():
    domain = request.args.get("domain", "")
    if not domain:
        return jsonify({"error": "domain required"}), 400
    
    if not tool_exists("httpx"):
        # fallback to curl
        result = run_cmd('curl -sI --max-time 10 "https://{}"'.format(domain))
        return jsonify(result)
    
    result = run_cmd("echo {} | httpx -silent -status-code -title -tech-detect".format(domain), timeout=30)
    return jsonify(result)

@app.route("/ip")
def ip_info():
    target = request.args.get("target", "")
    if not target:
        return jsonify({"error": "target required"}), 400
    
    result = run_cmd("curl -s https://ipapi.co/{}/json/".format(target))
    try:
        data = json.loads(result["stdout"])
        return jsonify({"stdout": json.dumps(data, indent=2), "stderr": "", "returncode": 0})
    except:
        return jsonify(result)

@app.route("/custom")
def custom():
    """Run custom command - be careful!"""
    cmd = request.args.get("cmd", "")
    if not cmd:
        return jsonify({"error": "cmd required"}), 400
    
    # Block dangerous commands
    blocked = ["rm ", "mkfs", "dd if=", ":(){ :|:& };:", "chmod 777 /", "wget http", "curl http"]
    for b in blocked:
        if b in cmd.lower():
            return jsonify({"error": "command blocked for safety"}), 403
    
    result = run_cmd(cmd, timeout=30)
    return jsonify(result)

# ─── START ────────────────────────────────────────────

if __name__ == "__main__":
    # Get local IP
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("8.8.8.8", 80))
        local_ip = s.getsockname()[0]
    except:
        local_ip = "127.0.0.1"
    finally:
        s.close()
    
    print("\n" + "="*45)
    print("  BB TOOLKIT SERVER - TERMUX EDITION")
    print("="*45)
    print("  Local:   http://localhost:5000")
    print("  Network: http://{}:5000".format(local_ip))
    print("="*45)
    print("  Open toolkit.html di browser HP")
    print("  Ganti serverUrl ke http://localhost:5000")
    print("="*45 + "\n")
    
    app.run(host="0.0.0.0", port=5000, debug=False)
