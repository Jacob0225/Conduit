package com.jacob0225.conduit.velocity;

import com.sun.net.httpserver.HttpExchange;
import com.sun.net.httpserver.HttpServer;
import java.io.IOException;
import java.net.InetSocketAddress;
import java.nio.charset.StandardCharsets;
import java.util.concurrent.*;

/** Exposes only immutable manifest bytes, never files or downloaded jars. */
final class ManifestHttpServer implements AutoCloseable {
    private final HttpServer server;
    private final ExecutorService executor;

    ManifestHttpServer(String bind, int port, byte[] manifest) throws IOException {
        byte[] snapshot = manifest.clone();
        server = HttpServer.create(new InetSocketAddress(bind, port), 32);
        executor = new ThreadPoolExecutor(2, 4, 30, TimeUnit.SECONDS, new ArrayBlockingQueue<>(64), r -> {
            Thread thread = new Thread(r, "Conduit-Velocity-HTTP"); thread.setDaemon(true); return thread;
        }, new ThreadPoolExecutor.AbortPolicy());
        server.setExecutor(executor);
        server.createContext("/", exchange -> handle(exchange, snapshot));
    }
    void start() { server.start(); }
    int port() { return server.getAddress().getPort(); }

    private static void handle(HttpExchange exchange, byte[] manifest) throws IOException {
        try (exchange) {
            String method = exchange.getRequestMethod();
            if (!method.equals("GET") && !method.equals("HEAD")) {
                exchange.getResponseHeaders().set("Allow", "GET, HEAD");
                exchange.sendResponseHeaders(405, -1); return;
            }
            String path = exchange.getRequestURI().getPath();
            if (!path.equals("/") && !path.equals("/manifest.json")) { exchange.sendResponseHeaders(404, -1); return; }
            byte[] bytes = path.equals("/manifest.json") ? manifest : "Conduit Velocity 2.0.0\n".getBytes(StandardCharsets.UTF_8);
            exchange.getResponseHeaders().set("Content-Type", path.equals("/manifest.json") ? "application/json; charset=utf-8" : "text/plain; charset=utf-8");
            exchange.getResponseHeaders().set("Cache-Control", "no-store");
            exchange.getResponseHeaders().set("X-Content-Type-Options", "nosniff");
            exchange.getResponseHeaders().set("Content-Length", Integer.toString(bytes.length));
            exchange.sendResponseHeaders(200, method.equals("HEAD") ? -1 : bytes.length);
            if (!method.equals("HEAD")) exchange.getResponseBody().write(bytes);
        }
    }
    @Override public void close() { server.stop(0); executor.shutdownNow(); }
}
