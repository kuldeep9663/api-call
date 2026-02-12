# import json
# import time
# import requests
# import os

# # ================= CONFIG =================
# JSON_FILE = "decoded_api_data.jsonl"
# POST_URL = "https://aarohimonitoring.onrender.com/cron-chaina-store"
# CHECK_INTERVAL = 1
# OFFSET_FILE = "file_offset.txt"
# # ==========================================


# def load_last_position():
#     if os.path.exists(OFFSET_FILE):
#         return int(open(OFFSET_FILE).read())
#     return 0


# def save_last_position(pos):
#     with open(OFFSET_FILE, "w") as f:
#         f.write(str(pos))


# def send_to_api(payload):
#     try:
#         r = requests.post(POST_URL, json=payload, timeout=10)
#         if r.status_code == 200:
#             print("✅ Sent successfully")
#             return True
#         else:
#             print(f"⚠️ Failed {r.status_code}: {r.text}")
#             return False
#     except Exception as e:
#         print("❌ API Error:", e)
#         return False


# def monitor_json_file():
#     last_position = load_last_position()
#     print("🚀 Monitoring started from byte:", last_position)

#     while True:
#         try:
#             if not os.path.exists(JSON_FILE):
#                 time.sleep(CHECK_INTERVAL)
#                 continue

#             with open(JSON_FILE, "r", encoding="utf-8") as file:
#                 file.seek(last_position)
#                 lines = file.readlines()
#                 new_position = file.tell()  # ✅ SAFE here

#             for line in lines:
#                 line = line.strip()
#                 if not line:
#                     continue

#                 try:
#                     data = json.loads(line)
#                     print("📤 Sending:", data)

#                     if send_to_api(data):
#                         last_position = new_position
#                         save_last_position(last_position)

#                 except json.JSONDecodeError:
#                     print("⚠️ Invalid JSON skipped")

#         except Exception as e:
#             print("❌ Monitoring Error:", e)

#         time.sleep(CHECK_INTERVAL)


# if __name__ == "__main__":
#     monitor_json_file()
import json
import time
import requests
import os

# ================= CONFIG =================
JSON_FILES = [
    "decoded_api_data.jsonl",
    "d:\Flow-Meter-Server\final-code\Json type formate\decord_result.jsonl"
]

POST_URL = "https://aarohimonitoring.com/api/cron-chaina-store"
CHECK_INTERVAL = 1
TIMEOUT = 10
OFFSET_DIR = "offsets"
# =========================================

os.makedirs(OFFSET_DIR, exist_ok=True)


# ---------- OFFSET HANDLING ----------
def offset_path(file):
    return os.path.join(OFFSET_DIR, os.path.basename(file) + ".offset")


def load_offset(file):
    try:
        return int(open(offset_path(file)).read())
    except:
        return 0


def save_offset(file, pos):
    with open(offset_path(file), "w") as f:
        f.write(str(pos))


# ---------- HELPERS ----------
def clean_value(v):
    if v is None:
        return "0"
    return str(v).split(" ")[0]


def send_to_api(payload):
    try:
        r = requests.post(POST_URL, data=payload, timeout=TIMEOUT)
        print("➡️ HTTP:", r.status_code)
        return r.status_code in (200, 201)
    except Exception as e:
        print("❌ API Error:", e)
        return False


# ---------- FORMAT A (decoded_api_data.jsonl) ----------
def build_from_format_a(raw):
    imei = raw.get("imei")
    d = raw.get("decoded_measurements", {})
    if not imei or not d:
        return None

    positive = float(d.get("total_cumulative_whole", 0)) + float(d.get("total_cumulative_decimal", 0))
    negative = float(d.get("negative_cumulative_whole", 0)) + float(d.get("negative_cumulative_decimal", 0))
    cumulative = positive - negative

    flow_records = [
        d.get("flow_record_1", 0),
        d.get("flow_record_2", 0),
        d.get("flow_record_5", 0),
    ]

    return {
        "hardware_id": str(imei),
        "instantaneous_flow": str(d.get("transient_flow", 0)),
        "positive_cumulative_flow": f"{positive:.3f}",
        "negative_cumulative_flow": f"{negative:.3f}",
        "cumulative_flow": f"{cumulative:.3f}",
        "pressure": str(d.get("pressure", 0)),
        "empty_pipe_sample_value": d.get("sampling_value", 0),
        "instantaneous_flow_record": ",".join(f"{x} m³/h" for x in flow_records),
        "time": raw.get("timestamp")
    }


# ---------- FORMAT B (decoded_result.json) ----------
def build_from_format_b(raw):
    device_id = raw.get("device_id")
    data = raw.get("data", [])
    if not device_id or not data:
        return None

    d = data[0]

    positive = float(clean_value(d.get("positive_total_flow")))
    negative = float(clean_value(d.get("negative_total_flow")))
    cumulative = positive - negative

    return {
        "hardware_id": str(device_id),
        "instantaneous_flow": clean_value(d.get("instantaneous_flow")),
        "positive_cumulative_flow": f"{positive:.3f}",
        "negative_cumulative_flow": f"{negative:.3f}",
        "cumulative_flow": f"{cumulative:.3f}",
        "pressure": clean_value(d.get("pressure")),
        "empty_pipe_sample_value": d.get("empty_pipe_sample"),
        "instantaneous_flow_record": d.get("instantaneous_flow_history"),
        "time": d.get("upload_time")
    }


# ---------- AUTO FORMAT DETECTION ----------
def build_payload(raw):
    if "decoded_measurements" in raw:
        return build_from_format_a(raw)
    if "device_id" in raw and "data" in raw:
        return build_from_format_b(raw)
    return None


# ---------- FILE MONITOR ----------
def monitor_file(file):
    pos = load_offset(file)
    print(f"🚀 Monitoring {file} from byte {pos}")

    with open(file, "r", encoding="utf-8") as f:
        f.seek(pos)

        while True:
            start = f.tell()
            line = f.readline()
            if not line:
                break

            try:
                raw = json.loads(line)
                payload = build_payload(raw)

                if not payload:
                    save_offset(file, f.tell())
                    continue

                print("📤 Sending payload:", payload)

                if send_to_api(payload):
                    save_offset(file, f.tell())
                else:
                    f.seek(start)
                    break

            except json.JSONDecodeError:
                save_offset(file, f.tell())


# ---------- MAIN LOOP ----------
def main():
    while True:
        for file in JSON_FILES:
            if os.path.exists(file):
                try:
                    monitor_file(file)
                except Exception as e:
                    print("❌ File error:", e)
        time.sleep(CHECK_INTERVAL)


if __name__ == "__main__":
    main()

