package tr.netoapps.avenlink;

import static org.junit.Assert.assertTrue;

import org.junit.Test;

public class LinkJsonTest {
    @Test
    public void registrationNameUsesAvenIdentity() {
        assertTrue("Aven Telefon".equals(LinkClient.normalizeName("Telefon")));
        assertTrue("Aven Pixel".equals(LinkClient.normalizeName("Aven Pixel")));
        assertTrue("Aven Telefon".equals(LinkClient.normalizeName("")));
    }

    @Test
    public void deviceNameUsesAndroidNameThenModelThenSafeFallback() {
        assertTrue("Kullanıcının Telefonu".equals(
                DeviceNameResolver.resolve(" Kullanıcının Telefonu ", "RMX3890")
        ));
        assertTrue("RMX3890".equals(DeviceNameResolver.resolve(" ", "RMX3890")));
        assertTrue("Aven Telefon".equals(DeviceNameResolver.resolve("unknown", "null")));
    }

    @Test
    public void mediaCommandsOnlyAcceptAllowlistedActions() throws Exception {
        assertTrue(LinkClient.isAllowedMediaAction("play"));
        assertTrue(LinkClient.isAllowedMediaAction("previous"));
        assertTrue(!LinkClient.isAllowedMediaAction("shell"));
    }

    @Test
    public void loopbackTermuxUrlDoesNotNeedToken() {
        assertTrue(LinkClient.isLoopbackUrl("http://127.0.0.1:8765"));
        assertTrue(LinkClient.isLoopbackUrl("http://localhost:8765"));
        assertTrue(!LinkClient.isLoopbackUrl("http://aven.example.test:8765"));
        assertTrue(!LinkClient.isLoopbackUrl("http://[::1]:8765"));
    }

    @Test
    public void remoteConnectionsRequireHttps() {
        assertTrue(LinkClient.isAllowedServerUrl("http://127.0.0.1:8765"));
        assertTrue(LinkClient.isAllowedServerUrl("https://aven.example.test:8765"));
        assertTrue(!LinkClient.isAllowedServerUrl("http://aven.example.test:8765"));
        assertTrue(!LinkClient.isAllowedServerUrl("https://user@aven.example.test"));
    }
}
