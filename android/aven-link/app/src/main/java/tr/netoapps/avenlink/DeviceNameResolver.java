package tr.netoapps.avenlink;

final class DeviceNameResolver {
    private static final int MAX_LENGTH = 80;

    private DeviceNameResolver() {
    }

    static String resolve(String deviceName, String model) {
        String resolved = usableName(deviceName);
        if (resolved == null) {
            resolved = usableName(model);
        }
        return resolved == null ? "Aven Telefon" : resolved;
    }

    private static String usableName(String value) {
        if (value == null) {
            return null;
        }
        String clean = value.trim();
        if (clean.length() == 0
                || "unknown".equalsIgnoreCase(clean)
                || "null".equalsIgnoreCase(clean)) {
            return null;
        }
        return clean.length() > MAX_LENGTH ? clean.substring(0, MAX_LENGTH) : clean;
    }
}
