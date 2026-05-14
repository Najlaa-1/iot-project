import serial
import json
from datetime import datetime
import paho.mqtt.client as mqtt
from influxdb_client import InfluxDBClient, Point
from pymongo import MongoClient

# CONFIG
ARDUINO_PORT = "COM5"
BAUD_RATE = 9600

MQTT_BROKER = "localhost"
MQTT_PORT = 1883

INFLUX_URL = "http://localhost:8086"
INFLUX_TOKEN = "DbF1YfI-xcoamXJ1j7rHi48bny7OswNM7ZZmjhzfYzfbU2rmL7a12NfCebbU01bWKnY64CJiUCcFc1UhUScJzg=="
INFLUX_ORG = "EMSI"
INFLUX_BUCKET = "traffic_data"

MONGO_URL = "mongodb://localhost:27017/"

# CONNECTIONS
arduino = serial.Serial(ARDUINO_PORT, BAUD_RATE, timeout=1)

mqtt_client = mqtt.Client()
mqtt_client.connect(MQTT_BROKER, MQTT_PORT)

influx_client = InfluxDBClient(
    url=INFLUX_URL,
    token=INFLUX_TOKEN,
    org=INFLUX_ORG
)

write_api = influx_client.write_api()

mongo_client = MongoClient(MONGO_URL)
db = mongo_client["iot_traffic"]

metadata_collection = db["sensors"]
usage_collection = db["led_usage"]

# MQTT COMMANDS
def on_message(client, userdata, msg):
    data = json.loads(msg.payload.decode())

    sensor_id = data["sensor_id"]
    action = data["action"]

    now = datetime.utcnow()

    sensor = metadata_collection.find_one({"sensor_id": sensor_id}) or {}

    if action == "auto":
        command = f"AUTO:{sensor_id}\n"
        mode = "auto"
        led_state = "auto"

    elif action == "on":
        command = f"ON:{sensor_id}\n"
        mode = "manual"
        led_state = "on"

    elif action == "off":
        command = f"OFF:{sensor_id}\n"
        mode = "manual"
        led_state = "off"
    else:
        return

    arduino.write(command.encode())

    # Calcul temps ON
    previous_state = sensor.get("led_state")
    last_on_time = sensor.get("last_on_time")

    added_seconds = 0

    if previous_state == "on" and action != "on" and last_on_time:
        added_seconds = (now - last_on_time).total_seconds()

    update_data = {
        "mode": mode,
        "led_state": led_state,
        "updated_at": now
    }

    if action == "on":
        update_data["last_on_time"] = now

    if action == "off":
        update_data["last_on_time"] = None

    metadata_collection.update_one(
        {"sensor_id": sensor_id},
        {"$set": update_data},
        upsert=True
    )

    # STAT + ENERGY
    usage_collection.update_one(
        {"sensor_id": sensor_id},
        {
            "$inc": {
                f"commands.{action}": 1,
                "total_on_seconds": added_seconds
            },
            "$set": {
                "last_action": action,
                "last_action_at": now
            }
        },
        upsert=True
    )

    print("Commande envoyée:", command.strip())

mqtt_client.on_message = on_message
mqtt_client.subscribe("traffic/led/control")
mqtt_client.loop_start()

# LOOP
while True:
    line = arduino.readline().decode(errors="ignore").strip()

    if line.startswith("COUNT:"):
        sensor_id = int(line.split(":")[1])

        point = (
            Point("vehicle_count")
            .tag("sensor_id", str(sensor_id))
            .field("count", 1)
        )

        write_api.write(
            bucket=INFLUX_BUCKET,
            org=INFLUX_ORG,
            record=point
        )

        print("Vehicle:", sensor_id)