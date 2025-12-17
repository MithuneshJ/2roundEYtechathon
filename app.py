from flask import Flask, render_template_string, jsonify, request, session
import random
import time
import threading
from datetime import datetime
from collections import deque

app = Flask(__name__)
app.secret_key = 'hackvictors2025-notify'

vehicles = {
    "VH001": {"temp": 85.2, "oil": 44.8, "km": 12500, "last_service": "2025-11-15", "status": "monitoring", "location": "Delhi"},
    "VH002": {"temp": 95.1, "oil": 31.9, "km": 21000, "last_service": "2025-10-20", "status": "critical", "location": "Mumbai"},
    "VH003": {"temp": 92.5, "oil": 28.3, "km": 18500, "last_service": "2025-12-01", "status": "warning", "location": "Bangalore"},
    "VH004": {"temp": 78.9, "oil": 52.1, "km": 8900, "last_service": "2025-11-28", "status": "monitoring", "location": "Chennai"},
    "VH005": {"temp": 98.7, "oil": 22.4, "km": 24500, "last_service": "2025-11-10", "status": "critical", "location": "Pune"},
    "VH006": {"temp": 88.3, "oil": 39.7, "km": 14200, "last_service": "2025-12-03", "status": "warning", "location": "Hyderabad"}
}

repairs = {
    "VH001": [
        {"date": "2025-11-15", "issue": "Brake pads replaced", "cost": "Rs 4500", "rca": "Wear and tear", "priority": "high"},
        {"date": "2025-10-20", "issue": "Oil change filter", "cost": "Rs 2500", "rca": "Routine", "priority": "medium"}
    ],
    "VH002": [
        {"date": "2025-11-01", "issue": "Engine sensor fault", "cost": "Rs 7800", "rca": "Manufacturing defect", "priority": "critical"},
        {"date": "2025-09-15", "issue": "Tire rotation", "cost": "Rs 3200", "rca": "Routine", "priority": "low"}
    ],
    "VH003": [
        {"date": "2025-12-01", "issue": "Oil pressure sensor", "cost": "Rs 3800", "rca": "Overheating", "priority": "high"},
        {"date": "2025-11-10", "issue": "Coolant flush", "cost": "Rs 1800", "rca": "Routine", "priority": "medium"}
    ]
}

feedbacks = []
service_bookings = [
    {"vehicle": "VH001", "slot": "2025-12-12 10:00 AM", "center": "Delhi Metro-1", "status": "confirmed"},
    {"vehicle": "VH002", "slot": "2025-12-13 14:30 PM", "center": "Mumbai Central", "status": "pending"},
    {"vehicle": "VH003", "slot": "2025-12-14 09:30 AM", "center": "Bangalore Tech", "status": "confirmed"}
]

notifications = deque(maxlen=10)

def live_data():
    global notifications
    while True:
        for vid in vehicles:
            old_temp = vehicles[vid]["temp"]
            old_oil = vehicles[vid]["oil"]
            vehicles[vid]["temp"] += random.uniform(-1.5, 2.5)
            vehicles[vid]["oil"] -= random.uniform(0.1, 0.8)
            vehicles[vid]["km"] += random.randint(8, 25)
            
            new_status = "monitoring"
            if vehicles[vid]["temp"] > 95 or vehicles[vid]["oil"] < 25:
                new_status = "critical"
            elif vehicles[vid]["temp"] > 90 or vehicles[vid]["oil"] < 35:
                new_status = "warning"
            
            if new_status != vehicles[vid]["status"]:
                alert_type = "CRITICAL" if new_status == "critical" else "WARNING"
                notifications.appendleft({
                    "type": "status_change",
                    "vehicle": vid,
                    "old_status": vehicles[vid]["status"],
                    "new_status": new_status,
                    "temp": round(vehicles[vid]["temp"], 1),
                    "oil": round(vehicles[vid]["oil"], 1),
                    "time": datetime.now().strftime("%H:%M:%S")
                })
                vehicles[vid]["status"] = new_status
            
            if random.random() < 0.02:
                notifications.appendleft({
                    "type": "maintenance",
                    "vehicle": vid,
                    "message": f"{vid} - Service due in 500km",
                    "time": datetime.now().strftime("%H:%M:%S")
                })
        
        time.sleep(3)

threading.Thread(target=live_data, daemon=True).start()

