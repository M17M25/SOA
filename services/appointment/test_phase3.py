"""Phase 3 tests for the Appointment service (cancel, complete, F1, F2).
Runs against an in-memory database and fake Doctor/Patient/Billing/Notification services,
so no MySQL or other services are needed.

Run directly:        py test_phase3.py
Or with unittest:    py -m unittest discover -s services/appointment
"""
import importlib.util, os, re, sqlite3, sys, types, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
_SAVED = {}


def _install(mysql, mc):
    """Swap in the fake mysql modules (and a clean 'config'), remembering what was there."""
    for name in ("mysql", "mysql.connector", "config"):
        _SAVED[name] = sys.modules.pop(name, None)
    sys.modules["mysql"] = mysql
    sys.modules["mysql.connector"] = mc


def _restore():
    for name, module in _SAVED.items():
        sys.modules.pop(name, None)
        if module is not None:
            sys.modules[name] = module
    _SAVED.clear()


def _load_app():
    """Import this folder's app.py under a unique name so other services' app.py are not mixed up."""
    sys.path.insert(0, HERE)
    try:
        spec = importlib.util.spec_from_file_location("appointment_app_under_test", os.path.join(HERE, "app.py"))
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module
    finally:
        sys.path.remove(HERE)


def run_checks():
    """Runs every check, prints PASS/FAIL lines and returns the names of failed checks."""
    try:
        return _run_checks()
    finally:
        _restore()


