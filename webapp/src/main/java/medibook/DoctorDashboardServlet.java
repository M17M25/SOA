package medibook;

import com.google.gson.FieldNamingPolicy;
import com.google.gson.Gson;
import com.google.gson.GsonBuilder;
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
import java.util.List;

@WebServlet("/doctor")
public class DoctorDashboardServlet extends HttpServlet {

    private static final Gson GSON = new GsonBuilder()
            .setFieldNamingPolicy(FieldNamingPolicy.LOWER_CASE_WITH_UNDERSCORES)
            .create();

    public static class AppointmentView {
        int appointmentId;
        int patientId;
        int slotId;
        String patientName;
        String time;
        String reason;
        String status;

        int getAppointmentId() { return appointmentId; }
        int getPatientId() { return patientId; }
        int getSlotId() { return slotId; }
        String getPatientName() { return patientName; }
        String getTime() { return time; }
        String getReason() { return reason; }
        String getStatus() { return status; }
    }

    @Override
    protected void doGet(HttpServletRequest req, HttpServletResponse resp)
            throws ServletException, IOException {
        if (Ids.patientId(req) == null) {
            resp.sendRedirect(req.getContextPath() + "/login.jsp?msg=auth");
            return;
        }

        ApiClient.Response doctorsResponse =
                ApiClient.get(Config.DOCTOR_URL + "/api/doctors");
        if (!doctorsResponse.ok()) {
            Errors.forward(req, resp,
                    "This service is temporarily unavailable, please try again"
                            + " (" + doctorsResponse.errorMessage("Doctor service unavailable") + ")");
            return;
        }

        List<Doctor> doctors;
        try {
            Type doctorListType = new TypeToken<List<Doctor>>() { }.getType();
            doctors = GSON.fromJson(doctorsResponse.body(), doctorListType);
        } catch (JsonParseException e) {
            doctors = null;
        }
        if (doctors == null) doctors = new ArrayList<>();

        String doctorId = Ids.positive(req.getParameter("doctor_id")) == null
                ? "" : req.getParameter("doctor_id").trim();
        String date = req.getParameter("date");
        date = date == null ? "" : date.trim();
        req.setAttribute("doctors", doctors);
        req.setAttribute("selectedDoctorId", doctorId);
        req.setAttribute("selectedDate", date);
        req.setAttribute("appointments", new ArrayList<AppointmentView>());

        if (!doctorId.isEmpty() && !date.isEmpty()) {
            ApiClient.Response appointmentsResponse = ApiClient.get(
                    Config.APPOINTMENT_URL + "/api/appointments?doctor_id="
                            + doctorId + "&date=" + date);
            if (!appointmentsResponse.ok()) {
                if (appointmentsResponse.serviceDown()) {
                    Errors.forward(req, resp,
                            "This service is temporarily unavailable, please try again"
                                    + " (" + appointmentsResponse.errorMessage("Appointment service unavailable") + ")");
                } else {
                    Errors.forward(req, resp, appointmentsResponse.errorMessage(
                            "Could not load appointments. Please try again."));
                }
                return;
            }

            List<AppointmentView> appointments;
            try {
                Type appointmentListType = new TypeToken<List<AppointmentView>>() { }.getType();
                appointments = GSON.fromJson(appointmentsResponse.body(), appointmentListType);
            } catch (JsonParseException e) {
                appointments = null;
            }
            if (appointments == null) {
                Errors.forward(req, resp, "The appointment service sent an unexpected reply.");
                return;
            }

            for (AppointmentView appointment : appointments) {
                if (appointment.patientName == null || appointment.patientName.isBlank()) {
                    ApiClient.Response patientResponse = ApiClient.get(
                            Config.PATIENT_URL + "/api/patients/" + appointment.patientId);
                    if (!patientResponse.ok()) {
                        if (patientResponse.serviceDown()) {
                            Errors.forward(req, resp,
                                    "This service is temporarily unavailable, please try again"
                                            + " (" + patientResponse.errorMessage("Patient service unavailable") + ")");
                        } else {
                            Errors.forward(req, resp, patientResponse.errorMessage(
                                    "Could not load patient details. Please try again."));
                        }
                        return;
                    }
                    try {
                        PatientView patient = GSON.fromJson(patientResponse.body(), PatientView.class);
                        appointment.patientName = patient == null ? "-" : patient.name;
                    } catch (JsonParseException e) {
                        appointment.patientName = "-";
                    }
                }

                ApiClient.Response slotResponse = ApiClient.get(
                        Config.DOCTOR_URL + "/api/slots/" + appointment.slotId);
                if (slotResponse.ok()) {
                    try {
                        SlotView slot = GSON.fromJson(slotResponse.body(), SlotView.class);
                        appointment.time = slot == null ? "-" : slot.startTime;
                    } catch (JsonParseException e) {
                        appointment.time = "-";
                    }
                } else {
                    appointment.time = "-";
                }
            }
            req.setAttribute("appointments", appointments);
        }

        req.getRequestDispatcher("/doctor.jsp").forward(req, resp);
    }

    @Override
    protected void doPost(HttpServletRequest req, HttpServletResponse resp)
            throws ServletException, IOException {
        if (Ids.patientId(req) == null) {
            resp.sendRedirect(req.getContextPath() + "/login.jsp?msg=auth");
            return;
        }

        Integer appointmentId = Ids.positive(req.getParameter("appointment_id"));
        Integer doctorId = Ids.positive(req.getParameter("doctor_id"));
        String date = req.getParameter("date");
        if (appointmentId == null || doctorId == null
                || date == null || date.trim().isEmpty()) {
            Errors.forward(req, resp, "Please select an appointment, doctor, and date.");
            return;
        }

        ApiClient.Response r = ApiClient.put(
                Config.APPOINTMENT_URL + "/api/appointments/"
                        + appointmentId + "/complete", null);
        if (r.ok()) {
            resp.sendRedirect(req.getContextPath() + "/doctor?doctor_id="
                    + doctorId + "&date=" + date.trim() + "&msg=completed&id=" + appointmentId);
            return;
        }
        if (r.status() == 404 || r.status() == 409 || r.serviceDown()) {
            Errors.forward(req, resp, r.errorMessage(
                    r.status() == 404 ? "Appointment not found."
                            : r.status() == 409 ? "Only confirmed appointments can be completed."
                            : "This service is temporarily unavailable, please try again"));
            return;
        }
        Errors.forward(req, resp, r.errorMessage("Could not complete the appointment."));
    }

    private static class PatientView {
        String name;
    }

    private static class SlotView {
        String startTime;
    }
}
