package com.jacob0225.conduit.velocity;

import com.google.gson.*;
import org.slf4j.Logger;
import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.HashSet;
import java.util.Set;

/** Converts proxy-owned schema 2 input into the existing schema 1 client wire format. */
final class ProxyManifest {
    private static final Gson GSON = new GsonBuilder().disableHtmlEscaping().create();
    @FunctionalInterface interface Resolver { JsonObject resolve(String slug, String modId) throws Exception; }

    static byte[] load(Path path, Resolver resolver, Logger logger) throws Exception {
        Files.createDirectories(path.toAbsolutePath().getParent());
        if (Files.notExists(path)) {
            Files.writeString(path, """
                    {
                      "schemaVersion": 2,
                      "serverName": "My Velocity Network",
                      "mods": []
                    }
                    """, StandardCharsets.UTF_8);
        }
        if (Files.size(path) > 1024 * 1024) throw new IOException("manifest.json exceeds 1 MiB");
        JsonElement parsed = JsonParser.parseString(Files.readString(path, StandardCharsets.UTF_8));
        if (!parsed.isJsonObject()) throw new IllegalArgumentException("Manifest must be an object");
        JsonObject input = parsed.getAsJsonObject();
        int schema = integer(input, "schemaVersion");
        if (schema != 1 && schema != 2) throw new IllegalArgumentException("Manifest schemaVersion must be 1 or 2");
        String name = safeText(input, "serverName", 256);
        int revision = input.has("manifestVersion") ? integer(input, "manifestVersion") : 1;
        if (revision < 1) throw new IllegalArgumentException("manifestVersion must be positive");
        if (!input.has("mods") || !input.get("mods").isJsonArray()) throw new IllegalArgumentException("mods must be an array");
        JsonArray entries = input.getAsJsonArray("mods");
        if (entries.size() > 256) throw new IllegalArgumentException("At most 256 mods are allowed");
        JsonArray output = new JsonArray();
        Set<String> ids = new HashSet<>();
        for (JsonElement element : entries) {
            if (!element.isJsonObject()) throw new IllegalArgumentException("Each mod must be an object");
            JsonObject entry = element.getAsJsonObject();
            boolean required = bool(entry, "required");
            JsonObject resolved;
            if (schema == 2) {
                String slug = string(entry, "slug", 64);
                if (!slug.matches("[A-Za-z0-9][A-Za-z0-9_-]{0,63}")) throw new IllegalArgumentException("Invalid Modrinth slug/ID");
                String override = entry.has("modId") ? string(entry, "modId", 64) : slug;
                try {
                    resolved = resolver.resolve(slug, override).deepCopy();
                } catch (Exception e) {
                    if (required) throw new IOException("Cannot resolve required mod '" + slug + "'", e);
                    logger.warn("Skipping unresolved optional mod '{}': {}", slug, e.getMessage());
                    continue;
                }
                resolved.addProperty("required", required);
            } else {
                resolved = entry.deepCopy();
            }
            validateEntry(resolved);
            if (!ids.add(resolved.get("modId").getAsString())) throw new IllegalArgumentException("Duplicate modId in manifest");
            JsonObject clean = new JsonObject();
            for (String key : new String[]{"modId", "displayName", "requiredVersion", "required", "modrinthProjectId", "hashAlgorithm", "expectedHash"})
                clean.add(key, resolved.get(key));
            output.add(clean);
        }
        JsonObject payload = new JsonObject();
        payload.addProperty("schemaVersion", 1);
        payload.addProperty("manifestVersion", revision);
        payload.addProperty("serverName", name);
        payload.add("mods", output);
        return GSON.toJson(payload).getBytes(StandardCharsets.UTF_8);
    }

    static void validateEntry(JsonObject entry) {
        if (!string(entry, "modId", 64).matches("[a-z0-9_-]{1,64}")) throw new IllegalArgumentException("Invalid modId; use the actual Fabric mod ID as modId override");
        safeText(entry, "displayName", 256);
        if (!safeText(entry, "requiredVersion", 64).matches("[A-Za-z0-9.+_-]{1,64}")) throw new IllegalArgumentException("Invalid requiredVersion");
        bool(entry, "required");
        if (!string(entry, "modrinthProjectId", 16).matches("[A-Za-z0-9]{8}")) throw new IllegalArgumentException("Invalid Modrinth project ID");
        String algorithm = string(entry, "hashAlgorithm", 16);
        int length = switch (algorithm) { case "SHA-512" -> 128; case "SHA-256" -> 64; default -> throw new IllegalArgumentException("Unsupported hash algorithm"); };
        if (!string(entry, "expectedHash", 128).matches("[0-9a-f]{" + length + "}")) throw new IllegalArgumentException("Invalid expectedHash");
    }

    private static String safeText(JsonObject object, String key, int limit) {
        String text = string(object, key, limit);
        if (text.contains("://") || text.contains("/") || text.contains("\\"))
            throw new IllegalArgumentException("URL/path characters are not allowed in " + key);
        return text;
    }

    static String string(JsonObject object, String key, int limit) {
        JsonElement element = object.get(key);
        if (element == null || !element.isJsonPrimitive() || !element.getAsJsonPrimitive().isString()) throw new IllegalArgumentException("Missing/non-string field: " + key);
        String text = element.getAsString();
        if (text.isBlank() || text.length() > limit || text.codePoints().anyMatch(Character::isISOControl)) throw new IllegalArgumentException("Invalid field: " + key);
        return text;
    }

    private static boolean bool(JsonObject object, String key) {
        JsonElement value = object.get(key);
        if (value == null || !value.isJsonPrimitive() || !value.getAsJsonPrimitive().isBoolean()) throw new IllegalArgumentException("Missing/non-boolean field: " + key);
        return value.getAsBoolean();
    }

    private static int integer(JsonObject object, String key) {
        JsonElement value = object.get(key);
        if (value == null || !value.isJsonPrimitive() || !value.getAsJsonPrimitive().isNumber() || !value.toString().matches("-?[0-9]+")) throw new IllegalArgumentException("Missing/non-integer field: " + key);
        return value.getAsBigDecimal().intValueExact();
    }
}