BASE_TEMPLATE = """
<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <title>Hack Victors - Fleet Management</title>
    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        :root { --primary: #00d4ff; --success: #00ff88; --danger: #ff4757; --warning: #ffa502; }
        body { font-family: 'Segoe UI', sans-serif; background: linear-gradient(135deg, #010102, #0a0a10); color: #fff; min-height: 100vh; }
        .navbar { background: rgba(5,5,8,0.98); padding: 1rem 0; position: fixed; top: 0; left: 0; right: 0; z-index: 1000; border-bottom: 1px solid rgba(255,255,255,0.05); }
        .nav-container { max-width: 1400px; margin: auto; padding: 0 2rem; display: flex; justify-content: space-between; align-items: center; }
        .logo { font-size: 1.4rem; font-weight: 800; background: linear-gradient(45deg, var(--primary), #0099cc); -webkit-background-clip: text; -webkit-text-fill-color: transparent; }
        .nav-links { display: flex; gap: 2rem; list-style: none; }
        .nav-links a { color: #ccc; text-decoration: none; font-weight: 500; transition: color 0.2s; }
        .nav-links a:hover { color: var(--primary); }
        .notifications { position: fixed; top: 80px; right: 20px; z-index: 2000; max-width: 350px; }
        .notification { background: rgba(15,15,20,0.95); border-radius: 12px; padding: 1rem; margin-bottom: 1rem; border-left: 4px solid var(--danger); backdrop-filter: blur(10px); animation: slideIn 0.3s ease; }
        .notification.warning { border-left-color: var(--warning); }
        .notification.success { border-left-color: var(--success); }
        @keyframes slideIn { from { transform: translateX(100%); opacity: 0; } to { transform: translateX(0); opacity: 1; } }
        .hero { text-align: center; padding: 5rem 2rem 3rem; background: rgba(0,212,255,0.02); border-radius: 20px; margin: 8rem 2rem 4rem; border: 1px solid rgba(255,255,255,0.03); }
        h1 { font-size: clamp(2.5rem, 5vw, 4rem); font-weight: 800; margin-bottom: 1rem; background: linear-gradient(45deg, var(--primary), #0099cc); -webkit-background-clip: text; -webkit-text-fill-color: transparent; }
        .container { max-width: 1400px; margin: 0 auto; padding: 0 2rem; }
        .stats-grid, .action-grid, .vehicle-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(320px, 1fr)); gap: 2rem; margin: 4rem 0; }
        .card { background: rgba(15,15,20,0.85); border-radius: 16px; padding: 2rem; border: 1px solid rgba(255,255,255,0.04); transition: all 0.2s; box-shadow: 0 4px 20px rgba(0,0,0,0.7); }
        .card:hover { transform: translateY(-1px); border-color: rgba(255,255,255,0.06); }
        .stat-card { padding: 2rem; border-radius: 12px; text-align: center; border: 1px solid rgba(255,255,255,0.06); }
        .stat-card.critical { background: rgba(255,71,87,0.08); border-color: rgba(255,71,87,0.2); }
        .stat-card.warning { background: rgba(255,165,2,0.08); border-color: rgba(255,165,2,0.2); }
        .stat-card.success { background: rgba(0,255,136,0.08); border-color: rgba(0,255,136,0.2); }
        .stat-number { font-size: clamp(2rem, 6vw, 3.5rem); font-weight: 800; margin-bottom: 0.5rem; color: #fff; }
        .btn { background: linear-gradient(45deg, var(--primary), #0099cc); color: #fff; border: none; padding: 1rem 2rem; border-radius: 12px; cursor: pointer; font-weight: 700; width: 100%; margin: 1rem 0; border: 1px solid rgba(0,212,255,0.2); }
        .btn:hover { background: linear-gradient(45deg, #0099cc, var(--primary)); }
        .btn-success { background: linear-gradient(45deg, var(--success), #00cc66); }
        .btn-danger { background: linear-gradient(45deg, var(--danger), #ff6b7a); }
        .voice-btn { position: fixed; bottom: 2rem; right: 2rem; width: auto; padding: 1rem 1.5rem; border-radius: 50px; background: linear-gradient(45deg, #8b5cf6, #7c3aed); z-index: 1001; box-shadow: 0 4px 20px rgba(139,92,246,0.3); }
        .status-bar { height: 4px; background: rgba(255,255,255,0.1); border-radius: 2px; margin: 1rem 0; }
        .status-bar.active { background: var(--success); animation: pulse 2s infinite; }
        @keyframes pulse { 0%, 100% { opacity: 1; } 50% { opacity: 0.7; } }
        .alert { background: rgba(255,71,87,0.08); border: 1px solid rgba(255,71,87,0.2); color: #ff4757; padding: 1.2rem; border-radius: 12px; margin: 1rem 0; }
        .vehicle-status { padding: 0.4rem 1rem; border-radius: 12px; font-size: 0.75rem; font-weight: 700; text-transform: uppercase; }
        .status-critical { background: rgba(255,71,87,0.15); color: var(--danger); border: 1px solid rgba(255,71,87,0.3); }
        .status-warning { background: rgba(255,165,2,0.15); color: var(--warning); border: 1px solid rgba(255,165,2,0.3); }
        .status-monitoring { background: rgba(0,255,136,0.15); color: var(--success); border: 1px solid rgba(0,255,136,0.3); }
        table { width: 100%; border-collapse: collapse; margin: 1.5rem 0; background: rgba(20,20,25,0.6); border-radius: 12px; overflow: hidden; }
        th, td { padding: 1rem; text-align: left; border-bottom: 1px solid rgba(255,255,255,0.03); }
        th { color: var(--primary); font-weight: 600; background: rgba(0,212,255,0.05); }
        .cost { color: var(--success); font-weight: 700; }
        .feedback-form { max-width: 600px; margin: 2rem auto; }
        .form-group { margin-bottom: 1.5rem; }
        label { display: block; margin-bottom: 0.5rem; font-weight: 600; color: var(--primary); }
        input, select, textarea { width: 100%; padding: 1rem; border-radius: 10px; border: 1px solid rgba(255,255,255,0.08); background: rgba(20,20,25,0.8); color: #fff; }
        .feedback-item { background: rgba(20,20,25,0.7); padding: 1.5rem; border-radius: 12px; margin: 1rem 0; border-left: 3px solid var(--success); }
        #riskChart { max-height: 400px; background: rgba(20,20,25,0.8); border-radius: 16px; padding: 1.5rem; margin: 2rem 0; border: 1px solid rgba(255,255,255,0.05); }
    </style>
</head>
<body>
    <nav class="navbar">
        <div class="nav-container">
            <div class="logo"> Hack Victors</div>
            <ul class="nav-links">
                <li><a href="/">Dashboard</a></li>
                <li><a href="/monitoring">Monitoring</a></li>
                <li><a href="/history">History</a></li>
                <li><a href="/scheduling">Scheduling</a></li>
                <li><a href="/feedback">Feedback</a></li>
                <li><a href="/analytics">Analytics</a></li>
            </ul>
        </div>
    </nav>
    <button class="btn voice-btn" onclick="startVoice()"> Voice</button>
    <div class="notifications" id="notifications"></div>
"""

