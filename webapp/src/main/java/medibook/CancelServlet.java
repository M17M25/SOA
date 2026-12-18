package medibook;

import com.google.gson.JsonObject;
import jakarta.servlet.ServletException;
import jakarta.servlet.annotation.WebServlet;
import jakarta.servlet.http.HttpServlet;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;

import java.io.IOException;

/** POST /cancel: Appointment PUT /api/appointments/{id}/cancel (releases slot, cancels invoice, notifies). */
@WebServlet("/cancel")
public class CancelServlet extends HttpServlet {

    @Override
    protected void doGet(HttpServletRequest req, HttpServletResponse resp) throws IOException {
        resp.sendRedirect(req.getContextPath() + "/my-appointments");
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
        if (appointmentId == null) {
            Errors.forward(req, resp, "Please choose an appointment to cancel.");
            return;
        }

        if (AppointmentGuard.loadOwned(req, resp, patientId, appointmentId) == null) return;

        ApiClient.Response r = ApiClient.put(
                Config.APPOINTMENT_URL + "/api/appointments/" + appointmentId + "/cancel", null);

        if (r.status() == 409) {
            Errors.forward(req, resp, "Only confirmed appointments can be cancelled. "
                    + "This one has already changed, please refresh your list.");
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
        resp.sendRedirect(req.getContextPath() + "/my-appointments?msg=cancelled&id=" + appointmentId
                + (notified ? "" : "&note=1"));
    }
}
