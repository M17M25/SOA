package medibook;

import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpSession;

/** Small parsing helpers shared by the booking servlets. */
public final class Ids {
    private Ids() {}

    /** Positive int from a request parameter, or null if missing/invalid. */
    public static Integer positive(String raw) {
        if (raw == null) return null;
        try {
            int v = Integer.parseInt(raw.trim());
            return v > 0 ? v : null;
        } catch (NumberFormatException e) {
            return null;
        }
    }

    /** Logged-in patient id from the session (never from the form), or null. */
    public static Integer patientId(HttpServletRequest req) {
        HttpSession s = req.getSession(false);
        if (s == null) return null;
        Object v = s.getAttribute(Config.SESSION_PATIENT_ID);
        return v == null ? null : positive(v.toString());
    }
}
