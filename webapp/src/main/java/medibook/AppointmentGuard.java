package medibook;

import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import jakarta.servlet.ServletException;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;

import java.io.IOException;

/** Makes sure a patient can only cancel / reschedule their OWN appointments. */
public final class AppointmentGuard {
    private AppointmentGuard() {}

    /**
     * Loads the appointment and checks it belongs to the logged-in patient.
     * Returns its JSON, or null after sending the patient to error.jsp.
     */
    public static JsonObject loadOwned(HttpServletRequest req, HttpServletResponse resp,
                                       int patientId, int appointmentId)
            throws ServletException, IOException {
        ApiClient.Response r = ApiClient.get(
                Config.APPOINTMENT_URL + "/api/appointments/" + appointmentId);
        if (!r.ok()) {
            Errors.forward(req, resp, Errors.messageFor(r));
            return null;
        }
        JsonObject j = r.json();
        boolean mine = false;
        if (j != null && j.has("patient_id")) {
            JsonElement p = j.get("patient_id");
            try {
                mine = p.isJsonPrimitive() && p.getAsInt() == patientId;
            } catch (NumberFormatException ignored) { }
        }
        if (!mine) {
            // same text as a missing appointment, so ids of other patients are not revealed
            Errors.forward(req, resp, "Appointment " + appointmentId + " was not found.");
            return null;
        }
        return j;
    }
}
