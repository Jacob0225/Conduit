package com.jacob0225.conduit.velocity;

import com.sun.net.httpserver.HttpServer;
import org.junit.jupiter.api.Test;
import java.net.*;
import java.nio.charset.StandardCharsets;
import java.io.IOException;
import static org.junit.jupiter.api.Assertions.*;

class ModrinthResolverTest {
    private void check(String cdn, String mc, boolean success) throws Exception {
        var server = HttpServer.create(new InetSocketAddress("127.0.0.1",0),0);
        server.createContext("/v2/project/blockus", exchange -> {
            String body = exchange.getRequestURI().getPath().endsWith("/version") ? """
                    [{"game_versions":["MC"],"loaders":["fabric"],"version_number":"2.18.4+26.3",
                    "files":[{"filename":"wrong.jar","primary":false,"url":"https://bad.invalid/test.jar","hashes":{"sha512":"HASH"}},
                    {"filename":"blockus.jar","primary":true,"url":"CDN","hashes":{"sha512":"HASH"}}]}]
                    """.replace("MC",mc).replace("CDN",cdn).replace("HASH","a".repeat(128))
                    : "{\"id\":\"zFiY2Go0\",\"title\":\"Blockus\"}";
            byte[] bytes = body.getBytes(StandardCharsets.UTF_8); exchange.sendResponseHeaders(200,bytes.length);
            exchange.getResponseBody().write(bytes); exchange.close();
        });
        server.start();
        try (var resolver = new ModrinthResolver("26.3","fabric",URI.create("http://127.0.0.1:"+server.getAddress().getPort()+"/v2/"))) {
            if (success) assertEquals("zFiY2Go0",resolver.resolve("blockus","blockus").get("modrinthProjectId").getAsString());
            else assertThrows(IOException.class, () -> resolver.resolve("blockus","blockus"));
        } finally { server.stop(0); }
    }
    @Test void selectsPrimaryHashedFile() throws Exception { check("https://cdn.modrinth.com/data/test/blockus.jar","26.3",true); }
    @Test void rejectsForeignFileHost() throws Exception { check("https://example.com/blockus.jar","26.3",false); }
    @Test void rejectsWrongMinecraftEvenIfApiReturnsIt() throws Exception { check("https://cdn.modrinth.com/data/test/blockus.jar","unsupported",false); }
}
