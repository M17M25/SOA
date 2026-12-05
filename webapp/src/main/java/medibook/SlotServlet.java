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
import java.util.Comparator;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/** Shows one doctor's AVAILABLE slots grouped by date. Calls Doctor & Schedule (:5002). */
@WebServlet("/slots")
public class SlotServlet extends HttpServlet {

    private static final Gson GSON = new GsonBuilder()
            .setFieldNamingPolicy(FieldNamingPolicy.LOWER_CASE_WITH_UNDERSCORES).create();
    private static final Type SLOT_LIST = new TypeToken<List<Slot>>() {}.getType();

    @Override
    protected void doGet(HttpServletRequest req, HttpServletResponse resp)
            throws ServletException, IOException {

        int doctorId;
        try {
            doctorId = Integer.parseInt(req.getParameter("doctor_id"));
            if (doctorId <= 0) throw new NumberFormatException();
        } catch (NumberFormatException e) {
            Errors.forward(req, resp, "Please choose a doctor first.");
            return;
        }

        String date = req.getParameter("date");
        date = date == null ? "" : date.trim();
        if (!date.isEmpty() && !date.matches("\\d{4}-\\d{2}-\\d{2}")) {
            Errors.forward(req, resp, "The date must look like 2026-12-27.");
            return;
        }

        ApiClient.Response docRes = ApiClient.get(Config.DOCTOR_URL + "/api/doctors/" + doctorId);
        if (!docRes.ok()) { Errors.forward(req, resp, Errors.messageFor(docRes)); return; }

        String url = Config.DOCTOR_URL + "/api/doctors/" + doctorId + "/slots"
                + (date.isEmpty() ? "" : "?date=" + date);
        ApiClient.Response slotRes = ApiClient.get(url);
        if (!slotRes.ok()) { Errors.forward(req, resp, Errors.messageFor(slotRes)); return; }

        try {
            Doctor doctor = GSON.fromJson(docRes.body(), Doctor.class);
            List<Slot> parsed = GSON.fromJson(slotRes.body(), SLOT_LIST);
            List<Slot> slots = parsed == null ? new ArrayList<Slot>() : new ArrayList<Slot>(parsed);

            // Safety: sort by date then time, then group by date
            slots.sort(Comparator.comparing(Slot::getDateDisplay).thenComparing(Slot::getTimeDisplay));
            Map<String, List<Slot>> byDate = new LinkedHashMap<>();
            for (Slot s : slots) {
                byDate.computeIfAbsent(s.getDateDisplay(), k -> new ArrayList<Slot>()).add(s);
            }

            req.setAttribute("doctor", doctor);
            req.setAttribute("slotsByDate", byDate);
            req.setAttribute("selectedDate", date);
            req.getRequestDispatcher("/slots.jsp").forward(req, resp);

        } catch (JsonParseException e) {
            Errors.forward(req, resp, "The doctor service sent an unexpected reply. Please try again.");
        }
    }
}
