package medibook;

import jakarta.servlet.ServletException;
import jakarta.servlet.annotation.WebServlet;
import jakarta.servlet.http.HttpServlet;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;

import java.io.IOException;
import java.util.Arrays;
import java.util.LinkedHashMap;
import java.util.Map;
import java.util.regex.Pattern;

@WebServlet("/register")
public class RegisterServlet extends HttpServlet {
    private static final Pattern EMAIL = Pattern.compile("^[^@\\s]+@[^@\\s]+\\.[^@\\s]+$");
    private static final Pattern PHONE = Pattern.compile("^01\\d{9}$"); // 11 digits starting 01

    @Override
    protected void doGet(HttpServletRequest req, HttpServletResponse resp)
            throws ServletException, IOException {
        req.getRequestDispatcher("/register.jsp").forward(req, resp);
    }

    @Override
    protected void doPost(HttpServletRequest req, HttpServletResponse resp)
            throws ServletException, IOException {
        req.setCharacterEncoding("UTF-8");
        String name     = trim(req.getParameter("name"));
        String email    = trim(req.getParameter("email"));
        String phone    = trim(req.getParameter("phone"));
        String password = req.getParameter("password") == null ? "" : req.getParameter("password");
        String plan     = trim(req.getParameter("plan")).toUpperCase();

        // ---- validation (mirrors Patient Service rules) ----
        String error = null;
        if (name.isEmpty())                       error = "Name is required.";
        else if (!EMAIL.matcher(email).matches()) error = "Enter a valid email (must contain @).";
        else if (!PHONE.matcher(phone).matches()) error = "Phone must be 11 digits starting with 01.";
        else if (password.length() < 6)           error = "Password must be at least 6 characters.";
        else if (!plan.isEmpty() && !Arrays.asList(Config.PLAN_CODES).contains(plan))
                                                  error = "Invalid plan selected.";

        if (error != null) { fail(req, resp, error, name, email, phone, plan); return; }

        // ---- call Patient Service ----
        Map<String, Object> body = new LinkedHashMap<>();
        body.put("name", name);
        body.put("email", email);
        body.put("phone", phone);
        body.put("password", password);
        if (!plan.isEmpty()) body.put("insurance_plan_code", plan);

        ApiClient.Response r = ApiClient.post(Config.PATIENT_URL + "/api/patients/register", body);

        if (r.ok()) {
            resp.sendRedirect(req.getContextPath() + "/login.jsp?msg=registered");
        } else if (r.serviceDown()) {
            fail(req, resp, "Service temporarily unavailable. Please try again shortly.", name, email, phone, plan);
        } else {
            fail(req, resp, r.errorMessage("Registration failed. Please check your details."), name, email, phone, plan);
        }
    }

    private void fail(HttpServletRequest req, HttpServletResponse resp, String error,
                      String name, String email, String phone, String plan)
            throws ServletException, IOException {
        req.setAttribute("error", error);
        req.setAttribute("name", name);
        req.setAttribute("email", email);
        req.setAttribute("phone", phone);
        req.setAttribute("plan", plan);
        resp.setStatus(HttpServletResponse.SC_BAD_REQUEST);
        req.getRequestDispatcher("/register.jsp").forward(req, resp);
    }

    private static String trim(String s) { return s == null ? "" : s.trim(); }
}
