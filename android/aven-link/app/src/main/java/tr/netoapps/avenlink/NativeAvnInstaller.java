package tr.netoapps.avenlink;

import android.content.Context;
import android.net.Uri;

import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;

import java.io.BufferedInputStream;
import java.io.BufferedOutputStream;
import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.URI;
import java.net.URL;
import java.nio.file.AtomicMoveNotSupportedException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardCopyOption;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.ArrayList;
import java.util.Collections;
import java.util.Enumeration;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Set;
import java.util.UUID;
import java.util.zip.ZipEntry;
import java.util.zip.ZipFile;

/** Downloads and safely stages an Aven Core .avn bundle without Termux. */
public final class NativeAvnInstaller {
    private static final long MAX_BUNDLE_BYTES = 64L * 1024L * 1024L;
    private static final long MAX_FILE_BYTES = 8L * 1024L * 1024L;
    private static final int MAX_FILE_COUNT = 256;
    private static final int MAX_MANIFEST_BYTES = 1024 * 1024;
    private static final Set<String> ROOT_FILES;
    private static final Set<String> ROOT_DIRECTORIES;
    private static final Set<String> REQUIRED_FILES;

    static {
        Set<String> rootFiles = new HashSet<>();
        Collections.addAll(rootFiles, "aven_launcher.sh", "main.py", "pyproject.toml",
                "requirements.txt", "requirements-dev.txt");
        ROOT_FILES = Collections.unmodifiableSet(rootFiles);

        Set<String> rootDirectories = new HashSet<>();
        Collections.addAll(rootDirectories, "aven", "data", "web");
        ROOT_DIRECTORIES = Collections.unmodifiableSet(rootDirectories);

        Set<String> required = new HashSet<>();
        Collections.addAll(required, "aven/__init__.py", "aven/__main__.py",
                "aven/web_server.py", "aven_launcher.sh", "pyproject.toml");
        REQUIRED_FILES = Collections.unmodifiableSet(required);
    }

    private NativeAvnInstaller() {
    }

    public interface StatusListener {
        void onStatus(String message);
    }

    public static String installBundledAsset(Context context, StatusListener listener)
            throws IOException {
        Path archive = Files.createTempFile(context.getCacheDir().toPath(),
                "aven-bundled-", ".avn");
        try (InputStream input = context.getAssets().open("install.avn")) {
            copyBounded(input, archive, -1, listener);
            report(listener, "Paket SHA-256 ve dosya yolları doğrulanıyor...");
            return installArchive(archive, context.getFilesDir().toPath(), listener);
        } finally {
            Files.deleteIfExists(archive);
        }
    }

    public static String downloadAndInstall(
            Context context,
            String sourceUrl,
            StatusListener listener
    ) throws IOException {
        if (!AvnPackageSource.isTrustedUrl(sourceUrl)) {
            throw new IOException("Yalnızca Aven GitHub deposundaki HTTPS .avn adresleri kabul edilir.");
        }
        Path archive = Files.createTempFile(context.getCacheDir().toPath(),
                "aven-core-", ".avn");
        try {
            download(sourceUrl, archive, listener);
            report(listener, "Paket SHA-256 ve dosya yolları doğrulanıyor...");
            return installArchive(archive, context.getFilesDir().toPath(), listener);
        } finally {
            Files.deleteIfExists(archive);
        }
    }

    public static String downloadLatestOrBundled(
            Context context,
            String sourceUrl,
            StatusListener listener
    ) throws IOException {
        try {
            return downloadAndInstall(context, sourceUrl, listener);
        } catch (IOException error) {
            if (error.getMessage() == null
                    || !error.getMessage().contains("HTTP 404")) {
                throw error;
            }
            report(listener,
                    "GitHub'da henüz .avn yok; Aven uygulamasındaki paket kuruluyor...");
            String local = installBundledAsset(context, listener);
            return "GitHub'da yayımlanmış .avn bulunamadı; uygulamayla gelen paket kuruldu.\n"
                    + local;
        }
    }

    public static String installFromUri(
            Context context,
            Uri source,
            StatusListener listener
    ) throws IOException {
        if (source == null) {
            throw new IOException("Bir .avn dosyası seçilmedi.");
        }
        Path archive = Files.createTempFile(context.getCacheDir().toPath(),
                "aven-import-", ".avn");
        try {
            InputStream input = context.getContentResolver().openInputStream(source);
            if (input == null) {
                throw new IOException("Seçilen dosya okunamadı.");
            }
            try (InputStream stream = input) {
                copyBounded(stream, archive, -1, listener);
            }
            report(listener, "Paket SHA-256 ve dosya yolları doğrulanıyor...");
            return installArchive(archive, context.getFilesDir().toPath(), listener);
        } finally {
            Files.deleteIfExists(archive);
        }
    }

