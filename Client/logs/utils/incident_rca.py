# from collections import Counter, defaultdict
# from django.utils.dateparse import parse_datetime

# # Simple mapping for your key event types
# INCIDENT_MAP = {
#     842: ("Driver issue", "Driver sandbox / print processor issue"),
#     805: ("Render/Spool issue", "Rendering diagnostics indicates pipeline issue"),
#     808: ("Job deleted", "User/system cancelled the job"),
#     372: ("Spooler warning", "Spooler warning (queue, port, or permissions)"),
#     801: ("Job processing", "Job entered processing diagnostics stage"),
#     800: ("Job diagnostics", "Job diagnostics stage triggered"),
#     300: ("Printer created", "Printer queue mapping created/redirected"),
#     306: ("Printer set", "Printer settings changed/redirected"),
# }

# def _extract_job_printer_driver(ev):
#     job_id = None
#     printer = None
#     driver = None

#     ud = ev.get("UserData") or {}
#     if isinstance(ud, dict):
#         for payload in ud.values():
#             if isinstance(payload, dict):
#                 job_id = job_id or payload.get("JobId")
#                 printer = printer or payload.get("Printer") or payload.get("Param1")
#                 driver = driver or payload.get("Driver")
#     return (str(job_id) if job_id else None, printer, driver)

# def build_rca_from_events(events):
#     """
#     Input: list of raw JSON incident events
#     Output: list of RCA dicts
#     """
#     # group by printer
#     by_printer = defaultdict(list)
#     for ev in events:
#         _, printer, _ = _extract_job_printer_driver(ev)
#         by_printer[printer or "Unknown"].append(ev)

#     rcas = []
#     for printer, evs in by_printer.items():
#         ids = [e.get("EventID") for e in evs]
#         c = Counter(ids)

#         # pick top incident signal
#         priority = [842, 805, 372, 808, 800, 801, 300, 306]
#         top = next((x for x in priority if c.get(x, 0) > 0), None)

#         if not top:
#             continue

#         incident_type, root_hint = INCIDENT_MAP.get(top, ("Unknown incident", "Unknown root cause"))

#         # confidence heuristic
#         confidence = 0.45
#         if c.get(842, 0) >= 2:
#             confidence += 0.25
#         if c.get(805, 0) >= 2:
#             confidence += 0.20
#         if c.get(372, 0) >= 3:
#             confidence += 0.10
#         confidence = min(0.95, confidence)

#         # evidence
#         evidence = [
#             f"Counts: 842={c.get(842,0)}, 805={c.get(805,0)}, 372={c.get(372,0)}, 808={c.get(808,0)}",
#             f"Most frequent EventIDs: {c.most_common(4)}"
#         ]

#         # recommended actions (printer-wise)
#         actions = []
#         if c.get(842, 0) > 0:
#             actions += [
#                 "Update/rollback printer driver to a stable version.",
#                 "Check print processor settings (e.g., WinPrint) and driver isolation.",
#                 "Verify driver package compatibility (x64) and reinstall if needed."
#             ]
#         if c.get(805, 0) > 0:
#             actions += [
#                 "Test with reduced DPI / grayscale for large documents.",
#                 "Check spool folder space and permissions.",
#                 "Restart spooler if render pipeline repeatedly stalls."
#             ]
#         if c.get(372, 0) > 0:
#             actions += [
#                 "Check printer port/IP reachability and queue status.",
#                 "Validate user permissions and printer share availability."
#             ]
#         if c.get(808, 0) > 0:
#             actions += [
#                 "Confirm if user cancelled jobs; monitor repeated cancels as behavior trend.",
#             ]
#         if not actions:
#             actions = ["Review related PrintService events around the same time window."]

#         # time window
#         times = [parse_datetime(e.get("TimeCreated")) for e in evs if e.get("TimeCreated")]
#         times = [t for t in times if t]
#         w_start = min(times) if times else None
#         w_end = max(times) if times else None