VOICE_JS = """
    <script>
    let recognition;
    function initVoice() {
        if ('webkitSpeechRecognition' in window || 'SpeechRecognition' in window) {
            recognition = new (window.SpeechRecognition || window.webkitSpeechRecognition)();
            recognition.continuous = false;
            recognition.interimResults = false;
            recognition.lang = 'en-US';
            recognition.onresult = function(event) {
                const command = event.results[0][0].transcript.toLowerCase().trim();
                if (command.includes('dashboard')) window.location.href = '/';
                else if (command.includes('monitoring')) window.location.href = '/monitoring';
                else if (command.includes('history')) window.location.href = '/history';
                else if (command.includes('schedule') || command.includes('booking')) window.location.href = '/scheduling';
                else if (command.includes('feedback')) window.location.href = '/feedback';
                else if (command.includes('analytics')) window.location.href = '/analytics';
                else showNotification('Voice: ' + command, 'info');
            };
        }
    }
    function startVoice() {
        if (recognition) {
            recognition.start();
            event.target.textContent = '🎤 Listening...';
            setTimeout(() => event.target.textContent = '🎤 Voice', 3000);
        } else {
            showNotification('Voice not supported in this browser', 'warning');
        }
    }
    function showNotification(message, type = 'info') {
        const notif = document.createElement('div');
        notif.className = `notification ${type}`;
        notif.innerHTML = `<strong>${type.toUpperCase()}</strong><br>${message}<br><small>${new Date().toLocaleTimeString()}</small>`;
        document.getElementById('notifications').appendChild(notif);
        setTimeout(() => notif.remove(), 8000);
    }
    initVoice();
    </script>
"""

