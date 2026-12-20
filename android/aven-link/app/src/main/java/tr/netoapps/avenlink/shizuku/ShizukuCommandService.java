package tr.netoapps.avenlink.shizuku;

import android.os.RemoteException;

import java.io.BufferedReader;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;

public final class ShizukuCommandService extends IShizukuCommandService.Stub {
    private static final int OUTPUT_LIMIT = 6_000;

    @Override
    public String runCommand(String commandId) throws RemoteException {
        try {
            switch (commandId) {
                case "device":
                    return "Model: " + run("getprop", "ro.product.model")
                            + "\nAndroid: " + run("getprop", "ro.build.version.release")
                            + "\nBuild: " + run("getprop", "ro.build.display.id");
                case "battery":
                    return run("dumpsys", "battery");
                case "packages":
                    return run("pm", "list", "packages", "-3");
                default:
                    throw new SecurityException("Bu komut izin listesinde yok.");
            }
        } catch (Exception exception) {
            throw new RemoteException(exception.getMessage());
        }
    }

    private static String run(String... args) throws Exception {
        Process process = Runtime.getRuntime().exec(args);
        StringBuilder output = new StringBuilder();
        try (BufferedReader reader = new BufferedReader(new InputStreamReader(
                process.getInputStream(), StandardCharsets.UTF_8))) {
            String line;
            while ((line = reader.readLine()) != null) {
                if (output.length() < OUTPUT_LIMIT) output.append(line).append('\n');
            }
        }
        int status = process.waitFor();
        if (status != 0) throw new IllegalStateException("Komut başarısız (" + status + ").");
        String result = output.toString().trim();
        return result.isEmpty() ? "Sonuç yok." : result;
    }

    @Override
    public void destroy() {
        System.exit(0);
    }

}
