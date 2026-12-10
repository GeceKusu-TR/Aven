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
    public void mediaCommandsOnlyAcceptAllowlistedActions() throws Exception {
        assertTrue(LinkClient.isAllowedMediaAction("play"));
        assertTrue(LinkClient.isAllowedMediaAction("previous"));
        assertTrue(!LinkClient.isAllowedMediaAction("shell"));
    }
}