#         rcas.append({
#             "scope": "printer",
#             "printer": printer,
#             "incident_type": incident_type,
#             "root_cause": root_hint,
#             "confidence": round(confidence, 2),
#             "evidence": evidence,
#             "recommended_actions": actions,
#             "window_start": w_start,
#             "window_end": w_end,
#         })

#     rcas.sort(key=lambda x: x["confidence"], reverse=True)
#     return rcas

from __future__ import annotations
from collections import Counter, defaultdict
from datetime import timedelta
from django.utils.dateparse import parse_datetime
from django.utils import timezone

# Your core signal mapping
INCIDENT_MAP = {
    842: ("Driver issue", "Driver sandbox / print processor issue"),
    805: ("Render/Spool issue", "Render diagnostics indicates spool/render pipeline issue"),
    808: ("Job deleted/cancelled", "User/system cancelled job (behavioral or queue issue)"),
    372: ("Spooler warning", "Spooler warning (queue/port/permissions/connectivity)"),
    801: ("Job processing", "Job entered processing diagnostics stage"),
    800: ("Job diagnostics", "Job diagnostics stage triggered"),
    300: ("Printer created", "Printer queue mapping created/redirected"),
    306: ("Printer set", "Printer settings changed/redirected"),
}

PRIORITY = [842, 805, 372, 808, 800, 801, 300, 306]


def _extract_job_printer_driver(ev: dict):
    job_id = None
    printer = None
    driver = None

    ud = ev.get("UserData") or {}
    if isinstance(ud, dict):
        for payload in ud.values():
            if isinstance(payload, dict):
                job_id = job_id or payload.get("JobId")
                printer = printer or payload.get("Printer") or payload.get("Param1")
                driver = driver or payload.get("Driver")
    return (str(job_id) if job_id else None, printer, driver)


def _safe_dt(s: str | None):
    if not s:
        return None
    try:
        return parse_datetime(s)
    except Exception:
        return None


def _severity_from_signal(counts: Counter, window_days: int) -> str:
    # very practical severity rules
    driver = counts.get(842, 0)
    render = counts.get(805, 0)
    warn = counts.get(372, 0)
    canc = counts.get(808, 0)
    total = sum(counts.values())

    # critical if many driver/render failures
    if driver >= 4 or render >= 4:
        return "critical"
    if driver >= 2 or render >= 2 or warn >= 6:
        return "high"
    if total >= 6 or canc >= 4:
        return "medium"
    return "low"


def predict_next_failure_probability(events: list[dict], lookback_hours: int = 72) -> float:
    """
    Heuristic "probability" 0..1.
    Uses:
      - recent incident density
      - driver/render signals
      - repeated cancels
      - concentration in short time
    """
    now = timezone.now()
    cutoff = now - timedelta(hours=lookback_hours)

    recent = []
    for e in events:
        dt = _safe_dt(e.get("TimeCreated"))
        if dt and dt >= cutoff:
            recent.append(e)

    if not recent:
        return 0.05  # baseline low risk

    ids = [e.get("EventID") for e in recent]
    c = Counter(ids)

    # weighted score
    score = 0.0
    score += min(0.35, 0.08 * len(recent))           # volume
    score += min(0.30, 0.12 * c.get(842, 0))          # driver issue strong
    score += min(0.20, 0.10 * c.get(805, 0))          # render/spool
    score += min(0.10, 0.04 * c.get(372, 0))          # warnings
    score += min(0.10, 0.03 * c.get(808, 0))          # cancels

    # burstiness: incidents within same minute groups
    buckets = defaultdict(int)
    for e in recent:
        dt = _safe_dt(e.get("TimeCreated"))
        if not dt:
            continue
        key = dt.replace(second=0, microsecond=0)
        buckets[key] += 1
    if buckets and max(buckets.values()) >= 3:
        score += 0.10

    # clamp to [0.05, 0.95]
    p = max(0.05, min(0.95, score))
    return round(p, 2)


