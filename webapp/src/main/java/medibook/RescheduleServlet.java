package medibook;

import com.google.gson.FieldNamingPolicy;
import com.google.gson.Gson;
import com.google.gson.GsonBuilder;
import com.google.gson.JsonObject;
import com.google.gson.JsonParseException;
import com.google.gson.reflect.TypeToken;
import jakarta.servlet.ServletException;
import jakarta.servlet.annotation.WebServlet;
import jakarta.servlet.http.HttpServlet;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;

import java.io.IOException;
import java.lang.reflect.Type;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * F2 bonus. GET /reschedule?appointment_id=N shows the same doctor's free slots;
 * POST /reschedule moves the appointment (Appointment PUT /api/appointments/{id}/reschedule).
 */
@WebServlet("/reschedule")
public class RescheduleServlet extends HttpServlet {

    private static final Gson GSON = new GsonBuilder()
            .setFieldNamingPolicy(FieldNamingPolicy.LOWER_CASE_WITH_UNDERSCORES).create();
    private static final Type SLOT_LIST = new TypeToken<List<Slot>>() {}.getType();

    @Override
    protected void doGet(HttpServletRequest req, HttpServletResponse resp)
            throws ServletException, IOException {

        Integer patientId = Ids.patientId(req);
        if (patientId == null) {
            resp.sendRedirect(req.getContextPath() + "/login.jsp?msg=auth");
            return;
        }
        Integer appointmentId = Ids.positive(req.getParameter("appointment_id"));
        if (appointmentId == null) {
            Errors.forward(req, resp, "Please choose an appointment to reschedule.");
            return;
        }

        JsonObject appt = AppointmentGuard.loadOwned(req, resp, patientId, appointmentId);
        if (appt == null) return;

        if (!"CONFIRMED".equals(str(appt, "status"))) {
            Errors.forward(req, resp, "Only confirmed appointments can be rescheduled.");
            return;
        }
        Integer doctorId = Ids.positive(str(appt, "doctor_id"));
        Integer slotId = Ids.positive(str(appt, "slot_id"));
        if (doctorId == null) {
            Errors.forward(req, resp, "The appointment service sent an unexpected reply. Please try again.");
            return;
        }

        ApiClient.Response docRes = ApiClient.get(Config.DOCTOR_URL + "/api/doctors/" + doctorId);
        if (!docRes.ok()) { Errors.forward(req, resp, Errors.messageFor(docRes)); return; }
        ApiClient.Response slotRes = ApiClient.get(Config.DOCTOR_URL + "/api/doctors/" + doctorId + "/slots");
        if (!slotRes.ok()) { Errors.forward(req, resp, Errors.messageFor(slotRes)); return; }

        try {
            Doctor doctor = GSON.fromJson(docRes.body(), Doctor.class);
            List<Slot> parsed = GSON.fromJson(slotRes.body(), SLOT_LIST);
            List<Slot> slots = parsed == null ? new ArrayList<Slot>() : new ArrayList<Slot>(parsed);
            slots.sort(Comparator.comparing(Slot::getDateDisplay).thenComparing(Slot::getTimeDisplay));

            Map<String, List<Slot>> byDate = new LinkedHashMap<>();
            for (Slot s : slots) {
                if (slotId != null && s.getSlotId() == slotId) continue; // current slot
                byDate.computeIfAbsent(s.getDateDisplay(), k -> new ArrayList<Slot>()).add(s);
            }

            // current time, best effort (only for display)
            String current = "";
            if (slotId != null) {
                ApiClient.Response cur = ApiClient.get(Config.DOCTOR_URL + "/api/slots/" + slotId);
                if (cur.ok()) {
                    Slot cs = GSON.fromJson(cur.body(), Slot.class);
                    if (cs != null) current = cs.getDateDisplay() + " at " + cs.getTimeDisplay();
                }
            }

            req.setAttribute("appointmentId", appointmentId);
            req.setAttribute("doctor", doctor);
            req.setAttribute("slotsByDate", byDate);
            req.setAttribute("currentWhen", current);
            req.getRequestDispatcher("/reschedule.jsp").forward(req, resp);
        } catch (JsonParseException e) {
            Errors.forward(req, resp, "The doctor service sent an unexpected reply. Please try again.");
        }
    }

    @Override
    protected void doPost(HttpServletRequest req, HttpServletResponse resp)
            throws ServletException, IOException {

        Integer patientId = Ids.patientId(req);
        if (patientId == null) {
            resp.sendRedirect(req.getContextPath() + "/login.jsp?msg=auth");
            return;
        }
        Integer appointmentId = Ids.positive(req.getParameter("appointment_id"));
        Integer newSlotId = Ids.positive(req.getParameter("new_slot_id"));
        if (appointmentId == null || newSlotId == null) {
            Errors.forward(req, resp, "Please choose a new time slot.");
            return;
        }
        if (AppointmentGuard.loadOwned(req, resp, patientId, appointmentId) == null) return;

        Map<String, Object> body = new LinkedHashMap<>();
        body.put("new_slot_id", newSlotId);
        ApiClient.Response r = ApiClient.put(
                Config.APPOINTMENT_URL + "/api/appointments/" + appointmentId + "/reschedule", body);

        if (r.status() == 409) {
            Errors.forward(req, resp, "Sorry, that slot is no longer available. Please pick another time.");
            return;
        }
        if (!r.ok()) {
            Errors.forward(req, resp, Errors.messageFor(r));
            return;
        }

        boolean notified = true;
        JsonObject j = r.json();
        if (j != null && j.has("notification") && j.get("notification").isJsonPrimitive()) {
            notified = "SENT".equalsIgnoreCase(j.get("notification").getAsString());
        }
        resp.sendRedirect(req.getContextPath() + "/my-appointments?msg=rescheduled&id=" + appointmentId
                + (notified ? "" : "&note=1"));
    }

    private static String str(JsonObject o, String key) {
        return o != null && o.has(key) && o.get(key).isJsonPrimitive() ? o.get(key).getAsString() : null;
    }
}
