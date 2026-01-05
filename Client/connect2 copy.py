import subprocess
import xml.etree.ElementTree as ET

REMOTE_HOST = "10.1.1.139"
CHANNEL = "Microsoft-Windows-PrintService/Operational"

def fetch_print_logs(remote_host=REMOTE_HOST, max_events=200):
    """
    Fetch print logs (EventID 307 = DocumentPrinted) from remote host.
    Returns a list of dicts.
    """
    cmd = [
        "wevtutil",
        "qe", CHANNEL,
        f"/r:{remote_host}",
        "/f:xml",
        f"/c:{max_events}",
        "/rd:true",
        # Only printing events (307). Remove this line if you want all events.
        '/q:*[System[(EventID=307)]]'
    ]

    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(f"wevtutil failed: {result.stderr.strip()}")

    # Make the XML valid by wrapping all <Event>... in a root node
    xml_text = "<Events>" + result.stdout + "</Events>"
    root = ET.fromstring(xml_text)

    ns = {
        "e": "http://schemas.microsoft.com/win/2004/08/events/event",
        "ps": "http://manifests.microsoft.com/win/2005/08/windows/printing/spooler/core/events",
    }

    events = []

    for ev in root.findall("e:Event", ns):
        system = ev.find("e:System", ns)
        if system is None:
            continue

        event_id = int(system.find("e:EventID", ns).text)
        time_created = system.find("e:TimeCreated", ns).attrib.get("SystemTime")

        # --- KEY PART: read from UserData / DocumentPrinted ---
        userdata = ev.find("e:UserData", ns)
        doc_node = None
        if userdata is not None:
            doc_node = userdata.find("ps:DocumentPrinted", ns)

        data_map = {}
        if doc_node is not None:
            for child in doc_node:
                # child.tag looks like {ns}Param1 -> keep just "Param1"
                tag_name = child.tag.split("}", 1)[-1]
                data_map[tag_name] = child.text

        # mapping based on Microsoft docs / community examples
        # Param1 = Job ID
        # Param2 = Document name
        # Param3 = User
        # Param4 = Client machine
        # Param5 = Printer name
        # Param6 = Port / queue
        # Param7 = Size bytes
        # Param8 = Pages printed :contentReference[oaicite:1]{index=1}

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


if __name__ == "__main__":
    try:
        logs = fetch_print_logs(REMOTE_HOST, max_events=1000)
        for i, evt in enumerate(logs, start=1):
            print(evt)
            break
    except Exception as e:
        print("ERROR:", e)