    public static boolean isSafePayloadPath(String value) {
        if (value == null || value.isEmpty() || value.length() > 512
                || value.startsWith("/") || value.indexOf('\\') >= 0
                || value.indexOf(':') >= 0 || value.indexOf('\0') >= 0) {
            return false;
        }
        String[] parts = value.split("/", -1);
        for (String part : parts) {
            if (part.isEmpty() || part.equals(".") || part.equals("..")) {
                return false;
            }
        }
        if (value.endsWith(".pyc") || value.endsWith(".pyo")
                || value.contains("/__pycache__/")) {
            return false;
        }
        if (ROOT_FILES.contains(value)) {
            return true;
        }
        return parts.length > 1 && ROOT_DIRECTORIES.contains(parts[0]);
    }

    private static void download(String source, Path destination, StatusListener listener)
            throws IOException {
        String currentUrl = source;
        for (int redirects = 0; redirects <= 5; redirects++) {
            HttpURLConnection connection = null;
            try {
                URL url = URI.create(currentUrl).toURL();
                connection = (HttpURLConnection) url.openConnection();
                connection.setConnectTimeout(15_000);
                connection.setReadTimeout(30_000);
                connection.setInstanceFollowRedirects(false);
                connection.setRequestProperty("User-Agent", "Aven-Link-Installer/1.0");
                int status = connection.getResponseCode();
                if (status >= 300 && status < 400) {
                    String location = connection.getHeaderField("Location");
                    if (location == null || redirects == 5) {
                        throw new IOException("GitHub indirme yönlendirmesi tamamlanamadı.");
                    }
                    String next = new URL(url, location).toString();
                    if (!AvnPackageSource.isTrustedUrl(next)) {
                        throw new IOException("Aven deposu dışına yönlendirme engellendi.");
                    }
                    currentUrl = next;
                    continue;
                }
                if (status != HttpURLConnection.HTTP_OK) {
                    throw new IOException("GitHub indirmesi HTTP " + status + " döndürdü.");
                }
                if (!AvnPackageSource.isTrustedUrl(connection.getURL().toString())) {
                    throw new IOException("İndirme adresi Aven GitHub deposunda değil.");
                }
                long length = connection.getContentLengthLong();
                if (length > MAX_BUNDLE_BYTES) {
                    throw new IOException(".avn paketi 64 MiB indirme sınırını aşıyor.");
                }
                report(listener, "GitHub'dan .avn indiriliyor...");
                copyBounded(connection.getInputStream(), destination, length, listener);
                return;
            } finally {
                if (connection != null) {
                    connection.disconnect();
                }
            }
        }
        throw new IOException("Çok fazla GitHub yönlendirmesi.");
    }

    private static void copyBounded(
            InputStream source,
            Path destination,
            long expectedLength,
            StatusListener listener
    ) throws IOException {
        long total = 0;
        long lastUpdate = 0;
        byte[] buffer = new byte[64 * 1024];
        try (InputStream input = new BufferedInputStream(source);
             OutputStream output = new BufferedOutputStream(Files.newOutputStream(destination))) {
            int count;
            while ((count = input.read(buffer)) != -1) {
                total += count;
                if (total > MAX_BUNDLE_BYTES) {
                    throw new IOException(".avn paketi 64 MiB indirme sınırını aşıyor.");
                }
                output.write(buffer, 0, count);
                long now = System.currentTimeMillis();
                if (now - lastUpdate >= 700) {
                    long downloadedKiB = total / 1024;
                    String progress = expectedLength > 0
                            ? "İndiriliyor: " + downloadedKiB + " / "
                            + (expectedLength / 1024) + " KiB"
                            : "İndirildi: " + downloadedKiB + " KiB";
                    report(listener, progress);
                    lastUpdate = now;
                }
            }
        }
        if (expectedLength > 0 && total != expectedLength) {
            throw new IOException("İndirilen .avn boyutu beklenen değerle eşleşmiyor.");
        }
        report(listener, "İndirme tamamlandı: " + (total / 1024) + " KiB.");
    }

