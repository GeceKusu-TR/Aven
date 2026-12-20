package tr.netoapps.avenlink;

import android.content.Context;
import android.net.ConnectivityManager;
import android.net.LinkProperties;
import android.net.Network;
import android.net.NetworkCapabilities;

import java.net.InetAddress;
import java.net.URL;
import java.util.ArrayList;
import java.util.List;
import javax.net.ssl.HttpsURLConnection;

final class NetOpsDeviceTools {
    private NetOpsDeviceTools() {}

    static String connectionSummary(Context context) {
        ConnectivityManager manager = (ConnectivityManager)
                context.getSystemService(Context.CONNECTIVITY_SERVICE);
        if (manager == null) return "Android ağ servisi kullanılamıyor.";
        Network network = manager.getActiveNetwork();
        if (network == null) return "Etkin ağ yok. Wi-Fi veya mobil veriyi kontrol et.";

        NetworkCapabilities capabilities = manager.getNetworkCapabilities(network);
        LinkProperties properties = manager.getLinkProperties(network);
        List<String> types = new ArrayList<>();
        if (capabilities != null) {
            if (capabilities.hasTransport(NetworkCapabilities.TRANSPORT_WIFI)) types.add("Wi-Fi");
            if (capabilities.hasTransport(NetworkCapabilities.TRANSPORT_CELLULAR)) types.add("Mobil veri");
            if (capabilities.hasTransport(NetworkCapabilities.TRANSPORT_ETHERNET)) types.add("Ethernet");
            if (capabilities.hasCapability(NetworkCapabilities.NET_CAPABILITY_INTERNET)) {
                types.add(capabilities.hasCapability(NetworkCapabilities.NET_CAPABILITY_VALIDATED)
                        ? "internet doğrulandı" : "internet doğrulanmadı");
            }
        }
        StringBuilder result = new StringBuilder(types.isEmpty() ? "Ağ bağlı" : String.join(" · ", types));
        if (properties != null) {
            List<String> addresses = new ArrayList<>();
            properties.getLinkAddresses().forEach(address -> addresses.add(address.getAddress().getHostAddress()));
            if (!addresses.isEmpty()) result.append("\nIP: ").append(String.join(", ", addresses));
            List<String> dns = new ArrayList<>();
            properties.getDnsServers().forEach(address -> dns.add(address.getHostAddress()));
            if (!dns.isEmpty()) result.append("\nDNS: ").append(String.join(", ", dns));
        }
        return result.toString();
    }

    static String resolve(String host) throws Exception {
        String normalized = host == null ? "" : host.trim();
        if (normalized.length() < 1 || normalized.length() > 253
                || !normalized.matches("(?i)[a-z0-9](?:[a-z0-9.-]*[a-z0-9])?")) {
            throw new IllegalArgumentException("Geçerli bir alan adı yaz (ör. example.com). IP taraması yapılmaz.");
        }
        InetAddress[] addresses = InetAddress.getAllByName(normalized);
        if (addresses.length == 0) throw new IllegalStateException("DNS yanıtı alınamadı.");
        StringBuilder result = new StringBuilder(normalized + " için DNS yanıtı:");
        for (int i = 0; i < Math.min(addresses.length, 5); i++) {
            result.append("\n• ").append(addresses[i].getHostAddress());
        }
        return result.toString();
    }

    static String checkInternet() throws Exception {
        HttpsURLConnection connection = (HttpsURLConnection)
                new URL("https://connectivitycheck.gstatic.com/generate_204").openConnection();
        connection.setConnectTimeout(5000);
        connection.setReadTimeout(5000);
        connection.setInstanceFollowRedirects(false);
        connection.setRequestMethod("GET");
        try {
            int code = connection.getResponseCode();
            return code == 204 ? "HTTPS erişimi çalışıyor (204)."
                    : "HTTPS yanıtı alındı; HTTP " + code + ".";
        } finally {
            connection.disconnect();
        }
    }
}
