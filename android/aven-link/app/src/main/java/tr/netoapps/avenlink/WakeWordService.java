package tr.netoapps.avenlink;

import android.Manifest;
import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.app.Service;
import android.content.Context;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.content.pm.ServiceInfo;
import android.graphics.PixelFormat;
import android.os.Build;
import android.os.Handler;
import android.os.IBinder;
import android.os.Looper;
import android.provider.Settings;
import android.speech.RecognitionListener;
import android.speech.RecognizerIntent;
import android.speech.SpeechRecognizer;
import android.view.Gravity;
import android.view.WindowManager;
import android.widget.ImageView;

import java.util.ArrayList;

public final class WakeWordService extends Service {
    public static final String EXTRA_WAKEWORD_DETECTED = "aven.wakeword.detected";
    public static final String EXTRA_WAKEWORD_COMMAND = "aven.wakeword.command";

    private static final String PREFS = "aven_link_settings";
    private static final String PREF_ENABLED = "hey_aven_enabled";
    private static final String PREF_RUNNING = "hey_aven_running";
    private static final String CHANNEL_ID = "aven_hey_aven";
    private static final int NOTIFICATION_ID = 6201;
    private static final String ACTION_PAUSE = "tr.netoapps.avenlink.action.PAUSE_WAKE_LISTENING";
    private static final String ACTION_RESUME = "tr.netoapps.avenlink.action.RESUME_WAKE_LISTENING";
    private static final String ACTION_STOP = "tr.netoapps.avenlink.action.STOP_WAKE_LISTENING";

    private final Handler mainHandler = new Handler(Looper.getMainLooper());
    private SpeechRecognizer recognizer;
    private WindowManager windowManager;
    private ImageView floatingButton;
    private boolean paused;
    private boolean listening;
    private boolean stopping;

    public static boolean isRunning(Context context) {
        return context.getApplicationContext()
                .getSharedPreferences(PREFS, MODE_PRIVATE).getBoolean(PREF_RUNNING, false);
    }

