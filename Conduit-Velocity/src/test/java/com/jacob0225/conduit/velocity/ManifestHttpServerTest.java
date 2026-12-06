package com.jacob0225.conduit.velocity;

import org.junit.jupiter.api.Test;
import java.net.URI;
import java.net.http.*;
import java.nio.charset.StandardCharsets;
import static org.junit.jupiter.api.Assertions.*;

class ManifestHttpServerTest {
    @Test void servesImmutableManifestWithoutAnyBackend() throws Exception {
        byte[] bytes = "{\"schemaVersion\":1,\"mods\":[]}".getBytes(StandardCharsets.UTF_8);
        try (var server = new ManifestHttpServer("127.0.0.1", 0, bytes); var client = HttpClient.newHttpClient()) {
            server.start(); bytes[0] = 'x';
            var response = client.send(HttpRequest.newBuilder(URI.create("http://127.0.0.1:" + server.port() + "/manifest.json")).build(), HttpResponse.BodyHandlers.ofString());
            assertEquals(200, response.statusCode()); assertTrue(response.body().startsWith("{"));
            assertEquals("no-store", response.headers().firstValue("Cache-Control").orElseThrow());
            assertTrue(response.headers().firstValue("Content-Type").orElseThrow().startsWith("application/json"));
        }
    }
    @Test void limitsRoutesMethodsAndSupportsHead() throws Exception {
        try (var server = new ManifestHttpServer("127.0.0.1", 0, "{}".getBytes(StandardCharsets.UTF_8)); var client = HttpClient.newHttpClient()) {
            server.start(); String base = "http://127.0.0.1:" + server.port();
            var head = client.send(HttpRequest.newBuilder(URI.create(base + "/manifest.json")).method("HEAD", HttpRequest.BodyPublishers.noBody()).build(), HttpResponse.BodyHandlers.ofString());
            assertEquals(200, head.statusCode()); assertEquals("", head.body());
            for (String path : new String[]{"/config/conduit-velocity.properties", "/manifest.json/extra", "/../manifest.json"}) {
                assertEquals(404, client.send(HttpRequest.newBuilder(URI.create(base + path)).build(), HttpResponse.BodyHandlers.discarding()).statusCode());
            }
            assertEquals(405, client.send(HttpRequest.newBuilder(URI.create(base + "/manifest.json")).POST(HttpRequest.BodyPublishers.ofString("bad")).build(), HttpResponse.BodyHandlers.discarding()).statusCode());
        }
    }
}
