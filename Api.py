# import requests
# import json
# import time
# from datetime import datetime
# import hashlib
# import os

# # ================= API CONFIG =================
# API_URL = "http://120.55.55.127:3060/yrapi/api/userdata"
# USERNAME = "AaroFlow"
# PASSWORD = "A@rohi1109"

# # ================= DEVICES =================
# DEVICE_IDS = [
#     "864452060549332",
#     "864452060553060",
#     "864452060574827",
#     "864452060574850",
#     "864452061044622",
#     "860059054653253",
#     "864452060575576"
# ]

# # ================= SETTINGS =================
# FETCH_INTERVAL = 1 * 60   # 15 minutes (in seconds)

# LOG_FILE = "live_api_data.jsonl"
# STATE_FILE = "last_state.json"

# # ================= LOAD LAST STATE =================
# if os.path.exists(STATE_FILE):
#     with open(STATE_FILE, "r") as f:
#         last_state = json.load(f)
# else:
#     last_state = {}

# print("🚀 Live API Service Started")
# print("⏱ API Call Interval: 15 minutes")
# print("📡 Devices:", DEVICE_IDS)
# print("-" * 60)

# # ================= MAIN LOOP =================
# while True:
#     cycle_start = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
#     print(f"\n🔁 Fetch cycle started at {cycle_start}")

#     for device_id in DEVICE_IDS:
#         print(f"📡 Fetching data for device: {device_id}")

#         payload = {
#             "username": USERNAME,
#             "password": PASSWORD,
#             "number": device_id
#         }

#         try:
#             # ---- API CALL (device-wise) ----
#             response = requests.post(
#                 API_URL,
#                 data=payload,   # form-data (most compatible)
#                 timeout=20
#             )

#             if response.status_code != 200:
#                 print(f"❌ API error for {device_id} | {response.status_code}")
#                 continue

#             data = response.json()

#             # ---- Hash for change detection ----
#             data_hash = hashlib.md5(
#                 json.dumps(data, sort_keys=True).encode()
#             ).hexdigest()

#             # ---- Save only if new data ----
#             if last_state.get(device_id) != data_hash:
#                 last_state[device_id] = data_hash

#                 log_entry = {
#                     "device_id": device_id,
#                     "fetched_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
#                     "data": data
#                 }

#                 with open(LOG_FILE, "a", encoding="utf-8") as f:
#                     f.write(json.dumps(log_entry, ensure_ascii=False) + "\n")

#                 with open(STATE_FILE, "w", encoding="utf-8") as f:
#                     json.dump(last_state, f, indent=4)

#                 print(f"🟢 NEW DATA stored → {device_id}")

#             else:
#                 print(f"⚪ No new data → {device_id}")

#         except requests.exceptions.RequestException as e:
#             print(f"❌ Request failed for {device_id} | {e}")

#     print("✅ Fetch cycle completed")
#     print(f"⏳ Sleeping for 15 minutes...\n")

#     time.sleep(FETCH_INTERVAL)
import requests
import json
import time
from datetime import datetime
import hashlib
import os

# ================= API CONFIG =================
API_URL = "http://120.55.55.127:3060/yrapi/api/userdata"
USERNAME = "Tushar"
PASSWORD = "123456"

# ================= DEVICES =================
DEVICE_IDS = [
    "865661074385942",
    "865661074392781",
    "865661074380307",
    "865661074385405",
    "865661074390108",
    "865661074294755",
    "865661074385355"
]

# ================= SETTINGS =================
FETCH_INTERVAL = 1 * 60   # 15 minutes
REQUEST_TIMEOUT = 20
MAX_RETRIES = 3

LOG_FILE = "live_api_data.jsonl"
STATE_FILE = "last_state.json"

# ================= LOAD LAST STATE =================
if os.path.exists(STATE_FILE):
    with open(STATE_FILE, "r") as f:
        last_state = json.load(f)
else:
    last_state = {}

print("🚀 Live API Service Started")
print("⏱ API Call Interval: 15 minutes")
print("📡 Devices:", DEVICE_IDS)
print("-" * 60)

# ================= MAIN LOOP =================
while True:
    cycle_start = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print(f"\n🔁 Fetch cycle started at {cycle_start}")

    for device_id in DEVICE_IDS:
        print(f"\n📡 Fetching data for device: {device_id}")

        payload = {
            "username": USERNAME,
            "password": PASSWORD,
            "number": device_id
        }

        success = False

        for attempt in range(1, MAX_RETRIES + 1):
            try:
                response = requests.post(
                    API_URL,
                    data=payload,
                    timeout=REQUEST_TIMEOUT
                )

                if response.status_code != 200:
                    print(f"❌ HTTP {response.status_code} | Attempt {attempt}")
                    continue

                data = response.json()

                data_hash = hashlib.md5(
                    json.dumps(data, sort_keys=True).encode()
                ).hexdigest()

                if last_state.get(device_id) != data_hash:
                    last_state[device_id] = data_hash

                    log_entry = {
                        "device_id": device_id,
                        "fetched_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                        "data": data
                    }

                    with open(LOG_FILE, "a", encoding="utf-8") as f:
                        f.write(json.dumps(log_entry, ensure_ascii=False) + "\n")

                    with open(STATE_FILE, "w", encoding="utf-8") as f:
                        json.dump(last_state, f, indent=4)

                    print("🟢 NEW DATA stored")

                else:
                    print("⚪ No new data")

                success = True
                break  # success → stop retrying

            except requests.exceptions.ConnectTimeout:
                print(f"⏳ Timeout | Attempt {attempt}/{MAX_RETRIES}")

            except requests.exceptions.ConnectionError:
                print(f"🔌 Connection error | Attempt {attempt}/{MAX_RETRIES}")

            except requests.exceptions.RequestException as e:
                print(f"❌ Request failed | {e}")
                break

            time.sleep(2)

        if not success:
            print(f"🚫 Device skipped after {MAX_RETRIES} attempts")

    print("\n✅ Fetch cycle completed")
    print("⏳ Sleeping for 15 minutes...\n")
    time.sleep(FETCH_INTERVAL)