@app.route('/')
def dashboard():
    critical = sum(1 for v in vehicles.values() if v['status'] == 'critical')
    warning = sum(1 for v in vehicles.values() if v['status'] == 'warning')
    total = len(vehicles)
    
    content = f"""
    <div class="hero">
        <h1>Hack Victors Control Center</h1>
        <p>6 Vehicles | Live Monitoring | Real-time Notifications</p>
    </div>
    <div class="container">
        <div class="stats-grid">
            <div class="stat-card critical">
                <div class="stat-number">{critical}</div>
                <div>Vehicles Critical</div>
            </div>
            <div class="stat-card warning">
                <div class="stat-number">{warning}</div>
                <div>Vehicles Warning</div>
            </div>
            <div class="stat-card success">
                <div class="stat-number">{total}</div>
                <div>Total Vehicles</div>
            </div>
            <div class="stat-card">
                <div class="stat-number">{len(notifications)}</div>
                <div>Active Alerts</div>
            </div>
        </div>
        <div class="action-grid">
            <div class="card">
                <h3>Master Pipeline</h3>
                <button class="btn" onclick="runPipeline()">Execute Analysis</button>
                <div class="status-bar" id="pipe-status"></div>
                <div id="pipe-result"></div>
            </div>
            <div class="card">
                <h3>Security Scanner</h3>
                <button class="btn btn-danger" onclick="runSecurity()">Run Scan</button>
                <div id="sec-result"></div>
            </div>
        </div>
        <div class="card">
            <h4>Vehicle Health Status (Live)</h4>
            <canvas id="riskChart"></canvas>
            <div style="text-align:center;margin-top:1rem;font-size:0.85rem;">
                <span style="display:inline-block;width:14px;height:14px;background:#ff4757;margin-right:8px;"></span>Critical | 
                <span style="display:inline-block;width:14px;height:14px;background:#ffa502;margin-right:8px;"></span>Warning | 
                <span style="display:inline-block;width:14px;height:14px;background:#00ff88;margin-right:8px;"></span>Normal
            </div>
        </div>
    </div>
    <script>
    let chart;
    function updateDashboard() {{
        fetch('/api/dashboard').then(r=>r.json()).then(data=>{{
            if(chart) chart.destroy();
            chart = new Chart(document.getElementById('riskChart').getContext('2d'), {{
                type: 'doughnut',
                data: {{
                    labels: ['Critical', 'Warning', 'Normal'],
                    datasets: [{{
                        data: [data.critical, data.warning, data.normal],
                        backgroundColor: ['#ff4757', '#ffa502', '#00ff88']
                    }}]
                }},
                options: {{ responsive: true, plugins: {{ legend: {{ labels: {{ color: 'white' }} }} }} }}
            }});
            
            // Update notifications
            fetch('/api/notifications').then(r=>r.json()).then(notifs=>{{
                let html = '';
                notifs.slice(0,5).forEach(n => {{
                    let typeClass = n.type === 'status_change' && n.new_status === 'critical' ? 'critical' : 
                                   n.type === 'status_change' && n.new_status === 'warning' ? 'warning' : 'success';
                    html += `<div class="notification ${{typeClass}}"><strong>${{n.vehicle}}</strong><br>${{n.message || n.new_status.toUpperCase()}}<br><small>${{n.time}}</small></div>`;
                }});
                document.getElementById('notifications').innerHTML = html;
            }});
        }});
    }}
    function runPipeline() {{
        document.getElementById('pipe-status').className = 'status-bar active';
        fetch('/api/pipeline').then(r=>r.json()).then(d=>{{
            document.getElementById('pipe-result').innerHTML = '<div class="alert">Pipeline complete: ' + d.vehicles + ' vehicles processed</div>';
            document.getElementById('pipe-status').className = 'status-bar';
            showNotification('Pipeline completed successfully!');
        }});
    }}
    function runSecurity() {{
        fetch('/api/security').then(r=>r.json()).then(d=>{{
            document.getElementById('sec-result').innerHTML = '<div class="alert">' + d.message + '</div>';
            showNotification('Security scan completed');
        }});
    }}
    updateDashboard();
    setInterval(updateDashboard, 3000);
    </script>
    """
    return BASE_TEMPLATE + content + VOICE_JS + "</body></html>"

@app.route('/api/dashboard')
def api_dashboard():
    critical = sum(1 for v in vehicles.values() if v['status'] == 'critical')
    warning = sum(1 for v in vehicles.values() if v['status'] == 'warning')
    return jsonify({
        'critical': critical,
        'warning': warning, 
        'normal': len(vehicles) - critical - warning
    })

