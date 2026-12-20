package tr.netoapps.avenlink;

import org.junit.Test;

import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertNull;

public final class WakePhraseTest {
    @Test
    public void acceptsWakePhraseByItself() {
        assertEquals("", WakePhrase.commandAfterWakePhrase("Hey Aven"));
        assertEquals("", WakePhrase.commandAfterWakePhrase("hey a ven"));
    }

    @Test
    public void extractsCommandSpokenWithWakePhrase() {
        assertEquals("hava nasıl", WakePhrase.commandAfterWakePhrase("Hey Aven, hava nasıl?"));
    }

    @Test
    public void ignoresSimilarTextWithoutWakePhrase() {
        assertNull(WakePhrase.commandAfterWakePhrase("Aven hava nasıl"));
    }
}
