package tr.netoapps.avenlink;

import java.net.URI;
import java.util.Locale;

/** Trusted locations for Aven's downloadable .avn package. */
public final class AvnPackageSource {
    public static final String DEFAULT_INSTALL_URL =
            "https://raw.githubusercontent.com/GeceKusu-TR/Aven/"
                    + "codex/aven-link-hidden-shizuku/downloads/aven-7.0.0-recovery.avn";

    private AvnPackageSource() {
    }

    public static boolean isTrustedUrl(String value) {
        if (value == null || value.length() > 2048) {
            return false;
        }
        try {
            URI uri = URI.create(value);
            String host = uri.getHost();
            String path = uri.getPath();
            return "https".equalsIgnoreCase(uri.getScheme())
                    && host != null
                    && host.toLowerCase(Locale.ROOT).equals("raw.githubusercontent.com")
                    && uri.getUserInfo() == null
                    && uri.getPort() == -1
                    && path != null
                    && path.matches("/GeceKusu-TR/Aven/[A-Za-z0-9._/-]+\\.avn")
                    && !path.contains("..")
                    && uri.getQuery() == null
                    && uri.getFragment() == null;
        } catch (IllegalArgumentException error) {
            return false;
        }
    }
}
