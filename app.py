from flask import Flask, render_template, jsonify
import json
import os
from datetime import datetime, timedelta

app = Flask(__name__)

# ================= CONFIG =================
DATA_FILE = "decoded_api_data.jsonl"
ONLINE_MINUTES = 20   # modem online threshold


# ================= HELPERS =================
def read_logs():
    """Read all logs from JSONL file"""
    logs = []
    if not os.path.exists(DATA_FILE):
        return logs

    with open(DATA_FILE, "r", encoding="utf-8") as f:
        for line in f:
            if line.strip():
                logs.append(json.loads(line))
    return logs


def get_latest_modems():
    """Return latest status of each modem"""
    modems = {}
    logs = read_logs()

    for l in logs:
        imei = l.get("device_id")
        fetched_at = l.get("fetched_at")
        if not imei or not fetched_at:
            continue

        try:
            t = datetime.strptime(fetched_at, "%Y-%m-%d %H:%M:%S")
            modems[imei] = t
        except ValueError:
            continue

    now = datetime.now()
    result = []

    for imei, t in modems.items():
        status = "ONLINE" if (now - t) <= timedelta(minutes=ONLINE_MINUTES) else "OFFLINE"
        result.append({
            "imei": imei,
            "status": status,
            "last_seen": t.strftime("%Y-%m-%d %H:%M:%S")
        })

    return sorted(result, key=lambda x: x["imei"])


def get_device_logs(imei):
    """Prepare logs in chart-friendly format"""
    out = []
    logs = read_logs()

    for l in logs:
        if l.get("device_id") != imei:
            continue

        fetched_at = l.get("fetched_at")
        data_list = l.get("data", [])

        if not fetched_at or not isinstance(data_list, list):
            continue

        for row in data_list:
            upload_time = row.get("upload_time")
            if not upload_time:
                continue

            try:
                # numeric extraction
                def num(val):
                    if val is None:
                        return 0
                    return float(str(val).split()[0])

                out.append({
                    "timestamp": upload_time,
                    "decoded_measurements": {
                        "transient_flow": num(row.get("instantaneous_flow")),
                        "total_cumulative_whole": num(row.get("positive_total_flow")),
                        "negative_cumulative_whole": num(row.get("negative_total_flow")),
                        "sampling_value": row.get("empty_pipe_sample", 0)
                    }
                })
            except Exception:
                continue

    # sort by timestamp
    out.sort(key=lambda x: x["timestamp"])
    return out


# ================= ROUTES =================
@app.route("/")
def dashboard():
    return render_template("dashboard.html")


@app.route("/api/modems")
def api_modems():
    return jsonify(get_latest_modems())


@app.route("/logs/<imei>")
def logs_page(imei):
    return render_template("modem_logs.html", imei=imei)


@app.route("/api/logs/<imei>")
def api_logs(imei):
    return jsonify(get_device_logs(imei))


# ================= RUN =================
if __name__ == "__main__":
    # IMPORTANT: disable reloader (fixes SystemExit: 3)
    app.run(host="0.0.0.0", port=5000, debug=False, use_reloader=False)
