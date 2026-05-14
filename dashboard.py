from flask import Flask, render_template_string, request, jsonify
from flask_cors import CORS
import json
import paho.mqtt.client as mqtt
from pymongo import MongoClient
from influxdb_client import InfluxDBClient
from datetime import datetime

app = Flask(__name__)
CORS(app)

# ================= CONFIG =================

MQTT_BROKER = "localhost"
MQTT_PORT = 1883

INFLUX_URL = "http://localhost:8086"
INFLUX_TOKEN = "DbF1YfI-xcoamXJ1j7rHi48bny7OswNM7ZZmjhzfYzfbU2rmL7a12NfCebbU01bWKnY64CJiUCcFc1UhUScJzg=="
INFLUX_ORG = "EMSI"
INFLUX_BUCKET = "traffic_data"

MONGO_URL = "mongodb://localhost:27017/"

LED_POWER_WATT = 5

# ================= CONNECTIONS =================

mongo_client = MongoClient(MONGO_URL)
db = mongo_client["iot_traffic"]

metadata_collection = db["sensors"]
usage_collection = db["led_usage"]

mqtt_client = mqtt.Client()
mqtt_client.connect(MQTT_BROKER, MQTT_PORT)

influx_client = InfluxDBClient(
    url=INFLUX_URL,
    token=INFLUX_TOKEN,
    org=INFLUX_ORG
)

query_api = influx_client.query_api()

# ================= ROUTES =================