    private static String installArchive(
            Path archivePath,
            Path filesDirectory,
            StatusListener listener
    ) throws IOException {
        if (Files.size(archivePath) > MAX_BUNDLE_BYTES) {
            throw new IOException(".avn paketi 64 MiB sınırını aşıyor.");
        }
        Path root = filesDirectory.resolve("aven-core");
        Files.createDirectories(root);
        if (Files.isSymbolicLink(root)) {
            throw new IOException("Aven Link Core dizini sembolik bağ olamaz.");
        }
        Path current = root.resolve("current");
        Path staging = root.resolve(".stage-" + UUID.randomUUID());
        Path backup = null;
        boolean priorMoved = false;
        try {
            String version;
            try (ZipFile zip = new ZipFile(archivePath.toFile())) {
                PackageManifest manifest = readManifest(zip);
                version = manifest.version;
                validateArchiveEntries(zip, manifest);
                Files.createDirectory(staging);
                extractVerified(zip, manifest, staging, listener);
                Files.write(staging.resolve(".aven-version"),
                        version.getBytes(java.nio.charset.StandardCharsets.UTF_8));
            }

            Path backups = root.resolve("backups");
            Files.createDirectories(backups);
            if (Files.exists(current)) {
                if (Files.isSymbolicLink(current) || !Files.isDirectory(current)) {
                    throw new IOException("Mevcut Core kurulum yolu güvenli değil.");
                }
                backup = backups.resolve("core-" + System.currentTimeMillis());
                move(current, backup);
                priorMoved = true;
            }
            try {
                move(staging, current);
            } catch (IOException error) {
                if (priorMoved && !Files.exists(current)) {
                    move(backup, current);
                    priorMoved = false;
                }
                throw error;
            }
            report(listener, "Aven Core " + version + " paketi kuruldu.");
            String result = "Aven Core " + version + " dosyaları Aven'in özel alanına kuruldu."
                    + "\nCore, Aven uygulamasının içindeki çalışma ortamında başlatılır; "
                    + "Termux kurulumu veya terminal komutu gerekmez."
                    + "\nKurulum konumu: " + current;
            if (backup != null) {
                result += "\nÖnceki Core yedeği: " + backup;
            }
            return result;
        } finally {
            deleteTree(staging);
            if (priorMoved && backup != null && !Files.exists(current)) {
                move(backup, current);
            }
        }
    }

    private static PackageManifest readManifest(ZipFile zip) throws IOException {
        ZipEntry entry = zip.getEntry("manifest.json");
        if (entry == null || entry.isDirectory() || entry.getSize() > MAX_MANIFEST_BYTES) {
            throw new IOException(".avn manifesti eksik veya 1 MiB'dan büyük.");
        }
        try (InputStream input = zip.getInputStream(entry)) {
            byte[] bytes = readBounded(input, MAX_MANIFEST_BYTES);
            JSONObject json = new JSONObject(new String(bytes,
                    java.nio.charset.StandardCharsets.UTF_8));
            Object schema = json.get("schema");
            Object kind = json.get("kind");
            Object version = json.get("version");
            if (!(schema instanceof Number) || ((Number) schema).intValue() != 1
                    || !"aven-core-recovery".equals(kind)
                    || !(version instanceof String) || ((String) version).trim().isEmpty()
                    || ((String) version).length() > 100) {
                throw new IOException("Desteklenmeyen Aven .avn paket biçimi.");
            }
            JSONArray rows = json.getJSONArray("files");
            if (rows.length() == 0 || rows.length() > MAX_FILE_COUNT) {
                throw new IOException(".avn dosya listesi geçersiz.");
            }
            Map<String, FileRecord> files = new HashMap<>();
            long total = 0;
            for (int index = 0; index < rows.length(); index++) {
                JSONObject row = rows.getJSONObject(index);
                Object pathValue = row.get("path");
                Object sizeValue = row.get("size");
                Object hashValue = row.get("sha256");
                if (!(pathValue instanceof String) || !isSafePayloadPath((String) pathValue)
                        || !(sizeValue instanceof Number) || !(hashValue instanceof String)) {
                    throw new IOException(".avn dosya kaydı geçersiz.");
                }
                long size = ((Number) sizeValue).longValue();
                String hash = ((String) hashValue).toLowerCase(Locale.ROOT);
                if (size < 0 || size > MAX_FILE_BYTES || !hash.matches("[0-9a-f]{64}")
                        || files.containsKey((String) pathValue)) {
                    throw new IOException(".avn boyut veya SHA-256 kaydı geçersiz.");
                }
                total += size;
                if (total > MAX_BUNDLE_BYTES) {
                    throw new IOException(".avn toplam açılmış boyutu sınırı aşıyor.");
                }
                files.put((String) pathValue, new FileRecord(size, hash));
            }
            if (!files.keySet().containsAll(REQUIRED_FILES)) {
                throw new IOException(".avn paketi gerekli Aven Core dosyalarını içermiyor.");
            }
            return new PackageManifest((String) version, files);
        } catch (JSONException error) {
            throw new IOException(".avn manifesti okunamadı.", error);
        }
    }