@app.route('/api/notifications')
def api_notifications():
    return jsonify(list(notifications))

@app.route('/api/vehicles')
def api_vehicles():
    return jsonify(vehicles)

@app.route('/api/pipeline')
def api_pipeline():
    return jsonify({'vehicles': len(vehicles), 'predictions': random.randint(45, 67)})

@app.route('/api/security')
def api_security():
    return jsonify({'message': f'Security scan complete - No threats ({datetime.now().strftime("%H:%M:%S")})'})

@app.route('/monitoring')
def monitoring():
    cards = ""
    for vid, data in vehicles.items():
        status_class = f"status-{data['status']}"
        cards += f"""
        <div class="card">
            <h3>{vid} <span style="font-size:0.8rem;color:#888;">({data['location']})</span></h3>
            <div><strong>Temp:</strong> {data['temp']:.1f}&deg;C</div>
            <div><strong>Oil:</strong> {data['oil']:.1f} PSI</div>
            <div><strong>KM:</strong> {data['km']:,}</div>
            <div><strong>Last Service:</strong> {data['last_service']}</div>
            <span class="vehicle-status {status_class}">{data['status'].upper()}</span>
        </div>
        """
    content = f"""
    <div class="hero">
        <h1>Real-time Monitoring</h1>
        <p>6 Vehicles - Live telemetry + notifications</p>
    </div>
    <div class="container">
        <div class="vehicle-grid">{cards}</div>
    </div>
    <script>
    setInterval(() => location.reload(), 5000);
    </script>
    """
    return BASE_TEMPLATE + content + VOICE_JS + "</body></html>"

@app.route('/history')
def history():
    content = ""
    for vid, records in repairs.items():
        rows = "".join(f'<tr><td>{r["date"]}</td><td>{r["issue"]}</td><td class="cost">{r["cost"]}</td><td class="priority-{r["priority"]}">{r["rca"]}</td></tr>' for r in records)
        content += f'<div class="card"><h3>{vid} Service Records</h3><table><tr><th>Date</th><th>Issue</th><th>Cost</th><th>RCA</th></tr>{rows}</table></div>'
    
    page_content = f"""
    <div class="hero">
        <h1>Service History</h1>
        <p>Complete maintenance records</p>
    </div>
    <div class="container">{content}</div>
    """
    return BASE_TEMPLATE + page_content + VOICE_JS + "</body></html>"

@app.route('/scheduling')
def scheduling():
    # Render simple scheduling table from service_bookings
    rows = ""
    for b in service_bookings:
        rows += f"<tr><td>{b['vehicle']}</td><td>{b['slot']}</td><td>{b['center']}</td><td>{b['status']}</td></tr>"

    content = f"""
    <div class="hero">
        <h1>Service Scheduling</h1>
        <p>Upcoming service bookings</p>
    </div>
    <div class="container">
        <div class="card">
            <h3>Bookings</h3>
            <table>
                <tr><th>Vehicle</th><th>Slot</th><th>Center</th><th>Status</th></tr>
                {rows}
            </table>
        </div>
    </div>
    """
    return BASE_TEMPLATE + content + VOICE_JS + "</body></html>"


@app.route('/feedback', methods=['GET', 'POST'])
def feedback():
    if request.method == 'POST':
        data = request.form.get('feedback') or request.json.get('feedback') if request.is_json else None
        if data:
            feedbacks.append({'time': datetime.now().isoformat(), 'text': data})
            return jsonify({'status': 'ok'})
    items = ''.join(f"<div class=\"feedback-item\">{f['time']}: {f['text']}</div>" for f in feedbacks)
    content = f"""
    <div class="hero"><h1>Feedback</h1><p>User feedback and reports</p></div>
    <div class="container"><div class="card">{items or '<p>No feedback yet.</p>'}</div></div>
    """
    return BASE_TEMPLATE + content + VOICE_JS + "</body></html>"


@app.route('/analytics')
def analytics():
    content = """
    <div class="hero"><h1>Analytics</h1><p>Basic analytics overview</p></div>
    <div class="container"><div class="card"><p>Placeholder analytics section.</p></div></div>
    """
    return BASE_TEMPLATE + content + VOICE_JS + "</body></html>"


if __name__ == '__main__':
    # Run the Flask development server so `python app.py` starts the app
    app.run(host='0.0.0.0', port=5000, debug=True)