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
import java.net.URLEncoder;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.List;
import java.util.TreeSet;

/** Lists doctors, with an optional ?specialty= filter. Calls Doctor & Schedule (:5002). */
@WebServlet("/doctors")
public class DoctorServlet extends HttpServlet {

    private static final Gson GSON = new GsonBuilder()
            .setFieldNamingPolicy(FieldNamingPolicy.LOWER_CASE_WITH_UNDERSCORES).create();
    private static final Type DOCTOR_LIST = new TypeToken<List<Doctor>>() {}.getType();

    @Override
    protected void doGet(HttpServletRequest req, HttpServletResponse resp)
            throws ServletException, IOException {

        String specialty = req.getParameter("specialty");
        specialty = specialty == null ? "" : specialty.trim();

        // All doctors: used for the dropdown (and as the list when no filter is chosen)
        ApiClient.Response all = ApiClient.get(Config.DOCTOR_URL + "/api/doctors");
        if (!all.ok()) { Errors.forward(req, resp, Errors.messageFor(all)); return; }

        try {
            List<Doctor> allDoctors = GSON.fromJson(all.body(), DOCTOR_LIST);
            if (allDoctors == null) allDoctors = new ArrayList<>();

            TreeSet<String> specialties = new TreeSet<>();
            for (Doctor d : allDoctors) specialties.add(d.getSpecialty());

            List<Doctor> shown = allDoctors;
            if (!specialty.isEmpty()) {
                String url = Config.DOCTOR_URL + "/api/doctors?specialty="
                        + URLEncoder.encode(specialty, StandardCharsets.UTF_8);
                ApiClient.Response filtered = ApiClient.get(url);
                if (!filtered.ok()) { Errors.forward(req, resp, Errors.messageFor(filtered)); return; }
                shown = GSON.fromJson(filtered.body(), DOCTOR_LIST);
                if (shown == null) shown = new ArrayList<>();
            }

            req.setAttribute("doctors", shown);
            req.setAttribute("specialties", specialties);
            req.setAttribute("selectedSpecialty", specialty);
            req.setAttribute("loaded", Boolean.TRUE);
            req.getRequestDispatcher("/index.jsp").forward(req, resp);

        } catch (JsonParseException e) {
            Errors.forward(req, resp, "The doctor service sent an unexpected reply. Please try again.");
        }
    }
}
