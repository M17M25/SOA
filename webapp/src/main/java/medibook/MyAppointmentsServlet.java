package medibook;

import com.google.gson.FieldNamingPolicy;
import com.google.gson.Gson;
import com.google.gson.GsonBuilder;
import com.google.gson.JsonParseException;
import jakarta.servlet.ServletException;
import jakarta.servlet.annotation.WebServlet;
import jakarta.servlet.http.HttpServlet;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;

import java.io.IOException;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

/**
 * GET /my-appointments: the logged-in patient's appointments, newest first.
 * Calls Patient GET /api/patients/{id}/appointments (which asks Appointment),
 * then Doctor for doctor + slot details.
 */
@WebServlet("/my-appointments")
public class MyAppointmentsServlet extends HttpServlet {

    private static final Gson GSON = new GsonBuilder()
            .setFieldNamingPolicy(FieldNamingPolicy.LOWER_CASE_WITH_UNDERSCORES).create();

    /** Shape of the Patient service reply (only the fields we use). */
    static class PatientReply {
        List<Item> appointments;
    }

    static class Item {
        int appointmentId;
        int doctorId;
        int slotId;
        String reason;
        String status;
    }

    @Override
    protected void doGet(HttpServletRequest req, HttpServletResponse resp)
            throws ServletException, IOException {

        Integer patientId = Ids.patientId(req);
        if (patientId == null) {
            resp.sendRedirect(req.getContextPath() + "/login.jsp?msg=auth");
            return;
        }

        ApiClient.Response r = ApiClient.get(
                Config.PATIENT_URL + "/api/patients/" + patientId + "/appointments");
        if (!r.ok()) {
            Errors.forward(req, resp, Errors.messageFor(r));
            return;
        }

        PatientReply reply;
        try {
            reply = GSON.fromJson(r.body(), PatientReply.class);
        } catch (JsonParseException e) {
            reply = null;
        }
        if (reply == null) {
            Errors.forward(req, resp, "The patient service sent an unexpected reply. Please try again.");
            return;
        }

        List<Item> items = reply.appointments == null ? new ArrayList<Item>() : reply.appointments;
        Map<Integer, Doctor> doctors = new HashMap<>();
        List<AppointmentRow> rows = new ArrayList<>();

        for (Item it : items) {
            Doctor doctor = doctors.computeIfAbsent(it.doctorId, MyAppointmentsServlet::loadDoctor);
            Slot slot = loadSlot(it.slotId);
            rows.add(new AppointmentRow(
                    it.appointmentId,
                    doctor != null ? doctor.getName() : "Doctor #" + it.doctorId,
                    doctor != null ? doctor.getRoom() : "-",
                    slot != null ? slot.getDateDisplay() : "-",
                    slot != null ? slot.getTimeDisplay() : "-",
                    it.reason,
                    it.status));
        }

        // flash message after cancel / reschedule (whitelisted, never echoed raw)
        String msg = req.getParameter("msg");
        Integer id = Ids.positive(req.getParameter("id"));
        String flash = null;
        String flashType = "ok";
        if ("cancelled".equals(msg) && id != null) {
            flash = "Appointment #" + id + " was cancelled and its slot is free again.";
        } else if ("rescheduled".equals(msg) && id != null) {
            flash = "Appointment #" + id + " was moved to your new time.";
        }
        if (flash != null && "1".equals(req.getParameter("note"))) {
            flash += " (The notification could not be sent, but the change is saved.)";
            flashType = "info";
        }

        req.setAttribute("rows", rows);
        req.setAttribute("flash", flash);
        req.setAttribute("flashType", flashType);
        req.getRequestDispatcher("/my-appointments.jsp").forward(req, resp);
    }

    private static Doctor loadDoctor(int doctorId) {
        ApiClient.Response r = ApiClient.get(Config.DOCTOR_URL + "/api/doctors/" + doctorId);
        if (!r.ok()) return null;
        try {
            return GSON.fromJson(r.body(), Doctor.class);
        } catch (JsonParseException e) {
            return null;
        }
    }

    private static Slot loadSlot(int slotId) {
        ApiClient.Response r = ApiClient.get(Config.DOCTOR_URL + "/api/slots/" + slotId);
        if (!r.ok()) return null;
        try {
            return GSON.fromJson(r.body(), Slot.class);
        } catch (JsonParseException e) {
            return null;
        }
    }
}
