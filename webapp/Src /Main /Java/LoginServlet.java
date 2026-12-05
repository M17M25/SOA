package medibook;

import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import jakarta.servlet.ServletException;
import jakarta.servlet.annotation.WebServlet;
import jakarta.servlet.http.HttpServlet;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import jakarta.servlet.http.HttpSession;

import java.io.IOException;
import java.util.LinkedHashMap;
import java.util.Map;

@WebServlet("/login")
public class LoginServlet extends HttpServlet {

    @Override
    protected void doGet(HttpServletRequest req, HttpServletResponse resp)
            throws ServletException, IOException {
        req.getRequestDispatcher("/login.jsp").forward(req, resp);
    }

    @Override
    protected void doPost(HttpServletRequest req, HttpServletResponse resp)
            throws ServletException, IOException {
        req.setCharacterEncoding("UTF-8");
        String email = req.getParameter("email") == null ? "" : req.getParameter("email").trim();
        String password = req.getParameter("password") == null ? "" : req.getParameter("password");

        if (email.isEmpty() || password.isEmpty()) {
            fail(req, resp, "Email and password are required.", email);
            return;
        }

        Map<String, Object> body = new LinkedHashMap<>();
        body.put("email", email);
        body.put("password", password);
        ApiClient.Response r = ApiClient.post(Config.PATIENT_URL + "/api/patients/login", body);

        if (r.ok()) {
            JsonObject json = r.json();
            JsonObject patient = json;
            if (json != null && json.has("patient") && json.get("patient").isJsonObject()) {
                patient = json.getAsJsonObject("patient"); // supports {"patient": {...}} too
            }
            String patientId = str(patient, "patient_id");
            if (patientId == null) patientId = str(patient, "id");

            if (patientId == null) {
                fail(req, resp, "Login succeeded but no patient id was returned.", email);
                return;
            }

            req.changeSessionId(); // prevent session fixation (no-op if no session yet)
            HttpSession session = req.getSession(true);
            session.setAttribute(Config.SESSION_PATIENT_ID, patientId);
            String name = str(patient, "name");
            if (name != null) session.setAttribute(Config.SESSION_PATIENT_NAME, name);
            session.setMaxInactiveInterval(30 * 60);

            resp.sendRedirect(req.getContextPath() + "/index.jsp"); // Member 5's page
        } else if (r.serviceDown()) {
            fail(req, resp, "Service temporarily unavailable. Please try again shortly.", email);
        } else if (r.status() == 400 || r.status() == 401 || r.status() == 404) {
            fail(req, resp, "Invalid email or password.", email);
        } else {
            fail(req, resp, r.errorMessage("Login failed."), email);
        }
    }

    private void fail(HttpServletRequest req, HttpServletResponse resp, String error, String email)
            throws ServletException, IOException {
        req.setAttribute("error", error);
        req.setAttribute("email", email);
        req.getRequestDispatcher("/login.jsp").forward(req, resp);
    }

    private static String str(JsonObject o, String key) {
        if (o == null || !o.has(key)) return null;
        JsonElement e = o.get(key);
        return e.isJsonPrimitive() ? e.getAsString() : null;
    }
}
