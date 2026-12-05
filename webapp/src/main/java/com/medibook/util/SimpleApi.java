package com.medibook.util;

import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;

import java.io.IOException;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.time.Duration;

/**
 * TEMPORARY helper (Member 5). Replace with Member 4's ApiClient + Config
 * once the shared skeleton is pushed. Only the two methods below are used
 * by the servlets, so swapping is a small change.
 */
public final class SimpleApi {

    // TODO: move to Config / config.properties (Member 4)
    public static final String DOCTOR_BASE = "http://localhost:5002";

    public static final String DOWN_MESSAGE =
            "This service is temporarily unavailable, please try again";

    private static final HttpClient CLIENT = HttpClient.newBuilder()
            .connectTimeout(Duration.ofSeconds(3)).build();

    private SimpleApi() {}

    public record Result(int status, String body) {
        public boolean ok() { return status >= 200 && status < 300; }
    }

    /** GET a URL. Never throws: connection problems come back as status 503. */
    public static Result get(String url) {
        try {
            HttpRequest req = HttpRequest.newBuilder(URI.create(url))
                    .timeout(Duration.ofSeconds(3)).GET().build();
            HttpResponse<String> res = CLIENT.send(req, HttpResponse.BodyHandlers.ofString());
            return new Result(res.statusCode(), res.body());
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
            return new Result(503, "");
        } catch (IOException | IllegalArgumentException e) {
            return new Result(503, "");
        }
    }

    /**
     * Friendly message from a failed reply. Understands both the spec format
     * {"error": {"code": "...", "message": "..."}} and the flat {"error": "..."}.
     */
    public static String errorMessage(Result r) {
        if (r.status() == 503 && (r.body() == null || r.body().isBlank())) {
            return DOWN_MESSAGE;
        }
        try {
            JsonElement root = JsonParser.parseString(r.body());
            if (root.isJsonObject()) {
                JsonObject o = root.getAsJsonObject();
                JsonElement err = o.get("error");
                if (err != null && err.isJsonObject() && err.getAsJsonObject().has("message")) {
                    return err.getAsJsonObject().get("message").getAsString();
                }
                if (err != null && err.isJsonPrimitive()) {
                    return err.getAsString();
                }
            }
        } catch (RuntimeException ignored) { /* not JSON */ }
        return r.status() == 503 ? DOWN_MESSAGE
                : "Something went wrong (HTTP " + r.status() + "). Please try again.";
    }
}
