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
import java.util.LinkedHashMap;
import java.util.Map;

/**
 * GET /quote?doctor_id=..&slot_id=.. (linked from slots.jsp).
 * Checks the slot, calls Billing POST /api/billing/quote, shows book.jsp.
 */
@WebServlet("/quote")
public class QuoteServlet extends HttpServlet {

    private static final Gson GSON = new GsonBuilder()
            .setFieldNamingPolicy(FieldNamingPolicy.LOWER_CASE_WITH_UNDERSCORES).create();

    @Override
    protected void doGet(HttpServletRequest req, HttpServletResponse resp)
            throws ServletException, IOException {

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

        // 1) the slot must exist, belong to this doctor and still be free
        ApiClient.Response slotRes = ApiClient.get(Config.DOCTOR_URL + "/api/slots/" + slotId);
        if (!slotRes.ok()) { Errors.forward(req, resp, Errors.messageFor(slotRes)); return; }

        // 2) the doctor (name, room, specialty)
        ApiClient.Response docRes = ApiClient.get(Config.DOCTOR_URL + "/api/doctors/" + doctorId);
        if (!docRes.ok()) { Errors.forward(req, resp, Errors.messageFor(docRes)); return; }

        // 3) the price from Billing (Billing reads the patient's plan and visits itself)
        Map<String, Object> body = new LinkedHashMap<>();
        body.put("patient_id", patientId);
        body.put("doctor_id", doctorId);
        ApiClient.Response quoteRes = ApiClient.post(Config.BILLING_URL + "/api/billing/quote", body);
        if (!quoteRes.ok()) { Errors.forward(req, resp, Errors.messageFor(quoteRes)); return; }

        try {
            Slot slot = GSON.fromJson(slotRes.body(), Slot.class);
            Doctor doctor = GSON.fromJson(docRes.body(), Doctor.class);
            Quote quote = GSON.fromJson(quoteRes.body(), Quote.class);

            if (slot == null || doctor == null || quote == null) {
                Errors.forward(req, resp, "A service sent an unexpected reply. Please try again.");
                return;
            }
            if (slot.getDoctorId() != doctorId) {
                Errors.forward(req, resp, "That time slot does not belong to this doctor.");
                return;
            }
            if (!"AVAILABLE".equals(slot.getStatus())) {
                Errors.forward(req, resp, "Sorry, that slot has just been taken. Please pick another time.");
                return;
            }

            req.setAttribute("doctor", doctor);
            req.setAttribute("slot", slot);
            req.setAttribute("quote", quote);
            req.getRequestDispatcher("/book.jsp").forward(req, resp);

        } catch (JsonParseException e) {
            Errors.forward(req, resp, "A service sent an unexpected reply. Please try again.");
        }
    }
}
