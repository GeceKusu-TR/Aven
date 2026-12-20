package tr.netoapps.avenlink;

public final class QuickChatMessage {
    private static final int MAX_LENGTH = 4_000;

    private QuickChatMessage() {
    }

    public static String normalize(String message) {
        if (message == null) {
            return null;
        }
        String normalized = message.trim();
        if (normalized.length() == 0) {
            return null;
        }
        return normalized.length() > MAX_LENGTH
                ? normalized.substring(0, MAX_LENGTH)
                : normalized;
    }
}