def build_rca_from_events(
    events: list[dict],
    job_count_in_window: int | None = None,
    window_days: int = 7,
):
    """
    Input: list of raw incident events (non-307)
    Output: RCA dicts, includes:
      severity, success_rate, next_failure_probability, actionable_recommendation
    """
    by_printer = defaultdict(list)
    for ev in events:
        _, printer, _ = _extract_job_printer_driver(ev)
        by_printer[printer or "Unknown"].append(ev)

    rcas = []
    for printer, evs in by_printer.items():
        ids = [e.get("EventID") for e in evs]
        c = Counter(ids)

        top = next((x for x in PRIORITY if c.get(x, 0) > 0), None)
        if not top:
            continue

        incident_type, root_hint = INCIDENT_MAP.get(top, ("Unknown incident", "Unknown root cause"))

        # confidence heuristic (improved, more stable)
        confidence = 0.40
        confidence += min(0.25, 0.10 * c.get(842, 0))
        confidence += min(0.20, 0.08 * c.get(805, 0))
        confidence += min(0.10, 0.03 * c.get(372, 0))
        confidence += min(0.05, 0.02 * c.get(808, 0))
        confidence = min(0.95, confidence)

        severity = _severity_from_signal(c, window_days)

        # Evidence (structured & readable)
        most_common = c.most_common(5)
        evidence = [
            {"type": "counts", "value": dict(most_common)},
            {"type": "signals", "value": {"842_driver": c.get(842, 0), "805_render": c.get(805, 0), "372_warning": c.get(372, 0), "808_cancel": c.get(808, 0)}},
        ]

        # Recommended actions
        actions = []
        actionable = ""

        if c.get(842, 0) > 0:
            actions += [
                "Update/rollback printer driver to a stable version.",
                "Check Print Processor (WinPrint) and Driver Isolation mode.",
                "Reinstall driver package (x64) and clear old driver versions.",
            ]
            actionable = "Update/rollback driver + verify print processor settings"

        if c.get(805, 0) > 0:
            actions += [
                "Check spool folder disk space and permissions.",
                "Reduce DPI / switch to grayscale for heavy documents for testing.",
                "Restart Print Spooler service if pipeline stalls repeatedly.",
            ]
            if not actionable:
                actionable = "Check spool folder + run a controlled test print"

        if c.get(372, 0) > 0:
            actions += [
                "Check printer port/IP reachability and queue availability.",
                "Validate user permissions and printer share status.",
            ]
            if not actionable:
                actionable = "Verify connectivity + queue permissions"

        if c.get(808, 0) > 0:
            actions += [
                "Validate if user cancellations are expected; if repeated, check queue delays.",
            ]
            if not actionable:
                actionable = "Review repeated cancels and queue latency"

        if not actions:
            actions = ["Review PrintService events around the same time window."]
            actionable = "Review event timeline and correlate with spooler/driver changes"

        # Time window from events
        times = [_safe_dt(e.get("TimeCreated")) for e in evs]
        times = [t for t in times if t]
        w_start = min(times) if times else None
        w_end = max(times) if times else None

        # success rate (needs job_count_in_window from view)
        total_incidents = sum(c.values())
        if job_count_in_window is None:
            success_rate = 100.0
        else:
            success_rate = round((job_count_in_window / max(job_count_in_window + total_incidents, 1)) * 100.0, 2)

        # prediction
        next_p = predict_next_failure_probability(evs, lookback_hours=72)

        rcas.append({
            "scope": "printer",
            "printer": printer,
            "incident_type": incident_type,
            "root_cause": root_hint,
            "confidence": round(confidence, 2),
            "severity": severity,
            "success_rate": success_rate,
            "next_failure_probability": next_p,
            "actionable_recommendation": actionable,
            "evidence": evidence,
            "recommended_actions": actions,
            "window_start": w_start,
            "window_end": w_end,
        })

    rcas.sort(key=lambda x: (x["severity"], x["next_failure_probability"], x["confidence"]), reverse=True)
    return rcas
