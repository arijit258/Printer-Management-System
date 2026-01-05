# # logs/utils/https_fetch.py

# import socket
# import ssl
# import hashlib
# import json
# from datetime import datetime

# from django.conf import settings


# # Default HTTPS port for the print log API (your Flask server)
# PRINTSERVER_HTTPS_PORT = getattr(settings, "PRINTSERVER_HTTPS_PORT", 9443)

# # Host header the app expects (because https://localhost:9443/logs works on the server)
# PRINTSERVER_HOST_HEADER = getattr(settings, "PRINTSERVER_HOST_HEADER", "localhost")

# # SHA256 fingerprint of wildcard_hpl_co_in.crt (your server cert)
# # This is the value you already used in your working socket code.
# PRINTSERVER_EXPECTED_CERT_SHA256 = getattr(
#     settings,
#     "PRINTSERVER_EXPECTED_CERT_SHA256",
#     "5EB1362F17BA6CE6991BCAEF83301854B5B40F57AEC5699888BA0478DD427B52",
# )


# def _get_tls_connection(ip_or_host: str, port: int) -> ssl.SSLSocket:
#     """
#     Open a raw TCP connection and wrap it in TLS,
#     without CA validation (we will pin the cert ourselves).
#     """
#     context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
#     context.check_hostname = False
#     context.verify_mode = ssl.CERT_NONE  # we do our own pinning

#     raw_sock = socket.create_connection((ip_or_host, port), timeout=30)
#     tls_sock = context.wrap_socket(raw_sock, server_hostname=ip_or_host)
#     return tls_sock


# def _assert_pinned_cert(tls_sock: ssl.SSLSocket):
#     """
#     Certificate pinning:
#     - Read the leaf certificate from the TLS connection
#     - Compare SHA256 with PRINTSERVER_EXPECTED_CERT_SHA256
#     """
#     der_cert = tls_sock.getpeercert(binary_form=True)
#     fp = hashlib.sha256(der_cert).hexdigest().upper()

#     if fp != PRINTSERVER_EXPECTED_CERT_SHA256:
#         raise RuntimeError(
#             f"Server certificate fingerprint mismatch!\n"
#             f"Expected: {PRINTSERVER_EXPECTED_CERT_SHA256}\n"
#             f"Got     : {fp}"
#         )


# def _http_get_raw_body(ip_or_host: str, port: int, path: str) -> str:
#     """
#     Perform a simple HTTP GET over the pinned TLS connection
#     and return the raw response body as text.
#     """
#     tls_sock = _get_tls_connection(ip_or_host, port)

#     try:
#         # 1) Pin the certificate
#         _assert_pinned_cert(tls_sock)

#         # 2) Build HTTP request
#         request_lines = [
#             f"GET {path} HTTP/1.1",
#             f"Host: {PRINTSERVER_HOST_HEADER}",
#             "Connection: close",
#             "",
#             "",
#         ]
#         request_data = "\r\n".join(request_lines).encode("utf-8")

#         # 3) Send request
#         tls_sock.sendall(request_data)

#         # 4) Receive full response
#         chunks = []
#         while True:
#             data = tls_sock.recv(4096)
#             if not data:
#                 break
#             chunks.append(data)

#         raw_response = b"".join(chunks).decode("utf-8", errors="replace")

#         # 5) Split headers/body
#         if "\r\n\r\n" in raw_response:
#             _, body = raw_response.split("\r\n\r\n", 1)
#         else:
#             body = raw_response

#         return body

#     finally:
#         tls_sock.close()


# def fetch_print_logs_https(server_host: str, max_events: int = 200):
#     """
#     High-level function used by the management command.

#     - Connects over HTTPS (TLS) to the given server_host on PRINTSERVER_HTTPS_PORT
#     - Uses certificate pinning for server authentication
#     - Calls /logs?max=N on the remote API
#     - Normalizes the result into a list of dicts with keys:
#         event_id, time_created (datetime), job_id, document,
#         user, client, printer, port_or_queue, size_bytes, pages
#     """

#     # server_host is taken from PrintServer.host (e.g. "10.1.1.139")
#     ip_or_host = server_host
#     path = f"/logs?max={max_events}"

#     body = _http_get_raw_body(ip_or_host, PRINTSERVER_HTTPS_PORT, path)

#     try:
#         raw_data = json.loads(body)
#     except json.JSONDecodeError as e:
#         raise RuntimeError(f"Invalid JSON from {server_host}: {e} | body={body[:200]}")

#     if not isinstance(raw_data, list):
#         raise RuntimeError(f"Unexpected JSON shape from {server_host}: {type(raw_data)}")

#     normalized = []

#     for ev in raw_data:
#         if not isinstance(ev, dict):
#             continue

#         # These keys come from your Flask /logs API (EventID, TimeCreated, etc.)
#         # Adjust if your API uses slightly different field names.
#         event_id = ev.get("EventID")
#         time_str = ev.get("TimeCreated")
#         job_id = ev.get("JobId")
#         document = ev.get("Document")
#         user = ev.get("User")
#         client = ev.get("Client")
#         printer = ev.get("Printer")
#         port_or_queue = ev.get("PortOrQueue")
#         size_bytes = ev.get("SizeBytes")
#         pages = ev.get("Pages")

#         # Parse time_created into datetime if we have a string
#         dt = None
#         if isinstance(time_str, str):
#             # Example: "2025-11-27T06:48:52.9784417Z"
#             try:
#                 dt = datetime.fromisoformat(time_str.replace("Z", "+00:00"))
#             except ValueError:
#                 dt = None

