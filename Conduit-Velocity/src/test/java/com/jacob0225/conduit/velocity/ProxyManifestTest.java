package com.jacob0225.conduit.velocity;

import com.google.gson.*;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;
import org.slf4j.LoggerFactory;
import java.nio.file.*;
import java.nio.charset.StandardCharsets;
import java.io.IOException;
import static org.junit.jupiter.api.Assertions.*;

class ProxyManifestTest {
    @TempDir Path dir;
    private final org.slf4j.Logger logger = LoggerFactory.getLogger(getClass());
    private JsonObject resolved() {
        return JsonParser.parseString("""
                {"modId":"blockus","displayName":"Blockus","requiredVersion":"2.18.4+26.3",
                 "required":true,"modrinthProjectId":"zFiY2Go0","hashAlgorithm":"SHA-512","expectedHash":"HASH"}
                """.replace("HASH", "a".repeat(128))).getAsJsonObject();
    }
    private JsonObject load(String json, ProxyManifest.Resolver resolver) throws Exception {
        Path path = dir.resolve("manifest.json");
        Files.writeString(path, json);
        return JsonParser.parseString(new String(ProxyManifest.load(path, resolver, logger), StandardCharsets.UTF_8)).getAsJsonObject();
    }
    @Test void createsEmptyTemplateWithoutBackendOrNetwork() throws Exception {
        var bytes = ProxyManifest.load(dir.resolve("manifest.json"), (a,b) -> { throw new AssertionError(); }, logger);
        var wire = JsonParser.parseString(new String(bytes, StandardCharsets.UTF_8)).getAsJsonObject();
        assertEquals(1, wire.get("schemaVersion").getAsInt());
        assertEquals(0, wire.getAsJsonArray("mods").size());
        assertTrue(Files.readString(dir.resolve("manifest.json")).contains("\"schemaVersion\": 2"));
    }
    @Test void convertsSlugManifestToClientWireFormat() throws Exception {
        var wire = load("""
                {"schemaVersion":2,"manifestVersion":4,"serverName":"Proxy","mods":[{"slug":"blockus","required":true}]}
                """, (slug,id) -> { assertEquals("blockus", slug); assertEquals("blockus", id); return resolved(); });
        assertEquals(1, wire.get("schemaVersion").getAsInt());
        assertEquals(4, wire.get("manifestVersion").getAsInt());
        assertEquals("SHA-512", wire.getAsJsonArray("mods").get(0).getAsJsonObject().get("hashAlgorithm").getAsString());
        assertFalse(wire.toString().contains("https://"));
    }
    @Test void supportsModIdOverride() throws Exception {
        load("""
                {"schemaVersion":2,"serverName":"Proxy","mods":[{"slug":"example-mod","modId":"example_mod","required":true}]}
                """, (slug,id) -> { assertEquals("example_mod", id); return resolved(); });
    }
    @Test void requiredResolutionFailureNeverProducesEmptySuccess() {
        assertThrows(IOException.class, () -> load("""
                {"schemaVersion":2,"serverName":"Proxy","mods":[{"slug":"blockus","required":true}]}
                """, (a,b) -> { throw new IOException("Unavailable"); }));
    }
    @Test void optionalResolutionFailureCanBeSkipped() throws Exception {
        assertTrue(load("""
                {"schemaVersion":2,"serverName":"Proxy","mods":[{"slug":"blockus","required":false}]}
                """, (a,b) -> { throw new IOException("Unavailable"); }).getAsJsonArray("mods").isEmpty());
    }
    @Test void pinnedSchemaOneWorksWithoutModrinth() throws Exception {
        var root = new JsonObject(); root.addProperty("schemaVersion",1); root.addProperty("serverName","Pinned");
        var mods = new JsonArray(); mods.add(resolved()); root.add("mods",mods);
        assertEquals(1, load(root.toString(), (a,b) -> { throw new AssertionError(); }).getAsJsonArray("mods").size());
    }
    @Test void rejectsWrongTypesAndUnsafeSlugs() {
        for (String entry : new String[]{"{\"slug\":\"../private\",\"required\":true}", "{\"slug\":\"blockus\",\"required\":\"true\"}"}) {
            assertThrows(IllegalArgumentException.class, () -> load("{\"schemaVersion\":2,\"serverName\":\"Proxy\",\"mods\":[" + entry + "]}", (a,b) -> resolved()));
        }
    }
    @Test void rejectsDuplicates() {
        assertThrows(IllegalArgumentException.class, () -> load("""
                {"schemaVersion":2,"serverName":"Proxy","mods":[{"slug":"blockus","required":true},{"slug":"blockus","required":true}]}
                """, (a,b) -> resolved()));
    }
    @Test void rejectsTamperedHashAndUnsupportedSchema() {
        var entry = resolved(); entry.addProperty("expectedHash", "not a hash");
        assertThrows(IllegalArgumentException.class, () -> ProxyManifest.validateEntry(entry));
        assertThrows(IllegalArgumentException.class, () -> load("{\"schemaVersion\":3,\"serverName\":\"Proxy\",\"mods\":[]}", (a,b) -> resolved()));
    }
    @Test void rejectsExcessiveManifestSize() throws Exception {
        var path = dir.resolve("manifest.json"); Files.writeString(path, " ".repeat(1024 * 1024 + 1));
        assertThrows(IOException.class, () -> ProxyManifest.load(path, (a,b) -> resolved(), logger));
    }
}
