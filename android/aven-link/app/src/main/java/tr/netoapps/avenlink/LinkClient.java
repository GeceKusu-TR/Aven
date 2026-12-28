package tr.netoapps.avenlink;

import org.json.JSONArray;
import org.json.JSONObject;

import java.io.BufferedReader;
import java.io.IOException;
import java.io.InputStream;
import java.io.InputStreamReader;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.URI;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.util.Locale;

public final class LinkClient {
    private static final int MAX_RESPONSE_BYTES = 32_000;
    private static final String[] MEDIA_ACTIONS = {
            "play", "pause", "resume", "stop", "next", "previous"
    };

    private final String baseUrl;
    private final String token;

    public LinkClient(String baseUrl, String token) {
        String cleanUrl = baseUrl == null ? "" : baseUrl.trim();
        while (cleanUrl.endsWith("/")) {
            cleanUrl = cleanUrl.substring(0, cleanUrl.length() - 1);
        }
        this.baseUrl = cleanUrl;
        this.token = token == null ? "" : token.trim();
    }

    public static String normalizeName(String name) {
        String value = name == null ? "" : name.trim();
        if (value.length() == 0) {
            value = "Telefon";
        }
        return value.regionMatches(true, 0, "Aven", 0, 4)
                ? value
                : "Aven " + value;
    }

    public static boolean isAllowedMediaAction(String action) {
        if (action == null) {
            return false;
        }
        for (String allowed : MEDIA_ACTIONS) {
            if (allowed.equals(action.trim().toLowerCase(Locale.ROOT))) {
                return true;
            }
        }
        return false;
    }

    public static boolean isLoopbackUrl(String value) {
        if (value == null || value.trim().length() == 0) {
            return false;
        }
        try {
            String host = new URI(value.trim()).getHost();
            if (host == null) {
                return false;
            }
            String normalized = host.toLowerCase(Locale.ROOT);
            return normalized.equals("localhost")
                    || normalized.equals("127.0.0.1");
        } catch (Exception ignored) {
            return false;
        }
    }

    public static boolean isAllowedServerUrl(String value) {
        if (value == null || value.trim().length() == 0) {
            return false;
        }
        try {
            URI uri = new URI(value.trim());
            String scheme = uri.getScheme();
            if (scheme == null || uri.getHost() == null || uri.getUserInfo() != null) {
                return false;
            }
            return "https".equalsIgnoreCase(scheme)
                    || ("http".equalsIgnoreCase(scheme) && isLoopbackUrl(value));
        } catch (Exception ignored) {
            return false;
        }
    }

    public static JSONObject registrationPayload(
            String deviceId,
            String name,
            String[] capabilities
    ) throws Exception {
        JSONObject payload = new JSONObject();
        payload.put("device_id", deviceId);
        payload.put("name", normalizeName(name));
        JSONArray list = new JSONArray();
        if (capabilities != null) {
            for (String capability : capabilities) {
                if (capability != null && capability.trim().length() > 0) {
                    list.put(capability.trim().toLowerCase(Locale.ROOT));
                }
            }
        }
        payload.put("capabilities", list);
        return payload;
    }

    public JSONObject health() throws Exception {
        return request("/api/link/health", "GET", null);
    }

    public JSONObject control() throws Exception {
        return request("/api/link/control", "GET", null);
    }

    public JSONObject updateControl(JSONObject payload) throws Exception {
        return request("/api/link/control", "POST", payload);
    }

    public JSONObject startTraining(JSONObject payload) throws Exception {
        return request(
                "/api/link/train",
                "POST",
                payload == null ? new JSONObject() : payload
        );
    }

    public JSONObject stopTraining() throws Exception {
        return request("/api/link/train/stop", "POST", new JSONObject());
    }

    public JSONObject restartCore() throws Exception {
        return request("/api/link/restart", "POST", new JSONObject());
    }

    public JSONObject enterRebuildMode() throws Exception {
        JSONObject payload = new JSONObject();
        payload.put("confirm", true);
        return request("/api/link/rebuild", "POST", payload);
    }

    public JSONObject updateCore() throws Exception {
        return request("/api/link/update", "POST", new JSONObject());
    }

    public JSONObject register(String deviceId, String name, String[] capabilities)
            throws Exception {
        return request(
                "/api/link/register",
                "POST",
                registrationPayload(deviceId, name, capabilities)
        );
    }

    public JSONObject status(JSONObject payload) throws Exception {
        return request("/api/link/status", "POST", payload);
    }

    public JSONObject message(String deviceId, String text) throws Exception {
        JSONObject payload = new JSONObject();
        payload.put("device_id", deviceId);
        payload.put("message", text);
        return request("/api/link/message", "POST", payload);
    }

    public JSONArray commands(String deviceId) throws Exception {
        JSONObject response = request(
                "/api/link/commands?device_id=" +
                        java.net.URLEncoder.encode(deviceId, StandardCharsets.UTF_8.name()),
                "GET",
                null
        );
        return response.optJSONArray("commands") == null
                ? new JSONArray()
                : response.getJSONArray("commands");
    }

    public JSONObject commandResult(String deviceId, String commandId, boolean ok)
            throws Exception {
        JSONObject payload = new JSONObject();
        payload.put("device_id", deviceId);
        payload.put("command_id", commandId);
        payload.put("ok", ok);
        return request("/api/link/commands/result", "POST", payload);
    }

    private JSONObject request(String path, String method, JSONObject payload)
            throws Exception {
        if (baseUrl.length() == 0) {
            throw new IOException("Aven Core adresi boş.");
        }
        if (!isAllowedServerUrl(baseUrl)) {
            throw new IOException("Aven Core için HTTPS veya yerel HTTP adresi kullanın.");
        }
        HttpURLConnection connection =
                (HttpURLConnection) new URL(baseUrl + path).openConnection();
        connection.setInstanceFollowRedirects(false);
        connection.setRequestMethod(method);
        connection.setConnectTimeout(5_000);
        connection.setReadTimeout(8_000);
        connection.setUseCaches(false);
        connection.setRequestProperty("Accept", "application/json");
        connection.setRequestProperty("X-Aven-Token", token);
        if (payload != null) {
            byte[] body = payload.toString().getBytes(StandardCharsets.UTF_8);
            if (body.length > MAX_RESPONSE_BYTES) {
                throw new IOException("Aven Link isteği çok büyük.");
            }
            connection.setDoOutput(true);
            connection.setRequestProperty("Content-Type", "application/json; charset=utf-8");
            connection.setFixedLengthStreamingMode(body.length);
            try (OutputStream output = connection.getOutputStream()) {
                output.write(body);
            }
        }

        int status = connection.getResponseCode();
        InputStream stream = status >= 400
                ? connection.getErrorStream()
                : connection.getInputStream();
        String body = readBody(stream);
        connection.disconnect();
        if (status < 200 || status >= 300) {
            throw new IOException("Aven Link HTTP " + status + ": " + body);
        }
        return new JSONObject(body);
    }

    private static String readBody(InputStream stream) throws IOException {
        if (stream == null) {
            return "";
        }
        StringBuilder body = new StringBuilder();
        try (BufferedReader reader = new BufferedReader(
                new InputStreamReader(stream, StandardCharsets.UTF_8))) {
            String line;
            while ((line = reader.readLine()) != null) {
                body.append(line);
                if (body.length() > MAX_RESPONSE_BYTES) {
                    throw new IOException("Aven Link yanıtı çok büyük.");
                }
            }
        }
        return body.toString();
    }
}
