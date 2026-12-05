package com.medibook.servlet;

import com.google.gson.FieldNamingPolicy;
import com.google.gson.Gson;
import com.google.gson.GsonBuilder;
import com.google.gson.JsonParseException;
import com.google.gson.reflect.TypeToken;
import com.medibook.model.Doctor;
import com.medibook.util.SimpleApi;
import com.medibook.util.SimpleApi.Result;
import jakarta.servlet.ServletException;
import jakarta.servlet.annotation.WebServlet;
import jakarta.servlet.http.HttpServlet;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;

import java.io.IOException;
import java.lang.reflect.Type;
import java.net.URLEncoder;
import java.nio.charset.StandardCharsets;
import java.util.List;
import java.util.TreeSet;

/** Lists doctors, with an optional ?specialty= filter. Calls Doctor & Schedule :5002. */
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

        try {
            // All doctors: used for the dropdown (and as the list when no filter is chosen)
            Result all = SimpleApi.get(SimpleApi.DOCTOR_BASE + "/api/doctors");
            if (!all.ok()) { fail(req, resp, SimpleApi.errorMessage(all)); return; }
            List<Doctor> allDoctors = GSON.fromJson(all.body(), DOCTOR_LIST);

            TreeSet<String> specialties = new TreeSet<>();
            for (Doctor d : allDoctors) specialties.add(d.getSpecialty());

            List<Doctor> shown = allDoctors;
            if (!specialty.isEmpty()) {
                String url = SimpleApi.DOCTOR_BASE + "/api/doctors?specialty="
                        + URLEncoder.encode(specialty, StandardCharsets.UTF_8);
                Result filtered = SimpleApi.get(url);
                if (!filtered.ok()) { fail(req, resp, SimpleApi.errorMessage(filtered)); return; }
                shown = GSON.fromJson(filtered.body(), DOCTOR_LIST);
            }

            req.setAttribute("doctors", shown);
            req.setAttribute("specialties", specialties);
            req.setAttribute("selectedSpecialty", specialty);
            req.setAttribute("loaded", Boolean.TRUE);
            req.getRequestDispatcher("/index.jsp").forward(req, resp);

        } catch (JsonParseException e) {
            fail(req, resp, "The doctor service sent an unexpected reply. Please try again.");
        }
    }

    private void fail(HttpServletRequest req, HttpServletResponse resp, String message)
            throws ServletException, IOException {
        req.setAttribute("errorMessage", message);
        req.getRequestDispatcher("/error.jsp").forward(req, resp);
    }
}
