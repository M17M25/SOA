package medibook;

import jakarta.servlet.ServletException;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;

import java.io.IOException;

/** Sends a failed service reply to error.jsp with a friendly message (never a stack trace). */
public final class Errors {
    public static final String DOWN_MESSAGE =
            "This service is temporarily unavailable, please try again";

    private Errors() {}

    public static String messageFor(ApiClient.Response r) {
        if (r.serviceDown()) return DOWN_MESSAGE;
        return r.errorMessage("Something went wrong (HTTP " + r.status() + "). Please try again.");
    }

    /** error.jsp (Member 4) reads the request attribute "error_message". */
    public static void forward(HttpServletRequest req, HttpServletResponse resp, String message)
            throws ServletException, IOException {
        req.setAttribute("error_message", message);
        req.getRequestDispatcher("/error.jsp").forward(req, resp);
    }
}