@app.route("/")
def index():
    return render_template_string("""
<!DOCTYPE html>
<html lang="fr">
<head>
<title>IoT Traffic Dashboard</title>

<link href="https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;600&family=Syne:wght@400;700;800&display=swap" rel="stylesheet">

<style>
*{margin:0;padding:0;box-sizing:border-box}

:root{
  --bg:#0a0c10;
  --surface:#111318;
  --surface2:#181b22;
  --border:#1e2330;
  --cyan:#00e5c8;
  --cyan-dim:rgba(0,229,200,0.08);
  --amber:#f5a623;
  --red:#ff4c4c;
  --green:#2ecc7f;
  --text:#e2e8f0;
  --muted:#6b7a99;
  --mono:'JetBrains Mono',monospace;
  --head:'Syne',sans-serif;
}

body{
  background:var(--bg);
  color:var(--text);
  font-family:var(--mono);
  min-height:100vh;
}

.dash{
  display:grid;
  grid-template-rows:auto auto 1fr;
  height:100vh;
}

.topbar{
  display:flex;
  align-items:center;
  justify-content:space-between;
  padding:16px 24px;
  border-bottom:1px solid var(--border);
  background:var(--surface);
  position:relative;
}

.topbar::before{
  content:'';
  position:absolute;
  top:0;
  left:0;
  right:0;
  height:2px;
  background:linear-gradient(90deg,transparent,var(--cyan),transparent);
}

.logo{
  display:flex;
  align-items:center;
  gap:12px;
}

.logo-icon{
  width:32px;
  height:32px;
  border:1.5px solid var(--cyan);
  border-radius:6px;
  display:flex;
  align-items:center;
  justify-content:center;
}

.logo-icon::before{
  content:'';
  width:8px;
  height:8px;
  background:var(--cyan);
  border-radius:50%;
  animation:pulse 2s infinite;
}

@keyframes pulse{
  0%,100%{opacity:1}
  50%{opacity:.4}
}

.logo-title{
  font-family:var(--head);
  font-size:15px;
  font-weight:800;
  letter-spacing:.08em;
}

.logo-sub{
  font-size:10px;
  color:var(--muted);
  letter-spacing:.12em;
  margin-top:2px;
}

.status-row{
  display:flex;
  align-items:center;
  gap:20px;
}

.status-dot{
  width:7px;
  height:7px;
  border-radius:50%;
  background:var(--green);
  animation:pulse 1.5s infinite;
}

.status-label{
  font-size:11px;
  color:var(--muted);
  letter-spacing:.1em;
}

.time-display{
  font-size:13px;
  color:var(--cyan);
}

.metrics{
  display:grid;
  grid-template-columns:repeat(6,1fr);
  border-bottom:1px solid var(--border);
  background:var(--surface);
}

.metric{
  padding:16px 18px;
  border-right:1px solid var(--border);
}

.metric:last-child{
  border-right:none;
}

.metric-label{
  font-size:10px;
  color:var(--muted);
  letter-spacing:.14em;
  text-transform:uppercase;
  margin-bottom:8px;
}

.metric-value{
  font-family:var(--head);
  font-size:26px;
  font-weight:800;
}

.cyan{color:var(--cyan)}
.green{color:var(--green)}
.amber{color:var(--amber)}
.red{color:var(--red)}

.metric-delta{
  font-size:11px;
  color:var(--muted);
  margin-top:6px;
}

.main{
  display:grid;
  grid-template-columns:1fr 320px;
  overflow:hidden;
}

.sensor-panel{
  padding:20px 24px;
  overflow-y:auto;
  border-right:1px solid var(--border);
}

.panel-header{
  display:flex;
  justify-content:space-between;
  align-items:center;
  margin-bottom:16px;
}

.panel-title{
  font-size:11px;
  letter-spacing:.14em;
  color:var(--muted);
  text-transform:uppercase;
}

.sensor-card{
  background:var(--surface2);
  border:1px solid var(--border);
  border-radius:8px;
  margin-bottom:12px;
  overflow:hidden;
}

.sensor-card:hover{
  border-color:var(--cyan);
}

.sensor-head{
  display:flex;
  justify-content:space-between;
  align-items:center;
  padding:16px;
}

.sensor-name-row{
  display:flex;
  align-items:center;
  gap:10px;
}

.sensor-indicator{
  width:8px;
  height:8px;
  border-radius:50%;
}

.sensor-indicator.on{
  background:var(--green);
  box-shadow:0 0 6px var(--green);
}

.sensor-indicator.off{
  background:var(--red);
}

.sensor-indicator.auto{
  background:var(--cyan);
  animation:pulse 2s infinite;
}

.sensor-name{
  font-family:var(--head);
  font-size:14px;
  font-weight:700;
}

.sensor-loc{
  font-size:10px;
  color:var(--muted);
  margin-top:3px;
}

.sensor-count-badge{
  font-family:var(--head);
  font-size:22px;
  font-weight:800;
  color:var(--cyan);
}

.sensor-body{
  padding:0 16px 16px;
}

.stats-grid{
  display:grid;
  grid-template-columns:repeat(3,1fr);
  gap:8px;
  margin-bottom:12px;
}

.stat-box{
  background:var(--surface);
  border:1px solid var(--border);
  border-radius:6px;
  padding:10px;
}

.stat-label{
  font-size:9px;
  color:var(--muted);
  letter-spacing:.1em;
  text-transform:uppercase;
}

.stat-val{
  font-size:14px;
  font-weight:600;
  margin-top:4px;
}

.led-bar{
  display:grid;
  grid-template-columns:repeat(3,1fr);
  gap:6px;
}

.led-btn{
  font-family:var(--mono);
  font-size:10px;
  padding:9px 4px;
  border-radius:5px;
  border:1px solid transparent;
  cursor:pointer;
  letter-spacing:.06em;
}

.led-on{
  background:rgba(46,204,127,.08);
  border-color:var(--green);
  color:var(--green);
}

.led-off{
  background:rgba(255,76,76,.08);
  border-color:var(--red);
  color:var(--red);
}

.led-auto{
  background:var(--cyan-dim);
  border-color:var(--cyan);
  color:var(--cyan);
}

.side{
  background:var(--surface);
  display:flex;
  flex-direction:column;
}

.activity-panel{
  flex:1;
  padding:20px;
  overflow-y:auto;
}

.activity-header{
  font-size:10px;
  color:var(--muted);
  letter-spacing:.14em;
  text-transform:uppercase;
  margin-bottom:14px;
}

.activity-item{
  padding:10px 12px;
  background:var(--surface2);
  border-radius:6px;
  border-left:2px solid var(--cyan);
  margin-bottom:8px;
}

.activity-text{
  font-size:11px;
  line-height:1.5;
}

.activity-time{
  font-size:10px;
  color:var(--muted);
  margin-top:4px;
}

.console{
  border-top:1px solid var(--border);
  height:170px;
}

.console-header{
  padding:8px 14px;
  background:var(--surface2);
  border-bottom:1px solid var(--border);
  font-size:10px;
  color:var(--muted);
}

.console-body{
  height:135px;
  overflow-y:auto;
  padding:8px 14px;
  font-size:10px;
  line-height:1.8;
}

.log-topic{
  color:var(--cyan);
}

.log-payload{
  color:var(--text);
}
</style>
</head>

<body>

<div class="dash">

  <div class="topbar">
    <div class="logo">
      <div class="logo-icon"></div>
      <div>
        <div class="logo-title">TRAFFIC·IOT</div>
        <div class="logo-sub">SURVEILLANCE VÉHICULES · MQTT · INFLUXDB · MONGODB</div>
      </div>
    </div>

    <div class="status-row">
      <div style="display:flex;align-items:center;gap:8px">
        <div class="status-dot"></div>
        <span class="status-label">MQTT CONNECTÉ</span>
      </div>

      <div style="display:flex;align-items:center;gap:8px">
        <div class="status-dot" style="background:var(--cyan)"></div>
        <span class="status-label">INFLUXDB ACTIF</span>
      </div>

      <div class="time-display" id="clock">--:--:--</div>
    </div>
  </div>

  <div class="metrics">
    <div class="metric">
      <div class="metric-label">VÉHICULES · 24H</div>
      <div class="metric-value cyan" id="m-total">0</div>
      <div class="metric-delta">Total détecté</div>
    </div>

    <div class="metric">
      <div class="metric-label">CAPTEURS</div>
      <div class="metric-value green" id="m-sensors">0</div>
      <div class="metric-delta">PIR actifs</div>
    </div>

    <div class="metric">
      <div class="metric-label">MODE MANUEL</div>
      <div class="metric-value amber" id="m-manual">0</div>
      <div class="metric-delta">LED indépendante</div>
    </div>

    <div class="metric">
      <div class="metric-label">MODE AUTO</div>
      <div class="metric-value red" id="m-auto">0</div>
      <div class="metric-delta">LED contrôlée</div>
    </div>

    <div class="metric">
      <div class="metric-label">ÉNERGIE</div>
      <div class="metric-value cyan" id="m-energy">0</div>
      <div class="metric-delta">Wh estimés</div>
    </div>

    <div class="metric">
      <div class="metric-label">HEURES ON</div>
      <div class="metric-value green" id="m-hours">0</div>
      <div class="metric-delta">Total allumage</div>
    </div>
  </div>

  <div class="main">

    <div class="sensor-panel">
      <div class="panel-header">
        <span class="panel-title">CAPTEURS PIR</span>
      </div>

      <div id="sensor-list"></div>
    </div>

    <div class="side">
      <div class="activity-panel">
        <div class="activity-header">JOURNAL D'ÉVÉNEMENTS</div>
        <div id="activity-feed"></div>
      </div>

      <div class="console">
        <div class="console-header">MQTT · traffic/led/control</div>
        <div class="console-body" id="console-body"></div>
      </div>
    </div>

  </div>

</div>

<script>
let logs = [];

function updateClock(){
  document.getElementById("clock").innerText =
    new Date().toLocaleTimeString("fr-FR");
}

setInterval(updateClock, 1000);
updateClock();

function addLog(topic, payload){
  const time = new Date().toLocaleTimeString("fr-FR");

  logs.unshift({time, topic, payload});

  if(logs.length > 20){
    logs.pop();
  }

  document.getElementById("console-body").innerHTML = logs.map(l => `
    <div>
      <span style="color:#4a5568">[${l.time}]</span>
      <span class="log-topic">${l.topic}</span>
      <span class="log-payload">${l.payload}</span>
    </div>
  `).join("");
}

function addActivity(text){
  const time = new Date().toLocaleTimeString("fr-FR");
  const feed = document.getElementById("activity-feed");

  feed.innerHTML = `
    <div class="activity-item">
      <div class="activity-text">${text}</div>
      <div class="activity-time">${time}</div>
    </div>
  ` + feed.innerHTML;
}

async function loadData(){
  const res = await fetch("/data");
  const data = await res.json();

  document.getElementById("m-total").innerText = data.total;
  document.getElementById("m-sensors").innerText = data.sensors.length;

  const manual = data.sensors.filter(s => s.mode === "manual").length;
  const auto = data.sensors.filter(s => s.mode === "auto").length;

  document.getElementById("m-manual").innerText = manual;
  document.getElementById("m-auto").innerText = auto;
  document.getElementById("m-energy").innerText = data.energy_total_wh;
  document.getElementById("m-hours").innerText = data.total_on_hours;

  let html = "";

  data.sensors.forEach(sensor => {
    let indicator = "auto";

    if(sensor.led_state === "on"){
      indicator = "on";
    }

    if(sensor.led_state === "off"){
      indicator = "off";
    }

    const commands = sensor.usage_stats.commands || {};
    const onCount = commands.on || 0;
    const offCount = commands.off || 0;
    const autoCount = commands.auto || 0;

    html += `
      <div class="sensor-card">

        <div class="sensor-head">
          <div class="sensor-name-row">
            <div class="sensor-indicator ${indicator}"></div>
            <div>
              <div class="sensor-name">${sensor.name}</div>
              <div class="sensor-loc">${sensor.location}</div>
            </div>
          </div>

          <div style="text-align:right">
            <div class="sensor-count-badge">${sensor.count}</div>
            <div style="font-size:9px;color:var(--muted)">VÉHICULES</div>
          </div>
        </div>

        <div class="sensor-body">

          <div class="stats-grid">
            <div class="stat-box">
              <div class="stat-label">MODE</div>
              <div class="stat-val">${sensor.mode}</div>
            </div>

            <div class="stat-box">
              <div class="stat-label">LED</div>
              <div class="stat-val">${sensor.led_state}</div>
            </div>

            <div class="stat-box">
              <div class="stat-label">ID</div>
              <div class="stat-val">S-${sensor.sensor_id}</div>
            </div>

            <div class="stat-box">
              <div class="stat-label">HEURES ON</div>
              <div class="stat-val">${sensor.usage_stats.total_on_hours}h</div>
            </div>

            <div class="stat-box">
              <div class="stat-label">ÉNERGIE</div>
              <div class="stat-val">${sensor.usage_stats.energy_wh}Wh</div>
            </div>

            <div class="stat-box">
              <div class="stat-label">DERNIÈRE</div>
              <div class="stat-val">${sensor.usage_stats.last_action}</div>
            </div>

            <div class="stat-box">
              <div class="stat-label">CMD ON</div>
              <div class="stat-val">${onCount}</div>
            </div>

            <div class="stat-box">
              <div class="stat-label">CMD OFF</div>
              <div class="stat-val">${offCount}</div>
            </div>

            <div class="stat-box">
              <div class="stat-label">CMD AUTO</div>
              <div class="stat-val">${autoCount}</div>
            </div>
          </div>

          <div class="led-bar">
            <button class="led-btn led-on" onclick="sendCommand(${sensor.sensor_id}, 'on')">
              LED ON
            </button>

            <button class="led-btn led-off" onclick="sendCommand(${sensor.sensor_id}, 'off')">
              LED OFF
            </button>

            <button class="led-btn led-auto" onclick="sendCommand(${sensor.sensor_id}, 'auto')">
              AUTO
            </button>
          </div>

        </div>
      </div>
    `;
  });

  document.getElementById("sensor-list").innerHTML = html;
}

async function sendCommand(sensorId, action){
  const payload = {
    sensor_id: sensorId,
    action: action
  };

  await fetch("/control", {
    method: "POST",
    headers: {
      "Content-Type": "application/json"
    },
    body: JSON.stringify(payload)
  });

  addLog("traffic/led/control", JSON.stringify(payload));

  addActivity(
    `Commande envoyée : capteur ${sensorId} → ${action.toUpperCase()}`
  );

  loadData();
}

setInterval(loadData, 2000);
loadData();
</script>

</body>
</html>
""")


