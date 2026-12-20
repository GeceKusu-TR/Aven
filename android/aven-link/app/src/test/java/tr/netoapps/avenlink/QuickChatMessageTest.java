package tr.netoapps.avenlink;

import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertNull;

import org.junit.Test;

public final class QuickChatMessageTest {
    @Test
    public void trimsMessageAndRejectsBlankInput() {
        assertEquals("Merhaba", QuickChatMessage.normalize("  Merhaba  "));
        assertNull(QuickChatMessage.normalize("   "));
    }

    @Test
    public void limitsMessageToFourThousandCharacters() {
        String longMessage = new String(new char[4_001]).replace('\0', 'x');

        assertEquals(4_000, QuickChatMessage.normalize(longMessage).length());
    }
}
