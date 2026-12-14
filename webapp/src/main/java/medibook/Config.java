package medibook;

/** Central config: service URLs, timeouts, session keys. Override via env vars. */
public final class Config {
    private Config() {}

    public static final int TEAM_NUMBER = 21;
    public static final String CLINIC_NAME = "MediBook-" + TEAM_NUMBER;

    // Backend microservices (Python/Flask)
    public static final String APPOINTMENT_URL  = env("APPOINTMENT_URL",  "http://127.0.0.1:5001");
    public static final String DOCTOR_URL       = env("DOCTOR_URL",       "http://127.0.0.1:5002");
    public static final String BILLING_URL      = env("BILLING_URL",      "http://127.0.0.1:5003");
    public static final String PATIENT_URL      = env("PATIENT_URL",      "http://127.0.0.1:5004");
    public static final String NOTIFICATION_URL = env("NOTIFICATION_URL", "http://127.0.0.1:5005");

    // HTTP timeouts (seconds)
    public static final int CONNECT_TIMEOUT_SEC = 3;
    public static final int REQUEST_TIMEOUT_SEC = 3;

    // Session attribute keys (shared with Member 5 + Phase 2-3 pages)
    public static final String SESSION_PATIENT_ID   = "patient_id";
    public static final String SESSION_PATIENT_NAME = "patient_name";

    // Allowed plan codes on the register form ("" = no plan)
    public static final String[] PLAN_CODES = {"BASIC", "GOLD", "STAFF"};

    private static String env(String key, String def) {
        String v = System.getenv(key);
        return (v == null || v.isBlank()) ? def : v;
    }
}
