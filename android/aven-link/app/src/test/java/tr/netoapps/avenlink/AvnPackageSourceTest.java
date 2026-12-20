package tr.netoapps.avenlink;

import org.junit.Test;

import static org.junit.Assert.assertFalse;
import static org.junit.Assert.assertTrue;

public final class AvnPackageSourceTest {
    @Test
    public void onlyAcceptsHttpsAvnFilesFromTheOfficialRepository() {
        assertTrue(AvnPackageSource.isTrustedUrl(AvnPackageSource.DEFAULT_INSTALL_URL));
        assertTrue(AvnPackageSource.DEFAULT_INSTALL_URL.endsWith(
                "/downloads/aven-7.0.0-recovery.avn"));
        assertFalse(AvnPackageSource.isTrustedUrl(
                "http://raw.githubusercontent.com/GeceKusu-TR/Aven/main/downloads/install.avn"));
        assertFalse(AvnPackageSource.isTrustedUrl(
                "https://raw.githubusercontent.com.evil/GeceKusu-TR/Aven/main/a.avn"));
        assertFalse(AvnPackageSource.isTrustedUrl(
                "https://raw.githubusercontent.com/other/Aven/main/a.avn"));
        assertFalse(AvnPackageSource.isTrustedUrl(
                "https://raw.githubusercontent.com/GeceKusu-TR/Aven/main/a.zip"));
    }
}
