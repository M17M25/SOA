package com.medibook.servlet;

import com.google.gson.FieldNamingPolicy;
import com.google.gson.Gson;
import com.google.gson.GsonBuilder;
import com.google.gson.JsonParseException;
import com.google.gson.reflect.TypeToken;
import com.medibook.model.Doctor;
import com.medibook.model.Slot;
import com.medibook.util.SimpleApi;
import com.medibook.util.SimpleApi.Result;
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

/** Shows one doctor's AVAILABLE slots grouped by date. Calls Doctor & Schedule :5002. */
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
            fail(req, resp, "Please choose a doctor first.");
            return;
        }

        String date = req.getParameter("date");
        date = date == null ? "" : date.trim();
        if (!date.isEmpty() && !date.matches("\\d{4}-\\d{2}-\\d{2}")) {
            fail(req, resp, "The date must look like 2026-12-27.");
            return;
        }

        try {
            Result docRes = SimpleApi.get(SimpleApi.DOCTOR_BASE + "/api/doctors/" + doctorId);
            if (!docRes.ok()) { fail(req, resp, SimpleApi.errorMessage(docRes)); return; }
            Doctor doctor = GSON.fromJson(docRes.body(), Doctor.class);

            String url = SimpleApi.DOCTOR_BASE + "/api/doctors/" + doctorId + "/slots"
                    + (date.isEmpty() ? "" : "?date=" + date);
            Result slotRes = SimpleApi.get(url);
            if (!slotRes.ok()) { fail(req, resp, SimpleApi.errorMessage(slotRes)); return; }
            List<Slot> slots = new ArrayList<>(GSON.fromJson(slotRes.body(), SLOT_LIST));

            // Safety: sort by date then time, and group by date (display format)
            slots.sort(Comparator.comparing(Slot::getDateDisplay).thenComparing(Slot::getTimeDisplay));
            Map<String, List<Slot>> byDate = new LinkedHashMap<>();
            for (Slot s : slots) {
                byDate.computeIfAbsent(s.getDateDisplay(), k -> new ArrayList<>()).add(s);
            }

            req.setAttribute("doctor", doctor);
            req.setAttribute("slotsByDate", byDate);
            req.setAttribute("selectedDate", date);
            req.getRequestDispatcher("/slots.jsp").forward(req, resp);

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
