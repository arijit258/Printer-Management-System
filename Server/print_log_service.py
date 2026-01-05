# print_logs_server.py  (server)

import subprocess
import xml.etree.ElementTree as ET
from flask import Flask, request, jsonify

CHANNEL = "Microsoft-Windows-PrintService/Operational"
app = Flask(__name__)

# Windows Event XML namespace
NS = {"e": "http://schemas.microsoft.com/win/2004/08/events/event"}

def _run_wevtutil(query_xpath: str | None, max_events: int) -> str:
    cmd = [
        "wevtutil",
        "qe", CHANNEL,
        "/f:xml",
        f"/c:{max_events}",
        "/rd:true",
    ]
    if query_xpath:
        cmd.append(f"/q:{query_xpath}")

    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(f"wevtutil failed: {result.stderr.strip()}")
    return result.stdout

def _parse_common_event_fields(ev: ET.Element) -> dict:
    system = ev.find("e:System", NS)
    if system is None:
        return {}

    def _text(path: str):
        node = system.find(path, NS)
        return node.text if node is not None else None

    event_id = _text("e:EventID")
    provider_node = system.find("e:Provider", NS)
    provider = provider_node.attrib.get("Name") if provider_node is not None else None

    time_created_node = system.find("e:TimeCreated", NS)
    time_created = time_created_node.attrib.get("SystemTime") if time_created_node is not None else None

    record_id = _text("e:EventRecordID")
    level = _text("e:Level")
    task = _text("e:Task")
    opcode = _text("e:Opcode")
    computer = _text("e:Computer")

    # EventData (most non-307 events use this)
    event_data = {}
    event_data_node = ev.find("e:EventData", NS)
    if event_data_node is not None:
        for d in event_data_node.findall("e:Data", NS):
            name = d.attrib.get("Name") or "Data"
            # Multiple unnamed Data tags can appear; keep them unique
            if name in event_data:
                # convert to list if repeated
                if not isinstance(event_data[name], list):
                    event_data[name] = [event_data[name]]
                event_data[name].append(d.text)
            else:
                event_data[name] = d.text

    # UserData (some events use UserData, but structure varies)
    user_data = {}
    user_data_node = ev.find("e:UserData", NS)
    if user_data_node is not None:
        # Keep a shallow key/value representation where possible
        for child in list(user_data_node):
            tag = child.tag.split("}", 1)[-1]
            # store inner children if any, else text
            if list(child):
                tmp = {}
                for sub in list(child):
                    subtag = sub.tag.split("}", 1)[-1]
                    tmp[subtag] = sub.text
                user_data[tag] = tmp
            else:
                user_data[tag] = child.text

    return {
        "EventID": int(event_id) if event_id and event_id.isdigit() else event_id,
        "TimeCreated": time_created,
        "Provider": provider,
        "EventRecordID": int(record_id) if record_id and record_id.isdigit() else record_id,
        "Level": int(level) if level and level.isdigit() else level,
        "Task": int(task) if task and task.isdigit() else task,
        "Opcode": int(opcode) if opcode and opcode.isdigit() else opcode,
        "Computer": computer,
        "EventData": event_data,
        "UserData": user_data,
    }

# -------------------------
# Existing 307-only function
# -------------------------
def fetch_local_print_logs(max_events=200):
    xml_out = _run_wevtutil(query_xpath="*[System[(EventID=307)]]", max_events=max_events)
    xml_text = "<Events>" + xml_out + "</Events>"
    root = ET.fromstring(xml_text)

    # original namespaces used by DocumentPrinted
    ns = {
        "e": "http://schemas.microsoft.com/win/2004/08/events/event",
        "ps": "http://manifests.microsoft.com/win/2005/08/windows/printing/spooler/core/events",
    }

    events = []
    for ev in root.findall("e:Event", ns):
        system = ev.find("e:System", ns)
        if system is None:
            continue

        event_id_node = system.find("e:EventID", ns)
        if event_id_node is None or not event_id_node.text:
            continue

        event_id = int(event_id_node.text)
        time_created_node = system.find("e:TimeCreated", ns)
        time_created = time_created_node.attrib.get("SystemTime") if time_created_node is not None else None

        userdata = ev.find("e:UserData", ns)
        doc_node = userdata.find("ps:DocumentPrinted", ns) if userdata is not None else None

        data_map = {}
        if doc_node is not None:
            for child in doc_node:
                tag_name = child.tag.split("}", 1)[-1]
                data_map[tag_name] = child.text

        events.append({
            "EventID": event_id,
            "TimeCreated": time_created,
            "JobId": data_map.get("Param1"),
            "Document": data_map.get("Param2"),
            "User": data_map.get("Param3"),
            "Client": data_map.get("Param4"),
            "Printer": data_map.get("Param5"),
            "PortOrQueue": data_map.get("Param6"),
            "SizeBytes": data_map.get("Param7"),
            "Pages": data_map.get("Param8"),
            "Raw": data_map,
        })

    return events

# -------------------------
# NEW: fetch all except 307
# -------------------------
def fetch_print_logs_except_307(max_events=200):
    # XPath: everything in the channel where EventID is NOT 307
    xml_out = _run_wevtutil(query_xpath="*[System[(EventID!=307)]]", max_events=max_events)
    xml_text = "<Events>" + xml_out + "</Events>"
    root = ET.fromstring(xml_text)

    events = []
    for ev in root.findall("e:Event", NS):
        parsed = _parse_common_event_fields(ev)
        if not parsed:
            continue
        # Safety: ensure 307 excluded even if filter behaves oddly
        if parsed.get("EventID") == 307:
            continue
        events.append(parsed)

    return events

# -------------------------
# Routes
# -------------------------
@app.get("/logs")
def get_logs():
    max_param = request.args.get("max", "200")
    try:
        max_events = int(max_param)
    except ValueError:
        max_events = 200

    try:
        logs = fetch_local_print_logs(max_events=max_events)
        return jsonify(logs)
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.get("/logs_non307")
def get_logs_non307():
    max_param = request.args.get("max", "200")
    try:
        max_events = int(max_param)
    except ValueError:
        max_events = 200

    try:
        logs = fetch_print_logs_except_307(max_events=max_events)
        return jsonify(logs)
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.get("/health")
def health():
    return jsonify({"status": "ok"}), 200


if __name__ == "__main__":
    SERVER_CERT_CHAIN = r"C:\print_api\wildcard_fullchain.pem"
    SERVER_KEY        = r"C:\print_api\server.key"

    app.run(
        host="0.0.0.0",
        port=9443,
        ssl_context=(SERVER_CERT_CHAIN, SERVER_KEY),
        debug=False,
    )
