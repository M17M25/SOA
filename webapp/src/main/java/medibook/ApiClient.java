package medibook;

import com.google.gson.Gson;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;

import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.time.Duration;

/**
 * Shared HTTP client for calling the Python microservices.
 * Never throws: network failure / timeout => status 503.
 */
public final class ApiClient {
    private static final Gson GSON = new Gson();
    private static final HttpClient CLIENT = HttpClient.newBuilder()
            .connectTimeout(Duration.ofSeconds(Config.CONNECT_TIMEOUT_SEC))
            .build();

    private ApiClient() {}

    public static final class Response {
        private final int status;
        private final String body;

        Response(int status, String body) {
            this.status = status;
            this.body = body == null ? "" : body;
        }

        public int status()  { return status; }
        public String body() { return body; }
        public boolean ok()  { return status >= 200 && status < 300; }
        public boolean serviceDown() { return status == 503 || status == 502 || status == 504; }

        /** Body parsed as JSON object, or null if not a JSON object. */
        public JsonObject json() {
            try {
                JsonElement e = JsonParser.parseString(body);
                return e.isJsonObject() ? e.getAsJsonObject() : null;
            } catch (Exception ex) {
                return null;
            }
        }

        /** Error text from {"error":{"code","message"}} (Patient/Billing format) or flat {"error":"..."}. */
        public String errorMessage(String fallback) {
            JsonObject j = json();
            if (j != null && j.has("error")) {
                JsonElement e = j.get("error");
                if (e.isJsonPrimitive()) return e.getAsString();
                if (e.isJsonObject() && e.getAsJsonObject().has("message")
                        && e.getAsJsonObject().get("message").isJsonPrimitive()) {
                    return e.getAsJsonObject().get("message").getAsString();
                }
            }
            return fallback;
        }
    }

    public static Response get(String url) {
        return send(base(url).GET());
    }

    public static Response post(String url, Object body) {
        return send(base(url).POST(HttpRequest.BodyPublishers.ofString(GSON.toJson(body))));
    }

    public static Response put(String url, Object body) {
        String json = body == null ? "{}" : GSON.toJson(body);
        return send(base(url).PUT(HttpRequest.BodyPublishers.ofString(json)));
    }

    private static HttpRequest.Builder base(String url) {
        return HttpRequest.newBuilder(URI.create(url))
                .timeout(Duration.ofSeconds(Config.REQUEST_TIMEOUT_SEC))
                .header("Content-Type", "application/json")
                .header("Accept", "application/json");
    }

    private static Response send(HttpRequest.Builder b) {
        try {
            HttpResponse<String> r = CLIENT.send(b.build(), HttpResponse.BodyHandlers.ofString());
            return new Response(r.statusCode(), r.body());
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
            return down();
        } catch (Exception e) { // ConnectException, HttpTimeoutException, IOException...
            return down();
        }
    }

    private static Response down() {
        return new Response(503, "{\"error\":\"Service unavailable. Please try again later.\"}");
    }
}
