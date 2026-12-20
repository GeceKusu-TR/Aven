package tr.netoapps.avenlink;

import android.Manifest;
import android.content.ContentUris;
import android.content.Context;
import android.content.pm.PackageManager;
import android.media.MediaPlayer;
import android.net.Uri;
import android.os.Build;
import android.provider.MediaStore;

import org.json.JSONArray;
import org.json.JSONObject;

import android.database.Cursor;

import java.util.ArrayList;
import java.util.List;
import java.util.Locale;

public final class MediaLibrary {
    public static final class Track {
        public final String id;
        public final String title;
        public final String artist;
        public final long durationMs;
        public final Uri uri;

        private Track(String id, String title, String artist, long durationMs, Uri uri) {
            this.id = id;
            this.title = title;
            this.artist = artist;
            this.durationMs = durationMs;
            this.uri = uri;
        }
    }

    private final Context context;
    private MediaPlayer player;
    private Track current;
    private String state = "stopped";

    public MediaLibrary(Context context) {
        this.context = context.getApplicationContext();
    }

    public boolean hasPermission() {
        String permission = Build.VERSION.SDK_INT >= 33
                ? Manifest.permission.READ_MEDIA_AUDIO
                : Manifest.permission.READ_EXTERNAL_STORAGE;
        return context.checkSelfPermission(permission) == PackageManager.PERMISSION_GRANTED;
    }

    public synchronized List<Track> tracks() {
        List<Track> result = new ArrayList<>();
        if (!hasPermission()) {
            return result;
        }
        String[] projection = {
                MediaStore.Audio.Media._ID,
                MediaStore.Audio.Media.TITLE,
                MediaStore.Audio.Media.ARTIST,
                MediaStore.Audio.Media.DURATION,
        };
        String selection = MediaStore.Audio.Media.IS_MUSIC + " != 0";
        try (Cursor cursor = context.getContentResolver().query(
                MediaStore.Audio.Media.EXTERNAL_CONTENT_URI,
                projection,
                selection,
                null,
                MediaStore.Audio.Media.TITLE + " COLLATE NOCASE ASC")) {
            if (cursor == null) {
                return result;
            }
            int idColumn = cursor.getColumnIndexOrThrow(MediaStore.Audio.Media._ID);
            int titleColumn = cursor.getColumnIndexOrThrow(MediaStore.Audio.Media.TITLE);
            int artistColumn = cursor.getColumnIndexOrThrow(MediaStore.Audio.Media.ARTIST);
            int durationColumn = cursor.getColumnIndexOrThrow(MediaStore.Audio.Media.DURATION);
            while (cursor.moveToNext()) {
                String id = cursor.getString(idColumn);
                Uri uri = ContentUris.withAppendedId(
                        MediaStore.Audio.Media.EXTERNAL_CONTENT_URI,
                        Long.parseLong(id)
                );
                result.add(new Track(
                        id,
                        cursor.getString(titleColumn),
                        cursor.getString(artistColumn),
                        cursor.getLong(durationColumn),
                        uri
                ));
                if (result.size() >= 100) {
                    break;
                }
            }
        }
        return result;
    }

    public synchronized JSONArray listJson() throws Exception {
        JSONArray result = new JSONArray();
        for (Track track : tracks()) {
            JSONObject item = new JSONObject();
            item.put("id", track.id);
            item.put("title", track.title);
            item.put("artist", track.artist);
            item.put("duration_ms", track.durationMs);
            result.put(item);
        }
        return result;
    }

    public synchronized boolean play(String idOrIndex) {
        List<Track> available = tracks();
        Track selected = findTrack(available, idOrIndex);
        if (selected == null) {
            return false;
        }
        releasePlayer();
        player = MediaPlayer.create(context, selected.uri);
        if (player == null) {
            return false;
        }
        current = selected;
        state = "playing";
        player.setOnCompletionListener(completed -> state = "stopped");
        player.start();
        return true;
    }

    public synchronized boolean playMatching(String query) {
        if (query == null || query.trim().isEmpty()) {
            return false;
        }
        String normalizedQuery = normalize(query);
        try {
            int index = Integer.parseInt(normalizedQuery) - 1;
            List<Track> available = tracks();
            return index >= 0 && index < available.size() && play(available.get(index).id);
        } catch (NumberFormatException ignored) {
            // Non-numeric input is matched against track names below.
        }
        for (Track track : tracks()) {
            String title = normalize(track.title);
            String artist = normalize(track.artist);
            if (title.equals(normalizedQuery) || title.contains(normalizedQuery)
                    || (!artist.isEmpty() && (artist.equals(normalizedQuery)
                    || artist.contains(normalizedQuery)))) {
                return play(track.id);
            }
        }
        return false;
    }

    public synchronized String currentTitle() {
        return current == null ? "" : current.title;
    }

    private static String normalize(String value) {
        return value == null ? "" : value.toLowerCase(new Locale("tr", "TR")).trim()
                .replace('ı', 'i').replace('ş', 's').replace('ğ', 'g')
                .replace('ü', 'u').replace('ö', 'o').replace('ç', 'c');
    }

    public synchronized boolean pause() {
        if (player == null || !player.isPlaying()) {
            return false;
        }
        player.pause();
        state = "paused";
        return true;
    }

    public synchronized boolean resume() {
        if (player == null || !"paused".equals(state)) {
            return false;
        }
        player.start();
        state = "playing";
        return true;
    }

    public synchronized boolean stop() {
        if (player == null || "stopped".equals(state)) {
            return false;
        }
        player.stop();
        state = "stopped";
        return true;
    }

    public synchronized boolean next() {
        return move(1);
    }

    public synchronized boolean previous() {
        return move(-1);
    }

    private boolean move(int offset) {
        List<Track> available = tracks();
        if (current == null || available.isEmpty()) {
            return false;
        }
        int index = 0;
        for (int i = 0; i < available.size(); i++) {
            if (available.get(i).id.equals(current.id)) {
                index = i;
                break;
            }
        }
        int nextIndex = index + offset;
        if (nextIndex < 0 || nextIndex >= available.size()) {
            return false;
        }
        return play(available.get(nextIndex).id);
    }

    private static Track findTrack(List<Track> available, String idOrIndex) {
        if (idOrIndex == null) {
            return null;
        }
        String value = idOrIndex.trim();
        if (value.length() == 0) {
            return null;
        }
        try {
            int index = Integer.parseInt(value) - 1;
            if (index >= 0 && index < available.size()) {
                return available.get(index);
            }
        } catch (NumberFormatException ignored) {
            // Treat non-numeric input as a MediaStore id.
        }
        for (Track track : available) {
            if (track.id.equals(value)) {
                return track;
            }
        }
        return null;
    }

    public synchronized JSONObject snapshot() throws Exception {
        JSONObject result = new JSONObject();
        result.put("state", state);
        if (current != null) {
            result.put("title", current.title);
            result.put("artist", current.artist);
            result.put("duration_ms", current.durationMs);
            result.put("position_ms", player == null || "stopped".equals(state)
                    ? 0 : player.getCurrentPosition());
        }
        return result;
    }

    public synchronized void release() {
        releasePlayer();
    }

    private void releasePlayer() {
        if (player != null) {
            player.reset();
            player.release();
            player = null;
        }
    }
}
