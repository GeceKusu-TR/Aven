package tr.netoapps.avenlink;

import java.util.Locale;

final class WakePhrase {
    private WakePhrase() { }

    static String commandAfterWakePhrase(String spoken) {
        String normalized = spoken == null ? "" : spoken.toLowerCase(new Locale("tr", "TR"))
                .replaceAll("[^\\p{L}\\p{N}\\s]", " ")
                .replaceAll("\\s+", " ").trim();
        if (normalized.equals("hey aven") || normalized.equals("hey a ven")) {
            return "";
        }
        if (normalized.startsWith("hey aven ")) {
            return normalized.substring("hey aven ".length()).trim();
        }
        if (normalized.startsWith("hey a ven ")) {
            return normalized.substring("hey a ven ".length()).trim();
        }
        return null;
    }
}
