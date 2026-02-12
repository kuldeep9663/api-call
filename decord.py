import json
import time
import os
from datetime import datetime

# ================= FILES =================
INPUT_FILE = "live_api_data.jsonl"
OUTPUT_FILE = "decoded_api_data.jsonl"
STATE_FILE = "decoder_state.txt"

# ================= KEY TRANSLATION MAP =================
KEY_MAP = {
    "瞬时流量": "instantaneous_flow",
    "累计流量": "total_flow",
    "正累计流量": "positive_total_flow",
    "负累计流量": "negative_total_flow",
    "压力": "pressure",
    "空管采样值": "empty_pipe_sample",
    "瞬时流量记录": "instantaneous_flow_history",
    "上传时间": "upload_time"
}

def translate_record(record: dict) -> dict:
    translated = {}
    for k, v in record.items():
        translated[KEY_MAP.get(k, k)] = v
    return translated


# ================= LOAD LAST FILE POSITION =================
last_position = 0
if os.path.exists(STATE_FILE):
    with open(STATE_FILE, "r") as f:
        try:
            last_position = int(f.read().strip())
        except:
            last_position = 0

print("🚀 Continuous Decoder Started")
print("📥 Input :", INPUT_FILE)
print("📤 Output:", OUTPUT_FILE)
print("-" * 60)

# ================= MAIN LOOP =================
while True:
    if not os.path.exists(INPUT_FILE):
        time.sleep(1)
        continue

    with open(INPUT_FILE, "r", encoding="utf-8") as fin:
        fin.seek(last_position)

        for line in fin:
            if not line.strip():
                continue

            try:
                entry = json.loads(line)
            except json.JSONDecodeError:
                continue

            device_id = entry.get("device_id")
            fetched_at = entry.get("fetch_time") or entry.get("fetched_at")
            api_data = entry.get("data", {})

            records = api_data.get("data", [])
            if not isinstance(records, list):
                continue

            translated_records = [
                translate_record(r) for r in records
            ]

            decoded_entry = {
                "device_id": device_id,
                "fetched_at": fetched_at,
                "decoded_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "status": api_data.get("status"),
                "info": api_data.get("info"),
                "data": translated_records
            }

            with open(OUTPUT_FILE, "a", encoding="utf-8") as fout:
                fout.write(json.dumps(decoded_entry, ensure_ascii=False) + "\n")

            print(f"🟢 Decoded new data → {device_id}")

        # save last read position
        last_position = fin.tell()
        with open(STATE_FILE, "w") as f:
            f.write(str(last_position))

    time.sleep(0.5)  # small delay to avoid CPU overuse
