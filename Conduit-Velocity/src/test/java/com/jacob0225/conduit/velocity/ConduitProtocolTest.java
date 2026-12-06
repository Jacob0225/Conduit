package com.jacob0225.conduit.velocity;

import org.junit.jupiter.api.Test;
import java.nio.charset.StandardCharsets;
import static org.junit.jupiter.api.Assertions.*;

class ConduitProtocolTest {
    @Test void advertisesVarintPortAndUtf8BaseUrl() {
        var url = "https://mods.example.com";
        byte[] packet = ConduitProtocol.advertisement(25566,url);
        assertEquals(0xde,packet[0] & 255); assertEquals(0xc7,packet[1] & 255); assertEquals(1,packet[2]);
        assertEquals(url.length(),packet[3]);
        assertEquals(url,new String(packet,4,packet.length-4,StandardCharsets.UTF_8));
    }
    @Test void validatesAdvertisementLimits() {
        assertThrows(IllegalArgumentException.class, () -> ConduitProtocol.advertisement(0,""));
        assertThrows(IllegalArgumentException.class, () -> ConduitProtocol.advertisement(25566,"a".repeat(2049)));
    }
    @Test void vanillaNullResponseIsOptionalButSetupIsPreserved() {
        assertEquals(ConduitProtocol.READY,ConduitProtocol.responseStatus(null));
        assertEquals(ConduitProtocol.NEEDS_SETUP,ConduitProtocol.responseStatus(new byte[]{1}));
        assertEquals(ConduitProtocol.ENDPOINT_UNREACHABLE,ConduitProtocol.responseStatus(new byte[]{2}));
    }
}
