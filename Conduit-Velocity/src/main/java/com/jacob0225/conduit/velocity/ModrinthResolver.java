package com.jacob0225.conduit.velocity;

import com.google.gson.*;
import java.io.IOException;
import java.net.URI;
import java.net.URLEncoder;
import java.net.http.*;
import java.nio.charset.StandardCharsets;
import java.time.Duration;

/** Resolves Modrinth metadata only; the proxy never downloads or executes mod jars. */
final class ModrinthResolver implements AutoCloseable {
    private final HttpClient http = HttpClient.newBuilder().connectTimeout(Duration.ofSeconds(10)).build();
    private final String minecraft;
    private final String loader;
    private final URI api;

    ModrinthResolver(String minecraft, String loader) { this(minecraft, loader, URI.create("https://api.modrinth.com/v2/")); }
    ModrinthResolver(String minecraft, String loader, URI api) {
        this.minecraft = minecraft; this.loader = loader; this.api = api;
    }

    JsonObject resolve(String slug, String modId) throws Exception {
        JsonObject project = get("project/" + encode(slug)).getAsJsonObject();
        JsonArray versions = get("project/" + encode(slug) + "/version?game_versions="
                + encode(new Gson().toJson(new String[]{minecraft})) + "&loaders="
                + encode(new Gson().toJson(new String[]{loader}))).getAsJsonArray();
        for (JsonElement value : versions) {
            JsonObject version = value.getAsJsonObject();
            if (!contains(version.getAsJsonArray("game_versions"), minecraft)
                    || !contains(version.getAsJsonArray("loaders"), loader)) continue;
            JsonArray files = version.getAsJsonArray("files");
            if (files == null || files.isEmpty()) continue;
            JsonObject file = files.get(0).getAsJsonObject();
            for (JsonElement f : files) if (f.getAsJsonObject().has("primary") && f.getAsJsonObject().get("primary").getAsBoolean()) { file = f.getAsJsonObject(); break; }
            URI cdn = URI.create(ProxyManifest.string(file, "url", 2048));
            if (!"https".equals(cdn.getScheme()) || !"cdn.modrinth.com".equals(cdn.getHost()) || cdn.getUserInfo() != null) throw new IOException("Unexpected Modrinth file host");
            String filename = ProxyManifest.string(file, "filename", 256);
            if (!filename.endsWith(".jar")) continue;
            JsonObject hashes = file.getAsJsonObject("hashes");
            if (hashes == null || !hashes.has("sha512")) continue;
            JsonObject result = new JsonObject();
            result.addProperty("modId", modId);
            result.addProperty("displayName", ProxyManifest.string(project, "title", 256));
            result.addProperty("requiredVersion", ProxyManifest.string(version, "version_number", 64));
            result.addProperty("required", true);
            result.addProperty("modrinthProjectId", ProxyManifest.string(project, "id", 16));
            result.addProperty("hashAlgorithm", "SHA-512");
            result.addProperty("expectedHash", ProxyManifest.string(hashes, "sha512", 128).toLowerCase(java.util.Locale.ROOT));
            ProxyManifest.validateEntry(result);
            return result;
        }
        throw new IOException("No compatible " + loader + " jar with SHA-512 for " + slug + " on Minecraft " + minecraft);
    }

    private JsonElement get(String path) throws Exception {
        HttpRequest request = HttpRequest.newBuilder(api.resolve(path)).timeout(Duration.ofSeconds(20))
                .header("User-Agent", "Conduit-Velocity/2.0.0 (github.com/Jacob0225/Conduit)")
                .header("Accept", "application/json").GET().build();
        HttpResponse<java.io.InputStream> response = http.send(request, HttpResponse.BodyHandlers.ofInputStream());
        try (var body = response.body()) {
            if (response.statusCode() != 200) throw new IOException("Modrinth returned HTTP " + response.statusCode());
            byte[] bytes = body.readNBytes(4 * 1024 * 1024 + 1);
            if (bytes.length > 4 * 1024 * 1024) throw new IOException("Modrinth response exceeds 4 MiB");
            return JsonParser.parseString(new String(bytes, StandardCharsets.UTF_8));
        }
    }
    private static String encode(String value) { return URLEncoder.encode(value, StandardCharsets.UTF_8); }
    private static boolean contains(JsonArray array, String value) {
        if (array == null) return false;
        for (JsonElement item : array) if (item.isJsonPrimitive() && item.getAsString().equals(value)) return true;
        return false;
    }
    @Override public void close() { http.close(); }
}
