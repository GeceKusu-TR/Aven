package tr.netoapps.avenlink;

import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.app.Service;
import android.content.Context;
import android.content.Intent;
import android.os.Build;
import android.os.IBinder;
import android.util.Log;

import org.json.JSONArray;
import org.json.JSONObject;

import java.util.UUID;
import java.util.concurrent.Executors;
import java.util.concurrent.ScheduledExecutorService;
import java.util.concurrent.TimeUnit;

public final class LinkService extends Service {
    private static final String PREFS = "aven_link";
    private static final String KEY_URL = "core_url";
    private static final String KEY_TOKEN = "core_token";
    private static final String KEY_NAME = "device_name";
    private static final String KEY_DEVICE_ID = "device_id";
    private static final String CHANNEL_ID = "aven_link_connection";
    private static final int NOTIFICATION_ID = 6100;

    private ScheduledExecutorService executor;
    private MediaLibrary media;
    private boolean foregroundStarted;

    public static boolean start(Context context, String url, String token, String name) {
        Context app = context.getApplicationContext();
        app.getSharedPreferences(PREFS, MODE_PRIVATE)
                .edit()
                .putString(KEY_URL, url.trim())
                .putString(KEY_TOKEN, token.trim())
                .putString(KEY_NAME, LinkClient.normalizeName(name))
                .apply();
        Intent intent = new Intent(app, LinkService.class);
        try {
            if (Build.VERSION.SDK_INT >= 26) {
                app.startForegroundService(intent);
            } else {
                app.startService(intent);
            }
            return true;
        } catch (IllegalStateException | SecurityException error) {
            Log.w("AvenLink", "Android denied the background connection service", error);
            return false;
        }
    }

    public static void stop(Context context) {
        context.getApplicationContext().stopService(
                new Intent(context.getApplicationContext(), LinkService.class)
        );
    }

    public static String deviceId(Context context) {
        android.content.SharedPreferences preferences =
                context.getApplicationContext().getSharedPreferences(PREFS, MODE_PRIVATE);
        String value = preferences.getString(KEY_DEVICE_ID, "");
        if (value == null || value.trim().length() == 0) {
            value = UUID.randomUUID().toString();
            preferences.edit().putString(KEY_DEVICE_ID, value).apply();
        }
        return value;
    }

    @Override
    public void onCreate() {
        super.onCreate();
        media = new MediaLibrary(this);
        createNotificationChannel();
        try {
            startForeground(NOTIFICATION_ID, notification());
            foregroundStarted = true;
        } catch (IllegalStateException | SecurityException error) {
            Log.w("AvenLink", "Android denied foreground service promotion", error);
            stopSelf();
            return;
        }
        executor = Executors.newSingleThreadScheduledExecutor();
        executor.scheduleWithFixedDelay(this::sync, 0, 10, TimeUnit.SECONDS);
    }

    @Override
    public int onStartCommand(Intent intent, int flags, int startId) {
        return foregroundStarted ? START_STICKY : START_NOT_STICKY;
    }

    private void sync() {
        android.content.SharedPreferences preferences = getSharedPreferences(PREFS, MODE_PRIVATE);
        String url = preferences.getString(KEY_URL, "");
        String token = preferences.getString(KEY_TOKEN, "");
        String name = preferences.getString(KEY_NAME, "Aven Telefon");
        if (url == null || url.trim().length() == 0) {
            return;
        }
        String id = deviceId(this);
        LinkClient client = new LinkClient(url, token);
        try {
            client.register(id, name, new String[]{"battery", "charging", "ram", "media", "messages"});
            JSONObject status = DeviceSnapshot.read(this, media.snapshot());
            status.put("device_id", id);
            client.status(status);
            JSONArray commands = client.commands(id);
            for (int index = 0; index < commands.length(); index++) {
                JSONObject command = commands.getJSONObject(index);
                boolean ok = applyCommand(command.optString("action", ""), command.optString("args", ""));
                client.commandResult(id, command.optString("command_id", ""), ok);
            }
        } catch (Exception ignored) {
            // The next scheduled tick retries after a temporary network failure.
        }
    }

    private boolean applyCommand(String action, String args) {
        if (!LinkClient.isAllowedMediaAction(action)) {
            return false;
        }
        switch (action) {
            case "play":
                return media.play(args);
            case "pause":
                return media.pause();
            case "resume":
                return media.resume();
            case "stop":
                return media.stop();
            case "next":
                return media.next();
            case "previous":
                return media.previous();
            default:
                return false;
        }
    }

    private void createNotificationChannel() {
        if (Build.VERSION.SDK_INT < 26) {
            return;
        }
        NotificationChannel channel = new NotificationChannel(
                CHANNEL_ID,
                getString(R.string.notification_channel),
                NotificationManager.IMPORTANCE_LOW
        );
        NotificationManager manager = getSystemService(NotificationManager.class);
        if (manager != null) {
            manager.createNotificationChannel(channel);
        }
    }

    private Notification notification() {
        Intent launch = new Intent(this, MainActivity.class);
        PendingIntent pendingIntent = PendingIntent.getActivity(
                this,
                0,
                launch,
                PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE
        );
        Notification.Builder builder = Build.VERSION.SDK_INT >= 26
                ? new Notification.Builder(this, CHANNEL_ID)
                : new Notification.Builder(this);
        return builder
                .setContentTitle("Aven Link")
                .setContentText(getString(R.string.notification_text))
                .setSmallIcon(android.R.drawable.stat_sys_data_bluetooth)
                .setContentIntent(pendingIntent)
                .setOngoing(true)
                .build();
    }

    @Override
    public void onDestroy() {
        if (executor != null) {
            executor.shutdownNow();
        }
        if (media != null) {
            media.release();
        }
        super.onDestroy();
    }

    @Override
    public IBinder onBind(Intent intent) {
        return null;
    }
}