#         normalized.append(
#             {
#                 "event_id": event_id,
#                 "time_created": dt,
#                 "job_id": job_id,
#                 "document": document,
#                 "user": user,
#                 "client": client,
#                 "printer": printer,
#                 "port_or_queue": port_or_queue,
#                 "size_bytes": size_bytes,
#                 "pages": pages,
#             }
#         )

#     return normalized


# logs/utils/https_fetch.py

import socket
import ssl
import hashlib
import json
from datetime import datetime
from urllib.parse import urlencode

from django.conf import settings

PRINTSERVER_HTTPS_PORT = getattr(settings, "PRINTSERVER_HTTPS_PORT", 9443)
PRINTSERVER_HOST_HEADER = getattr(settings, "PRINTSERVER_HOST_HEADER", "localhost")

PRINTSERVER_EXPECTED_CERT_SHA256 = getattr(
    settings,
    "PRINTSERVER_EXPECTED_CERT_SHA256",
    "5EB1362F17BA6CE6991BCAEF83301854B5B40F57AEC5699888BA0478DD427B52",
)


def _get_tls_connection(ip_or_host: str, port: int) -> ssl.SSLSocket:
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    context.check_hostname = False
    context.verify_mode = ssl.CERT_NONE
    raw_sock = socket.create_connection((ip_or_host, port), timeout=30)
    return context.wrap_socket(raw_sock, server_hostname=ip_or_host)


def _assert_pinned_cert(tls_sock: ssl.SSLSocket):
    der_cert = tls_sock.getpeercert(binary_form=True)
    fp = hashlib.sha256(der_cert).hexdigest().upper()
    if fp != PRINTSERVER_EXPECTED_CERT_SHA256:
        raise RuntimeError(
            f"Server certificate fingerprint mismatch!\n"
            f"Expected: {PRINTSERVER_EXPECTED_CERT_SHA256}\n"
            f"Got     : {fp}"
        )


def _http_get_raw_body(ip_or_host: str, port: int, path: str) -> str:
    tls_sock = _get_tls_connection(ip_or_host, port)
    try:
        _assert_pinned_cert(tls_sock)

        request_lines = [
            f"GET {path} HTTP/1.1",
            f"Host: {PRINTSERVER_HOST_HEADER}",
            "Connection: close",
            "",
            "",
        ]
        tls_sock.sendall("\r\n".join(request_lines).encode("utf-8"))

        chunks = []
        while True:
            data = tls_sock.recv(4096)
            if not data:
                break
            chunks.append(data)

        raw_response = b"".join(chunks).decode("utf-8", errors="replace")
        if "\r\n\r\n" in raw_response:
            _, body = raw_response.split("\r\n\r\n", 1)
        else:
            body = raw_response
        return body
    finally:
        tls_sock.close()


def _parse_timecreated(time_str: str):
    """
    Handles strings like:
    2025-11-27T06:48:52.9784417Z  (7 fractional digits)
    Python supports up to 6 microseconds, so we trim.
    """
    if not isinstance(time_str, str) or not time_str.strip():
        return None

    s = time_str.strip()
    if s.endswith("Z"):
        s = s[:-1] + "+00:00"

    # Trim fractional seconds to 6 digits if present
    # e.g. 06:48:52.9784417+00:00 -> 06:48:52.978441+00:00
    if "." in s:
        head, tail = s.split(".", 1)
        frac = tail
        tz_part = ""
        if "+" in tail:
            frac, tz_part = tail.split("+", 1)
            tz_part = "+" + tz_part
        elif "-" in tail[1:]:
            # timezone like -05:00 (avoid the date's '-' confusion by searching after index 1)
            idx = tail[1:].find("-")
            if idx != -1:
                idx += 1
                frac, tz_part = tail[:idx], tail[idx:]

        frac = "".join([c for c in frac if c.isdigit()])
        frac = (frac + "000000")[:6]  # pad then cut to 6
        s = f"{head}.{frac}{tz_part}"

    try:
        return datetime.fromisoformat(s)
    except ValueError:
        return None


def fetch_print_logs_https(server_host: str, max_events: int = 200, since=None, before=None):
    """
    Fetch logs from remote API.

    Current server supports: /logs?max=N
    To truly fetch ALL logs, your server MUST support either:
      - since=<iso> (return logs strictly after since)
      - before=<iso> (return logs strictly before before)
      - cursor paging
    """
    ip_or_host = server_host

    params = {"max": max_events}

    # These will work only if your Flask API supports them.
    if since is not None:
        params["since"] = since.isoformat()
    if before is not None:
        params["before"] = before.isoformat()

    path = "/logs?" + urlencode(params)

    body = _http_get_raw_body(ip_or_host, PRINTSERVER_HTTPS_PORT, path)

    try:
        raw_data = json.loads(body)
    except json.JSONDecodeError as e:
        raise RuntimeError(f"Invalid JSON from {server_host}: {e} | body={body[:200]}")

    if not isinstance(raw_data, list):
        raise RuntimeError(f"Unexpected JSON shape from {server_host}: {type(raw_data)}")

    normalized = []
    for ev in raw_data:
        if not isinstance(ev, dict):
            continue

        dt = _parse_timecreated(ev.get("TimeCreated"))

        normalized.append(
            {
                "event_id": ev.get("EventID"),
                "time_created": dt,
                "job_id": ev.get("JobId"),
                "document": ev.get("Document"),
                "user": ev.get("User"),
                "client": ev.get("Client"),
                "printer": ev.get("Printer"),
                "port_or_queue": ev.get("PortOrQueue"),
                "size_bytes": ev.get("SizeBytes"),
                "pages": ev.get("Pages"),
            }
        )

    return normalized