@app.route("/control", methods=["POST"])
def control():
    data = request.json

    mqtt_client.publish(
        "traffic/led/control",
        json.dumps(data)
    )

    return jsonify({"status": "ok"})


@app.route("/data")
def data():
    sensors = list(metadata_collection.find({}, {"_id": 0}))

    total_energy_wh = 0
    total_on_hours_global = 0

    for sensor in sensors:
        sensor_id = sensor["sensor_id"]

        # ================= INFLUX COUNT 24H =================

        query = f'''
        from(bucket: "{INFLUX_BUCKET}")
          |> range(start: -24h)
          |> filter(fn: (r) => r["_measurement"] == "vehicle_count")
          |> filter(fn: (r) => r["sensor_id"] == "{sensor_id}")
          |> sum()
        '''

        result = query_api.query(
            org=INFLUX_ORG,
            query=query
        )

        count = 0

        for table in result:
            for record in table.records:
                count = record.get_value()

        sensor["count"] = count if count else 0

        # ================= USAGE + ENERGY =================

        usage = usage_collection.find_one(
            {"sensor_id": sensor_id},
            {"_id": 0}
        )

        if usage:
            total_on_seconds = usage.get("total_on_seconds", 0)

            # Si la LED est actuellement ON, on ajoute le temps courant
            if sensor.get("led_state") == "on" and sensor.get("last_on_time"):
                now = datetime.utcnow()
                last_on_time = sensor.get("last_on_time")
                current_on_seconds = (now - last_on_time).total_seconds()
                total_on_seconds += current_on_seconds

            total_on_hours = round(total_on_seconds / 3600, 2)
            energy_wh = round(LED_POWER_WATT * total_on_hours, 2)

            sensor["usage_stats"] = {
                "commands": usage.get("commands", {}),
                "total_on_hours": total_on_hours,
                "energy_wh": energy_wh,
                "last_action": usage.get("last_action", "-")
            }

        else:
            total_on_hours = 0
            energy_wh = 0

            sensor["usage_stats"] = {
                "commands": {},
                "total_on_hours": 0,
                "energy_wh": 0,
                "last_action": "-"
            }

        total_energy_wh += energy_wh
        total_on_hours_global += total_on_hours

    total = sum(sensor["count"] for sensor in sensors)

    return jsonify({
        "total": total,
        "sensors": sensors,
        "energy_total_wh": round(total_energy_wh, 2),
        "total_on_hours": round(total_on_hours_global, 2)
    })


if __name__ == "__main__":
    app.run(debug=True, port=5000)