    public static boolean start(Context context) {
        Intent intent = new Intent(context, WakeWordService.class);
        try {
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
                context.startForegroundService(intent);
            } else {
                context.startService(intent);
            }
            return true;
        } catch (IllegalStateException | SecurityException exception) {
            return false;
        }
    }

    public static void pause(Context context) {
        context.startService(new Intent(context, WakeWordService.class).setAction(ACTION_PAUSE));
    }

    public static void resume(Context context) {
        context.startService(new Intent(context, WakeWordService.class).setAction(ACTION_RESUME));
    }

    public static void stop(Context context) {
        Intent intent = new Intent(context, WakeWordService.class).setAction(ACTION_STOP);
        try {
            context.startService(intent);
        } catch (IllegalStateException ignored) {
            context.stopService(new Intent(context, WakeWordService.class));
        }
    }

    @Override
    public void onCreate() {
        super.onCreate();
        createNotificationChannel();
        try {
            Notification notification = notification("Hey Aven dinlemeye hazırlanıyor");
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q) {
                startForeground(
                        NOTIFICATION_ID,
                        notification,
                        ServiceInfo.FOREGROUND_SERVICE_TYPE_MICROPHONE
                );
            } else {
                startForeground(NOTIFICATION_ID, notification);
            }
        } catch (IllegalStateException | SecurityException exception) {
            stopSelf();
            return;
        }
        getSharedPreferences(PREFS, MODE_PRIVATE).edit().putBoolean(PREF_RUNNING, true).apply();
        windowManager = getSystemService(WindowManager.class);
        if (!showFloatingButton()) {
            updateNotification("Yüzen düğme izni kapalı; dinleme durdu");
            stopSelf();
            return;
        }
        startListening();
    }

    @Override
    public int onStartCommand(Intent intent, int flags, int startId) {
        String action = intent == null ? null : intent.getAction();
        if (ACTION_STOP.equals(action)) {
            getSharedPreferences(PREFS, MODE_PRIVATE).edit().putBoolean(PREF_ENABLED, false).apply();
            stopSelf();
        } else if (ACTION_PAUSE.equals(action)) {
            paused = true;
            stopListening();
            updateNotification("Aven hızlı sohbeti açık");
        } else if (ACTION_RESUME.equals(action)) {
            paused = false;
            startListening();
        } else if (Build.VERSION.SDK_INT < Build.VERSION_CODES.S) {
            updateNotification("Yerel Hey Aven algılaması Android 12+ gerektiriyor");
            stopSelf();
        }
        return START_NOT_STICKY;
    }

    private boolean showFloatingButton() {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.M && !Settings.canDrawOverlays(this)) {
            return false;
        }
        if (windowManager == null || floatingButton != null) {
            return floatingButton != null;
        }
        floatingButton = new ImageView(this);
        floatingButton.setImageResource(R.drawable.ic_mic);
        floatingButton.setScaleType(ImageView.ScaleType.FIT_CENTER);
        floatingButton.setPadding(dp(11), dp(11), dp(11), dp(11));
        floatingButton.setBackgroundResource(R.drawable.hey_aven_bubble);
        floatingButton.setContentDescription("Aven hızlı sohbetini aç");
        floatingButton.setOnClickListener(view -> openAssistant(""));
        int windowType = Build.VERSION.SDK_INT >= Build.VERSION_CODES.O
                ? WindowManager.LayoutParams.TYPE_APPLICATION_OVERLAY
                : WindowManager.LayoutParams.TYPE_PHONE;
        WindowManager.LayoutParams params = new WindowManager.LayoutParams(
                dp(56), dp(56), windowType,
                WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE
                        | WindowManager.LayoutParams.FLAG_LAYOUT_IN_SCREEN,
                PixelFormat.TRANSLUCENT
        );
        params.gravity = Gravity.END | Gravity.CENTER_VERTICAL;
        params.x = dp(12);
        try {
            windowManager.addView(floatingButton, params);
            return true;
        } catch (RuntimeException exception) {
            floatingButton = null;
            return false;
        }
    }

    private void startListening() {
        if (paused || stopping || listening) {
            return;
        }
        if (Build.VERSION.SDK_INT < Build.VERSION_CODES.S
                || !SpeechRecognizer.isOnDeviceRecognitionAvailable(this)) {
            updateNotification("Bu cihazda yerel ses tanıma modeli bulunamadı");
            stopSelf();
            return;
        }
        if (checkSelfPermission(Manifest.permission.RECORD_AUDIO)
                != PackageManager.PERMISSION_GRANTED) {
            updateNotification("Mikrofon izni kapalı; dinleme durdu");
            stopSelf();
            return;
        }
        try {
            if (recognizer != null) {
                recognizer.destroy();
            }
            recognizer = SpeechRecognizer.createOnDeviceSpeechRecognizer(this);
            recognizer.setRecognitionListener(new RecognitionListener() {
                @Override public void onReadyForSpeech(android.os.Bundle params) {
                    listening = true;
                    updateNotification("Hey Aven dinliyor · cihaz içi tanıma");
                }
                @Override public void onBeginningOfSpeech() { }
                @Override public void onRmsChanged(float rmsdB) { }
                @Override public void onBufferReceived(byte[] buffer) { }
                @Override public void onEndOfSpeech() { }
                @Override public void onError(int error) {
                    listening = false;
                    scheduleRestart();
                }
                @Override public void onResults(android.os.Bundle results) {
                    listening = false;
                    ArrayList<String> matches = results == null ? null
                            : results.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION);
                    String spoken = matches == null || matches.isEmpty() ? "" : matches.get(0);
                    String command = WakePhrase.commandAfterWakePhrase(spoken);
                    if (command == null) {
                        scheduleRestart();
                    } else {
                        openAssistant(command);
                    }
                }
                @Override public void onPartialResults(android.os.Bundle partialResults) { }
                @Override public void onEvent(int eventType, android.os.Bundle params) { }
            });
            Intent request = new Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH);
            request.putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL,
                    RecognizerIntent.LANGUAGE_MODEL_FREE_FORM);
            request.putExtra(RecognizerIntent.EXTRA_LANGUAGE, "tr-TR");
            request.putExtra(RecognizerIntent.EXTRA_LANGUAGE_PREFERENCE, "tr-TR");
            request.putExtra(RecognizerIntent.EXTRA_MAX_RESULTS, 1);
            request.putExtra(RecognizerIntent.EXTRA_PARTIAL_RESULTS, false);
            request.putExtra(RecognizerIntent.EXTRA_PREFER_OFFLINE, true);
        request.putExtra(RecognizerIntent.EXTRA_SPEECH_INPUT_COMPLETE_SILENCE_LENGTH_MILLIS, 8_000L);
        request.putExtra(
                RecognizerIntent.EXTRA_SPEECH_INPUT_POSSIBLY_COMPLETE_SILENCE_LENGTH_MILLIS,
                6_000L
        );
            recognizer.startListening(request);
        } catch (RuntimeException exception) {
            listening = false;
            updateNotification("Yerel dinleme başlatılamadı; Ayarlar'dan yeniden dene");
            scheduleRestart();
        }
    }

    private void scheduleRestart() {
        if (paused || stopping) {
            return;
        }
        updateNotification("Hey Aven dinlemeye hazır");
        mainHandler.postDelayed(() -> {
            stopListening();
            startListening();
        }, 1_200L);
    }

    private void openAssistant(String command) {
        paused = true;
        stopListening();
        Intent intent = new Intent(this, AvenAssistActivity.class)
                .setAction(Intent.ACTION_ASSIST)
                .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_SINGLE_TOP)
                .putExtra(EXTRA_WAKEWORD_DETECTED, true)
                .putExtra(EXTRA_WAKEWORD_COMMAND, command);
        try {
            startActivity(intent);
            updateNotification("Aven hızlı sohbeti açık");
        } catch (RuntimeException exception) {
            paused = false;
            updateNotification("Panel açılamadı; yüzen Aven düğmesine dokun");
            startListening();
        }
    }

    private void stopListening() {
        mainHandler.removeCallbacksAndMessages(null);
        listening = false;
        if (recognizer != null) {
            recognizer.cancel();
            recognizer.destroy();
            recognizer = null;
        }
    }

    private void createNotificationChannel() {
        if (Build.VERSION.SDK_INT < Build.VERSION_CODES.O) {
            return;
        }
        NotificationChannel channel = new NotificationChannel(
                CHANNEL_ID, "Hey Aven", NotificationManager.IMPORTANCE_LOW
        );
        channel.setDescription("Kullanıcı açıkken yerel uyandırma sözü dinlemesi");
        NotificationManager manager = getSystemService(NotificationManager.class);
        if (manager != null) {
            manager.createNotificationChannel(channel);
        }
    }

    private Notification notification(String text) {
        Intent open = new Intent(this, MainActivity.class);
        PendingIntent content = PendingIntent.getActivity(
                this, 6201, open, PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE
        );
        Intent stop = new Intent(this, WakeWordService.class).setAction(ACTION_STOP);
        PendingIntent stopAction = PendingIntent.getService(
                this, 6202, stop, PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE
        );
        Notification.Builder builder = Build.VERSION.SDK_INT >= Build.VERSION_CODES.O
                ? new Notification.Builder(this, CHANNEL_ID) : new Notification.Builder(this);
        return builder.setSmallIcon(R.drawable.ic_mic)
                .setContentTitle("Hey Aven açık")
                .setContentText(text)
                .setContentIntent(content)
                .setOngoing(true)
                .addAction(new Notification.Action.Builder(
                        android.R.drawable.ic_media_pause, "Dinlemeyi durdur", stopAction
                ).build())
                .build();
    }

    private void updateNotification(String text) {
        NotificationManager manager = getSystemService(NotificationManager.class);
        if (manager != null) {
            manager.notify(NOTIFICATION_ID, notification(text));
        }
    }

    private int dp(int value) {
        return Math.round(value * getResources().getDisplayMetrics().density);
    }

    @Override
    public void onDestroy() {
        stopping = true;
        stopListening();
        if (floatingButton != null && windowManager != null) {
            try {
                windowManager.removeView(floatingButton);
            } catch (RuntimeException ignored) {
                // The window may already have been removed by the system.
            }
            floatingButton = null;
        }
        getSharedPreferences(PREFS, MODE_PRIVATE).edit().putBoolean(PREF_RUNNING, false).apply();
        super.onDestroy();
    }

    @Override
    public IBinder onBind(Intent intent) {
        return null;
    }
}
