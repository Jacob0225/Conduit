package com.jacob0225.conduit.velocity;

import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;
import org.slf4j.LoggerFactory;
import java.nio.file.*;
import static org.junit.jupiter.api.Assertions.*;

class VelocityConfigTest {
    @TempDir Path dir;
    @Test void createsStandaloneDefaults() {
        var c = VelocityConfig.load(dir,LoggerFactory.getLogger(getClass()));
        assertEquals("0.0.0.0",c.bindAddress()); assertEquals("26.3",c.minecraftVersion()); assertEquals("fabric",c.modLoader());
        assertTrue(c.enabled()); assertEquals(25566,c.httpPort());
    }
    @Test void preservesExternalAndHostOverrides() throws Exception {
        Files.writeString(dir.resolve("conduit-velocity.properties"), "httpPort=28950\nminecraftVersion=26.3\npublicBaseUrl=https://mods.example.com/conduit\nhost.play.example.com=https://mods.example.com/pack\n");
        var c = VelocityConfig.load(dir,LoggerFactory.getLogger(getClass()));
        assertEquals("https://mods.example.com/pack",c.endpointFor("PLAY.EXAMPLE.COM.").publicBaseUrl());
        assertEquals("https://mods.example.com/conduit",c.endpointFor("other.example.com").publicBaseUrl());
        assertEquals("26.3",c.minecraftVersion());
    }
    @Test void rejectsInvalidTargetVersion() throws Exception {
        Files.writeString(dir.resolve("conduit-velocity.properties"), "minecraftVersion=../bad\n");
        assertThrows(IllegalArgumentException.class, () -> VelocityConfig.load(dir,LoggerFactory.getLogger(getClass())));
    }
}
