package medibook;

import com.google.gson.FieldNamingPolicy;
import com.google.gson.Gson;
import com.google.gson.GsonBuilder;
import com.google.gson.JsonObject;
import com.google.gson.JsonParseException;
import jakarta.servlet.ServletException;
import jakarta.servlet.annotation.WebServlet;
import jakarta.servlet.http.HttpServlet;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;

import java.io.IOException;
import java.util.LinkedHashMap;
import java.util.Map;

/**
 * POST /book (from book.jsp). Calls Appointment POST /api/appointments/book,
 * then redirects to confirmation.jsp (post-redirect-get, so a refresh never books twice).
 */
@WebServlet("/book")
public class BookServlet extends HttpServlet {

    public static final String SESSION_CONFIRMATION = "confirmation";
    private static final int MAX_REASON = 255;

    private static final Gson GSON = new GsonBuilder()
            .setFieldNamingPolicy(FieldNamingPolicy.LOWER_CASE_WITH_UNDERSCORES).create();

    @Override
    protected void doGet(HttpServletRequest req, HttpServletResponse resp) throws IOException {
        resp.sendRedirect(req.getContextPath() + "/doctors");
    }

    @Override
    protected void doPost(HttpServletRequest req, HttpServletResponse resp)
            throws ServletException, IOException {
        req.setCharacterEncoding("UTF-8");

        Integer patientId = Ids.patientId(req);
        if (patientId == null) {
            resp.sendRedirect(req.getContextPath() + "/login.jsp?msg=auth");
            return;
        }
        Integer doctorId = Ids.positive(req.getParameter("doctor_id"));
        Integer slotId = Ids.positive(req.getParameter("slot_id"));
        if (doctorId == null || slotId == null) {
            Errors.forward(req, resp, "Please choose a doctor and a time slot first.");
            return;
        }

        String reason = req.getParameter("reason") == null ? "" : req.getParameter("reason").trim();
        if (reason.length() > MAX_REASON) {
            Errors.forward(req, resp, "The reason must be " + MAX_REASON + " characters or fewer.");
            return;
        }

        Map<String, Object> body = new LinkedHashMap<>();
        body.put("patient_id", patientId);   // from the session, never from the form
        body.put("doctor_id", doctorId);
        body.put("slot_id", slotId);
        if (!reason.isEmpty()) body.put("reason", reason);

        ApiClient.Response r = ApiClient.post(Config.APPOINTMENT_URL + "/api/appointments/book", body);

        if (r.status() == 409) {
            Errors.forward(req, resp, "Sorry, that slot has just been taken. Please pick another time.");
            return;
        }
        if (!r.ok()) {
            Errors.forward(req, resp, Errors.messageFor(r));
            return;
        }

        AppointmentResult appt;
        try {
            appt = GSON.fromJson(r.body(), AppointmentResult.class);
        } catch (JsonParseException e) {
            appt = null;
        }
        if (appt == null || appt.getAppointmentId() <= 0) {
            Errors.forward(req, resp, "Your booking was received but the reply was unreadable. "
                    + "Please check your appointments.");
            return;
        }

        // Details for the confirmation page (best effort - the booking already succeeded)
        String doctorName = "Doctor #" + doctorId;
        String room = "-";
        ApiClient.Response docRes = ApiClient.get(Config.DOCTOR_URL + "/api/doctors/" + doctorId);
        if (docRes.ok()) {
            try {
                Doctor d = GSON.fromJson(docRes.body(), Doctor.class);
                if (d != null) { doctorName = d.getName(); room = d.getRoom(); }
            } catch (JsonParseException ignored) { }
        }

        String date = "-";
        String time = "-";
        ApiClient.Response slotRes = ApiClient.get(Config.DOCTOR_URL + "/api/slots/" + slotId);
        if (slotRes.ok()) {
            try {
                Slot s = GSON.fromJson(slotRes.body(), Slot.class);
                if (s != null) { date = s.getDateDisplay(); time = s.getTimeDisplay(); }
            } catch (JsonParseException ignored) { }
        }

        Double total = null;
        ApiClient.Response invRes = ApiClient.get(
                Config.BILLING_URL + "/api/billing/invoices/" + appt.getAppointmentId());
        if (invRes.ok()) {
            JsonObject inv = invRes.json();
            if (inv != null && inv.has("total") && inv.get("total").isJsonPrimitive()) {
                try { total = inv.get("total").getAsDouble(); } catch (NumberFormatException ignored) { }
            }
        }

        Confirmation c = new Confirmation(appt.getAppointmentId(), doctorName, room, date, time,
                total, appt.getReason() != null ? appt.getReason() : reason,
                appt.getNotificationStatus());
        req.getSession().setAttribute(SESSION_CONFIRMATION, c);
        resp.sendRedirect(req.getContextPath() + "/confirmation.jsp");
    }
}