    private static void validateArchiveEntries(ZipFile zip, PackageManifest manifest)
            throws IOException {
        Enumeration<? extends ZipEntry> entries = zip.entries();
        Set<String> names = new HashSet<>();
        Set<String> payload = new HashSet<>();
        int count = 0;
        while (entries.hasMoreElements()) {
            ZipEntry entry = entries.nextElement();
            count++;
            if (count > MAX_FILE_COUNT + 1 || !names.add(entry.getName())) {
                throw new IOException(".avn arşivinde fazla veya tekrarlı dosya var.");
            }
            if (entry.getName().equals("manifest.json")) {
                continue;
            }
            if (entry.isDirectory() || !entry.getName().startsWith("payload/")) {
                throw new IOException(".avn içinde izin verilmeyen arşiv girdisi var.");
            }
            String relative = entry.getName().substring("payload/".length());
            FileRecord record = manifest.files.get(relative);
            if (!isSafePayloadPath(relative) || record == null
                    || entry.getSize() < 0 || entry.getSize() > MAX_FILE_BYTES
                    || entry.getSize() != record.size || !payload.add(relative)) {
                throw new IOException(".avn arşiv girdisi manifestle eşleşmiyor.");
            }
        }
        if (count != manifest.files.size() + 1 || !payload.equals(manifest.files.keySet())) {
            throw new IOException(".avn içerik listesi manifestle eşleşmiyor.");
        }
    }

    private static void extractVerified(
            ZipFile zip,
            PackageManifest manifest,
            Path staging,
            StatusListener listener
    ) throws IOException {
        long completed = 0;
        byte[] buffer = new byte[32 * 1024];
        for (Map.Entry<String, FileRecord> file : manifest.files.entrySet()) {
            String relative = file.getKey();
            FileRecord record = file.getValue();
            ZipEntry entry = zip.getEntry("payload/" + relative);
            Path destination = staging.resolve(relative).normalize();
            if (!destination.startsWith(staging)) {
                throw new IOException("Güvenli olmayan .avn dosya yolu.");
            }
            Files.createDirectories(destination.getParent());
            MessageDigest digest = sha256();
            long size = 0;
            try (InputStream input = new BufferedInputStream(zip.getInputStream(entry));
                 OutputStream output = new BufferedOutputStream(Files.newOutputStream(destination))) {
                int read;
                while ((read = input.read(buffer)) != -1) {
                    size += read;
                    if (size > record.size || size > MAX_FILE_BYTES) {
                        throw new IOException(".avn dosyası manifest boyutunu aşıyor: " + relative);
                    }
                    digest.update(buffer, 0, read);
                    output.write(buffer, 0, read);
                }
            }
            if (size != record.size || !toHex(digest.digest()).equals(record.sha256)) {
                throw new IOException(".avn SHA-256 doğrulaması başarısız: " + relative);
            }
            completed++;
            report(listener, "Paket dosyaları doğrulanıyor: " + completed
                    + " / " + manifest.files.size());
        }
    }

    private static byte[] readBounded(InputStream input, int limit) throws IOException {
        ByteArrayOutputStream output = new ByteArrayOutputStream();
        byte[] buffer = new byte[8192];
        int read;
        while ((read = input.read(buffer)) != -1) {
            if (output.size() + read > limit) {
                throw new IOException(".avn manifesti boyut sınırını aşıyor.");
            }
            output.write(buffer, 0, read);
        }
        return output.toByteArray();
    }

    private static MessageDigest sha256() throws IOException {
        try {
            return MessageDigest.getInstance("SHA-256");
        } catch (NoSuchAlgorithmException error) {
            throw new IOException("SHA-256 bu Android sürümünde kullanılamıyor.", error);
        }
    }

    private static String toHex(byte[] bytes) {
        StringBuilder result = new StringBuilder(bytes.length * 2);
        for (byte value : bytes) {
            result.append(String.format(Locale.ROOT, "%02x", value & 0xff));
        }
        return result.toString();
    }

    private static void move(Path source, Path destination) throws IOException {
        try {
            Files.move(source, destination, StandardCopyOption.ATOMIC_MOVE);
        } catch (AtomicMoveNotSupportedException error) {
            Files.move(source, destination);
        }
    }

    private static void deleteTree(Path root) throws IOException {
        if (root == null || !Files.exists(root)) {
            return;
        }
        List<Path> paths = new ArrayList<>();
        try (java.util.stream.Stream<Path> stream = Files.walk(root)) {
            stream.forEach(paths::add);
        }
        paths.sort(Collections.reverseOrder());
        for (Path path : paths) {
            Files.deleteIfExists(path);
        }
    }

    private static void report(StatusListener listener, String message) {
        if (listener != null) {
            listener.onStatus(message);
        }
    }

    private static final class PackageManifest {
        final String version;
        final Map<String, FileRecord> files;

        PackageManifest(String version, Map<String, FileRecord> files) {
            this.version = version;
            this.files = files;
        }
    }

    private static final class FileRecord {
        final long size;
        final String sha256;

        FileRecord(long size, String sha256) {
            this.size = size;
            this.sha256 = sha256;
        }
    }
}