def _run_checks():
    ok = 0
    # --- fake mysql.connector backed by sqlite ---
    mysql = types.ModuleType("mysql"); mc = types.ModuleType("mysql.connector")
    class Error(Exception): pass
    mc.Error = Error; mc.IntegrityError = Error
    DB = sqlite3.connect(":memory:", check_same_thread=False)
    DB.execute("""CREATE TABLE appointments (appointment_id INTEGER PRIMARY KEY AUTOINCREMENT, patient_id INT,
     doctor_id INT, slot_id INT, reason TEXT, status TEXT, created_at TEXT DEFAULT CURRENT_TIMESTAMP,
     updated_at TEXT DEFAULT CURRENT_TIMESTAMP)""")
    DB_DOWN = {"v": False}
    class Cur:
        def __init__(s, d): s.c = DB.cursor(); s.d = d
        def execute(s, q, p=()):
            s.c.execute(q.replace("%s", "?"), p); s.rowcount = s.c.rowcount; s.lastrowid = s.c.lastrowid
        def fetchone(s):
            r = s.c.fetchone()
            return None if r is None else (dict(zip([x[0] for x in s.c.description], r)) if s.d else r)
        def fetchall(s):
            cols = [x[0] for x in s.c.description]
            return [dict(zip(cols, r)) for r in s.c.fetchall()]
        def close(s): pass
    class Conn:
        def cursor(s, dictionary=False): return Cur(dictionary)
        def commit(s): DB.commit()
        def rollback(s): DB.rollback()
        def is_connected(s): return True
        def close(s): pass
    def connect(**k):
        if DB_DOWN["v"]: raise Error("down")
        return Conn()
    mc.connect = connect; mysql.connector = mc
    _install(mysql, mc)

    A = _load_app()

    # --- fake services ---
    SLOTS = {1: dict(slot_id=1, doctor_id=1, slot_date="2026-12-27", start_time="10:30", status="BOOKED"),
             2: dict(slot_id=2, doctor_id=1, slot_date="2026-12-27", start_time="10:00", status="BOOKED"),
             3: dict(slot_id=3, doctor_id=1, slot_date="2026-12-28", start_time="11:00", status="AVAILABLE"),
             4: dict(slot_id=4, doctor_id=2, slot_date="2026-12-27", start_time="10:00", status="AVAILABLE")}
    INVOICES = {}; VISITS = {7: 2}; NOTES = []; DOWN = set()
    class R:
        def __init__(s, code, body=None): s.status_code = code; s.b = body or {}
        def json(s): return s.b
    def fake(method, url, payload=None):
        svc = {"5002": "doctor", "5003": "billing", "5004": "patient", "5005": "notification"}[url.split(":")[2][:4]]
        if svc in DOWN: return None, "unavailable"
        path = "/" + url.split("/", 3)[3]
        if m := re.fullmatch(r"/api/slots/(\d+)", path):
            s = SLOTS.get(int(m[1])); return (R(200, dict(s)) if s else R(404)), None
        if m := re.fullmatch(r"/api/slots/(\d+)/(reserve|release)", path):
            s = SLOTS.get(int(m[1]))
            if not s: return R(404), None
            want = "AVAILABLE" if m[2] == "reserve" else "BOOKED"
            if s["status"] != want: return R(409), None
            s["status"] = "BOOKED" if m[2] == "reserve" else "AVAILABLE"; return R(200), None
        if m := re.fullmatch(r"/api/doctors/(\d+)", path):
            return (R(200, dict(doctor_id=int(m[1]), name="Dr. X", room="A-1")) if int(m[1]) < 6 else R(404)), None
        if m := re.fullmatch(r"/api/billing/invoices/(\d+)/cancel", path):
            a = int(m[1])
            if a not in INVOICES: return R(404), None
            if INVOICES[a] == "CANCELLED": return R(409), None
            INVOICES[a] = "CANCELLED"; return R(200), None
        if m := re.fullmatch(r"/api/patients/(\d+)/visits", path):
            p = int(m[1])
            if p not in VISITS: return R(404), None
            VISITS[p] += 1; return R(200, {"completed_visits": VISITS[p]}), None
        if path == "/api/notifications/send":
            NOTES.append(payload["type"]); return R(201, {"logged": 2}), None
        raise AssertionError(path)
    A.call_service = fake
    c = A.app.test_client()

    def add(pid, did, sid, status="CONFIRMED"):
        cur = DB.execute("INSERT INTO appointments (patient_id, doctor_id, slot_id, status) VALUES (?,?,?,?)", (pid, did, sid, status))
        DB.commit(); INVOICES[cur.lastrowid] = "ISSUED"; return cur.lastrowid
    FAILED = []
    def check(name, cond):
        nonlocal ok
        print(("PASS " if cond else "FAIL ") + name); ok += cond
        if not cond: FAILED.append(name)
    check.fail = False

    a1 = add(7, 1, 1); a2 = add(7, 1, 2); a3 = add(7, 2, 4)  # a3 on another doctor
    SLOTS[4]["status"] = "BOOKED"

    # F1
    r = c.get("/api/appointments?doctor_id=1&date=2026-12-27"); b = r.get_json()
    check("F1 200, two appts sorted by time", r.status_code == 200 and [x["appointment_id"] for x in b] == [a2, a1] and b[0]["start_time"] == "10:00")
    check("F1 other date empty", c.get("/api/appointments?doctor_id=1&date=2026-12-28").get_json() == [])
    check("F1 missing date 400", c.get("/api/appointments?doctor_id=1").status_code == 400)
    check("F1 bad date 400", c.get("/api/appointments?doctor_id=1&date=27-12-2026").status_code == 400)
    check("F1 unknown doctor 404", c.get("/api/appointments?doctor_id=99&date=2026-12-27").status_code == 404)
    check("list without params 400", c.get("/api/appointments").status_code == 400)
    check("patient list still works", len(c.get("/api/appointments?patient_id=7").get_json()) == 3)
    DOWN.add("doctor"); check("F1 doctor down 503", c.get("/api/appointments?doctor_id=1&date=2026-12-27").status_code == 503); DOWN.clear()

    # complete
    r = c.put(f"/api/appointments/{a1}/complete")
    check("complete 200 + visit added + notified", r.status_code == 200 and VISITS[7] == 3 and r.get_json()["completed_visits"] == 3 and NOTES[-1] == "COMPLETED")
    check("complete again 409", c.put(f"/api/appointments/{a1}/complete").status_code == 409)
    check("complete unknown 404", c.put("/api/appointments/999/complete").status_code == 404)
    DOWN.add("patient"); r = c.put(f"/api/appointments/{a2}/complete"); DOWN.clear()
    check("complete patient down 503 and still CONFIRMED", r.status_code == 503 and c.get(f"/api/appointments/{a2}").get_json()["status"] == "CONFIRMED")

    # reschedule (F2)
    r = c.put(f"/api/appointments/{a2}/reschedule", json={"new_slot_id": 3})
    check("reschedule 200, new BOOKED, old AVAILABLE", r.status_code == 200 and SLOTS[3]["status"] == "BOOKED" and SLOTS[2]["status"] == "AVAILABLE" and NOTES[-1] == "RESCHEDULED")
    check("appointment now on slot 3", c.get(f"/api/appointments/{a2}").get_json()["slot_id"] == 3)
    check("reschedule to taken slot 409", c.put(f"/api/appointments/{a2}/reschedule", json={"new_slot_id": 1}).status_code == 409)
    check("reschedule other doctor's slot 400", c.put(f"/api/appointments/{a2}/reschedule", json={"new_slot_id": 4}).status_code == 400)
    check("reschedule missing body 400", c.put(f"/api/appointments/{a2}/reschedule", json={}).status_code == 400)
    check("reschedule completed appt 409", c.put(f"/api/appointments/{a1}/reschedule", json={"new_slot_id": 2}).status_code == 409)
    DB_DOWN["v"] = True; r = c.put(f"/api/appointments/{a2}/reschedule", json={"new_slot_id": 2}); DB_DOWN["v"] = False
    check("reschedule DB down 503", r.status_code == 503 and SLOTS[2]["status"] == "AVAILABLE")

    # cancel
    DOWN.add("billing"); r = c.put(f"/api/appointments/{a2}/cancel"); DOWN.clear()
    check("cancel billing down 503, slot re-reserved, still CONFIRMED", r.status_code == 503 and SLOTS[3]["status"] == "BOOKED" and c.get(f"/api/appointments/{a2}").get_json()["status"] == "CONFIRMED")
    r = c.put(f"/api/appointments/{a2}/cancel"); b = r.get_json()
    check("cancel 200: slot freed, invoice cancelled, notified", r.status_code == 200 and SLOTS[3]["status"] == "AVAILABLE" and INVOICES[a2] == "CANCELLED" and b["invoice_status"] == "CANCELLED" and NOTES[-1] == "CANCELLED")
    check("cancel again 409", c.put(f"/api/appointments/{a2}/cancel").status_code == 409)
    check("cancel unknown 404", c.put("/api/appointments/999/cancel").status_code == 404)
    DOWN.add("doctor"); check("cancel doctor down 503", c.put(f"/api/appointments/{a3}/cancel").status_code == 503); DOWN.clear()
    DOWN.add("notification"); r = c.put(f"/api/appointments/{a3}/cancel"); DOWN.clear()
    check("cancel with notification down still 200, FAILED", r.status_code == 200 and r.get_json()["notification"] == "FAILED")
    check("F1 shows cancelled + completed with status", {x["status"] for x in c.get("/api/appointments?doctor_id=1&date=2026-12-27").get_json()} == {"COMPLETED"})
    print(f"\n{ok} passed", "- FAILURES" if FAILED else "")
    return FAILED


class Phase3Test(unittest.TestCase):
    def test_phase3_flows(self):
        self.assertEqual(run_checks(), [])


if __name__ == "__main__":
    sys.exit(1 if run_checks() else 0)
