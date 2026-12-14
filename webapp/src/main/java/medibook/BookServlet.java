package medibook;

import com.google.gson.JsonObject;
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

        JsonObject booking = r.json();
        if (booking == null || !booking.has("appointment_id")
                || !booking.has("doctor") || !booking.get("doctor").isJsonObject()
                || !booking.has("slot") || !booking.get("slot").isJsonObject()
                || !booking.has("invoice") || !booking.get("invoice").isJsonObject()
                || !hasFields(booking, "status", "notification")) {
            Errors.forward(req, resp, "Your booking was received but the reply was unreadable. "
                    + "Please check your appointments.");
            return;
        }

        JsonObject doctor = booking.getAsJsonObject("doctor");
        JsonObject slot = booking.getAsJsonObject("slot");
        JsonObject invoice = booking.getAsJsonObject("invoice");
        if (!hasFields(doctor, "doctor_id", "name", "room")
                || !hasFields(slot, "slot_id", "slot_date", "start_time")
                || !hasFields(invoice, "total", "insurance_covered", "booking_fee")
                || !isNumberField(booking, "appointment_id")
                || !isStringField(booking, "status")
                || !isStringField(booking, "notification")
                || !isNumberField(doctor, "doctor_id")
                || !isStringField(doctor, "name")
                || !isStringField(doctor, "room")
                || !isNumberField(slot, "slot_id")
                || !isStringField(slot, "slot_date")
                || !isStringField(slot, "start_time")
                || !isNumberField(invoice, "total")
                || !isNumberField(invoice, "insurance_covered")
                || !isNumberField(invoice, "booking_fee")) {
            Errors.forward(req, resp, "Your booking was received but the reply was unreadable. "
                    + "Please check your appointments.");
            return;
        }

        int appointmentId;
        double total;
        String notification;
        try {
            appointmentId = booking.get("appointment_id").getAsInt();
            total = invoice.get("total").getAsDouble();
            notification = booking.get("notification").getAsString();
        } catch (IllegalStateException | NumberFormatException e) {
            Errors.forward(req, resp, "Your booking was received but the reply was unreadable. "
                    + "Please check your appointments.");
            return;
        }
        if (appointmentId <= 0 || !"CONFIRMED".equals(booking.get("status").getAsString())
                || !("SENT".equals(notification) || "FAILED".equals(notification))) {
            Errors.forward(req, resp, "Your booking was received but the reply was unreadable. "
                    + "Please check your appointments.");
            return;
        }

        String doctorName = stringField(doctor, "name", "Doctor #" + doctorId);
        String room = stringField(doctor, "room", "-");
        String date = stringField(slot, "slot_date", "-");
        String time = stringField(slot, "start_time", "-");

        Confirmation c = new Confirmation(appointmentId, doctorName, room, date, time,
                total, reason, notification);
        req.getSession().setAttribute(SESSION_CONFIRMATION, c);
        resp.sendRedirect(req.getContextPath() + "/confirmation.jsp");
    }

    private static String stringField(JsonObject object, String field, String fallback) {
        return object.has(field) && !object.get(field).isJsonNull()
                ? object.get(field).getAsString()
                : fallback;
    }

    private static boolean hasFields(JsonObject object, String... fields) {
        for (String field : fields) {
            if (!object.has(field) || object.get(field).isJsonNull()) return false;
        }
        return true;
    }

    private static boolean isNumberField(JsonObject object, String field) {
        return object.has(field) && object.get(field).isJsonPrimitive()
                && object.get(field).getAsJsonPrimitive().isNumber();
    }

    private static boolean isStringField(JsonObject object, String field) {
        return object.has(field) && object.get(field).isJsonPrimitive()
                && object.get(field).getAsJsonPrimitive().isString();
    }
}
