package tr.netoapps.avenlink;

import android.Manifest;
import android.app.Activity;
import android.app.role.RoleManager;
import android.content.Intent;
import android.content.SharedPreferences;
import android.content.pm.PackageManager;
import android.graphics.Color;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.os.Build;
import android.os.Bundle;
import android.speech.RecognitionListener;
import android.speech.RecognizerIntent;
import android.speech.SpeechRecognizer;
import android.text.InputType;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.view.Window;
import android.view.WindowManager;
import android.view.inputmethod.EditorInfo;
import android.widget.EditText;
import android.widget.FrameLayout;
import android.widget.ImageView;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;

import androidx.core.graphics.Insets;
import androidx.core.view.ViewCompat;
import androidx.core.view.WindowCompat;
import androidx.core.view.WindowInsetsCompat;

import org.json.JSONObject;

import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.ArrayList;
import java.util.Locale;
import java.util.concurrent.ThreadLocalRandom;

public final class AvenAssistActivity extends Activity {
    private static final String LINK_PREFS = "aven_link";
    private static final String SETTINGS_PREFS = "aven_link_settings";
    private static final String PREF_HEY_AVEN_ENABLED = "hey_aven_enabled";
    private static final int MICROPHONE_PERMISSION_REQUEST = 301;
    private static final int INK = Color.rgb(239, 245, 240);
    private static final int MUTED = Color.rgb(163, 177, 168);
    private static final int PANEL = Color.rgb(20, 25, 23);
    private static final int ACCENT = Color.rgb(110, 231, 183);
    private static final int ACCENT_INK = Color.rgb(3, 33, 23);

    private final Handler mainHandler = new Handler(Looper.getMainLooper());
    private final ExecutorService executor = Executors.newSingleThreadExecutor();
    private LinearLayout messages;
    private ScrollView conversation;
    private EditText input;
    private TextView status;
    private TextView send;
    private boolean sending;
    private SpeechRecognizer wakeRecognizer;
    private boolean awaitingWakeCommand;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        Window window = getWindow();
        WindowCompat.setDecorFitsSystemWindows(window, false);
        window.setBackgroundDrawableResource(android.R.color.transparent);
        window.setStatusBarColor(Color.TRANSPARENT);
        window.setNavigationBarColor(Color.TRANSPARENT);
        window.addFlags(WindowManager.LayoutParams.FLAG_DIM_BEHIND);
        window.setSoftInputMode(WindowManager.LayoutParams.SOFT_INPUT_ADJUST_RESIZE
                | WindowManager.LayoutParams.SOFT_INPUT_STATE_ALWAYS_HIDDEN);
        FrameLayout backdrop = new FrameLayout(this);
        View panel = buildQuickChat();
        FrameLayout.LayoutParams panelParams = new FrameLayout.LayoutParams(-1, dp(420), Gravity.BOTTOM);
        panelParams.setMargins(dp(10), dp(8), dp(10), dp(8));
        backdrop.addView(panel, panelParams);
        backdrop.setOnClickListener(view -> finish());
        panel.setClickable(true);
        ViewCompat.setOnApplyWindowInsetsListener(backdrop, (view, insets) -> {
            Insets bars = insets.getInsets(WindowInsetsCompat.Type.systemBars());
            Insets keyboard = insets.getInsets(WindowInsetsCompat.Type.ime());
            backdrop.setPadding(bars.left, bars.top, bars.right, Math.max(bars.bottom, keyboard.bottom));
            resizePanel(backdrop, panel);
            return insets;
        });
        backdrop.addOnLayoutChangeListener((view, l, t, r, b, ol, ot, or, ob) -> resizePanel(backdrop, panel));
        setContentView(backdrop);
        ViewCompat.requestApplyInsets(backdrop);
        startAssistantIfEnabled(getIntent());
    }

    @Override
    protected void onNewIntent(Intent intent) {
        super.onNewIntent(intent);
        setIntent(intent);
        startAssistantIfEnabled(intent);
    }

    private void startAssistantIfEnabled(Intent intent) {
        if (Intent.ACTION_ASSIST.equals(intent.getAction())
                && getSharedPreferences(SETTINGS_PREFS, MODE_PRIVATE)
                .getBoolean(PREF_HEY_AVEN_ENABLED, false)) {
            if (WakeWordService.isRunning(this)) {
                WakeWordService.pause(this);
            }
            boolean activatedByWakeWord = intent.getBooleanExtra(
                    WakeWordService.EXTRA_WAKEWORD_DETECTED, false
            );
            awaitingWakeCommand = activatedByWakeWord;
            String spokenCommand = intent.getStringExtra(WakeWordService.EXTRA_WAKEWORD_COMMAND);
            if (spokenCommand != null && !spokenCommand.trim().isEmpty()) {
                mainHandler.postDelayed(() -> {
                    if (!isFinishing() && !isDestroyed()) {
                        input.setText(spokenCommand.trim());
                        sendMessage();
                    }
                }, 450L);
                return;
            }
            mainHandler.postDelayed(this::startWakeListening, 350L);
        }
    }

    private void resizePanel(FrameLayout backdrop, View panel) {
        int available = backdrop.getHeight() - backdrop.getPaddingTop() - backdrop.getPaddingBottom();
        if (available <= 0) {
            return;
        }
        FrameLayout.LayoutParams params = (FrameLayout.LayoutParams) panel.getLayoutParams();
        int height = Math.min(dp(420), Math.max(0, available - dp(16)));
        if (params.height != height) {
            params.height = height;
            panel.setLayoutParams(params);
        }
    }

    private View buildQuickChat() {
        LinearLayout panel = new LinearLayout(this);
        panel.setOrientation(LinearLayout.VERTICAL);
        panel.setPadding(dp(18), dp(14), dp(18), dp(14));
        panel.setBackground(shape(PANEL, 28, Color.rgb(48, 57, 52)));
        panel.setElevation(dp(14));

        View handle = new View(this);
        handle.setBackground(shape(Color.rgb(75, 85, 79), 4, Color.TRANSPARENT));
        LinearLayout.LayoutParams handleParams = new LinearLayout.LayoutParams(dp(34), dp(4));
        handleParams.gravity = Gravity.CENTER_HORIZONTAL;
        handleParams.bottomMargin = dp(12);
        panel.addView(handle, handleParams);

        LinearLayout header = new LinearLayout(this);
        header.setGravity(Gravity.CENTER_VERTICAL);
        ImageView brand = new ImageView(this);
        brand.setImageResource(R.drawable.aven_mark);
        brand.setScaleType(ImageView.ScaleType.FIT_CENTER);
        brand.setContentDescription("Aven logosu");
        header.addView(brand, new LinearLayout.LayoutParams(dp(64), dp(70)));
        status = label("Hızlı sohbet", 12, MUTED, false);
        header.addView(status, wrap());
        TextView close = label("×", 28, INK, false);
        close.setGravity(Gravity.CENTER);
        close.setContentDescription("Sohbeti kapat");
        LinearLayout.LayoutParams closeParams = new LinearLayout.LayoutParams(dp(42), dp(42));
        closeParams.leftMargin = dp(8);
        header.addView(close, closeParams);
        close.setOnClickListener(view -> finish());
        panel.addView(header, fullWidth());

        conversation = new ScrollView(this);
        conversation.setFillViewport(false);
        conversation.setVerticalScrollBarEnabled(false);
        messages = new LinearLayout(this);
        messages.setOrientation(LinearLayout.VERTICAL);
        messages.setPadding(dp(2), dp(4), dp(2), dp(8));
        conversation.addView(messages, new ScrollView.LayoutParams(-1, -2));
        panel.addView(conversation, new LinearLayout.LayoutParams(-1, 0, 1f));
        appendOpeningGreeting();

        LinearLayout composer = new LinearLayout(this);
        composer.setGravity(Gravity.BOTTOM);
        composer.setPadding(0, dp(12), 0, 0);
        input = new EditText(this);
        input.setTextColor(INK);
        input.setHintTextColor(MUTED);
        input.setHint("Aven'e yaz...");
        input.setTextSize(16);
        input.setMaxLines(4);
        input.setPadding(dp(14), dp(11), dp(14), dp(11));
        input.setInputType(InputType.TYPE_CLASS_TEXT | InputType.TYPE_TEXT_FLAG_CAP_SENTENCES
                | InputType.TYPE_TEXT_FLAG_MULTI_LINE);
        input.setImeOptions(EditorInfo.IME_ACTION_SEND);
        input.setBackground(shape(Color.rgb(11, 15, 13), 17, Color.rgb(48, 57, 52)));
        composer.addView(input, new LinearLayout.LayoutParams(0, dp(54), 1f));

        send = label("Gönder", 14, ACCENT_INK, true);
        send.setGravity(Gravity.CENTER);
        send.setPadding(dp(14), 0, dp(14), 0);
        send.setBackground(shape(ACCENT, 16, ACCENT));
        LinearLayout.LayoutParams sendParams = new LinearLayout.LayoutParams(-2, dp(54));
        sendParams.leftMargin = dp(9);
        composer.addView(send, sendParams);
        panel.addView(composer, fullWidth());
        send.setOnClickListener(view -> sendMessage());
        input.setOnEditorActionListener((view, actionId, event) -> {
            if (actionId == EditorInfo.IME_ACTION_SEND) {
                sendMessage();
                return true;
            }
            return false;
        });
        return panel;
    }

    private void sendMessage() {
        if (sending) {
            return;
        }
        String text = QuickChatMessage.normalize(input.getText().toString());
        if (text == null) {
            status.setText("Önce bir mesaj yaz.");
            return;
        }
        input.setText("");
        sending = true;
        send.setEnabled(false);
        appendBubble(text, true);
        status.setText("Aven yanıtlıyor...");
        scrollToBottom();
        SharedPreferences preferences = getSharedPreferences(LINK_PREFS, MODE_PRIVATE);
        String url = preferences.getString("core_url", "");
        String token = preferences.getString("core_token", "");
        executor.execute(() -> {
            String speaker = "Aven";
            String reply;
            try {
                if (url == null || url.trim().isEmpty()) {
                    throw new IllegalStateException("Aven Core bağlantısı Aven Link ayarlarında yapılmalı.");
                }
                JSONObject response = new LinkClient(url, token).message(
                        LinkService.deviceId(this), text
                );
                speaker = response.optString("assistant_name", "Aven");
                reply = response.optString("reply", "Yanıt alınamadı.");
            } catch (Exception error) {
                reply = error instanceof IllegalStateException
                        ? error.getMessage()
                        : "Aven Core'a ulaşılamadı. Bağlantıyı ve aven serve durumunu kontrol et.";
            }
            String finalSpeaker = speaker;
            String finalReply = reply;
            mainHandler.post(() -> {
                if (isFinishing() || isDestroyed()) {
                    return;
                }
                appendBubble(finalSpeaker + "\n" + finalReply, false);
                status.setText("Hızlı sohbet");
                sending = false;
                send.setEnabled(true);
                scrollToBottom();
            });
        });
    }

    private void startWakeListening() {
        if (isFinishing() || isDestroyed() || !isDefaultAssistant()) {
            status.setText("‘Hey Aven’ için Aven varsayılan asistan olmalı.");
            return;
        }
        if (checkSelfPermission(Manifest.permission.RECORD_AUDIO)
                != PackageManager.PERMISSION_GRANTED) {
            status.setText("Mikrofon izni isteniyor...");
            requestPermissions(
                    new String[]{Manifest.permission.RECORD_AUDIO},
                    MICROPHONE_PERMISSION_REQUEST
            );
            return;
        }
        if (!SpeechRecognizer.isRecognitionAvailable(this)) {
            status.setText("Bu cihazda ses tanıma kullanılamıyor.");
            return;
        }
        try {
            if (wakeRecognizer != null) {
                wakeRecognizer.destroy();
            }
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.S
                    && SpeechRecognizer.isOnDeviceRecognitionAvailable(this)) {
                wakeRecognizer = SpeechRecognizer.createOnDeviceSpeechRecognizer(this);
            } else {
                wakeRecognizer = SpeechRecognizer.createSpeechRecognizer(this);
            }
        } catch (RuntimeException exception) {
            wakeRecognizer = null;
            status.setText("Ses tanıma başlatılamadı. İstersen komutunu yazabilirsin.");
            return;
        }
        wakeRecognizer.setRecognitionListener(new RecognitionListener() {
            @Override
            public void onReadyForSpeech(Bundle params) {
                status.setText(awaitingWakeCommand
                        ? "Komutunu söyle..." : "‘Hey Aven’ deyip isteğini söyle...");
            }

            @Override public void onBeginningOfSpeech() { }
            @Override public void onRmsChanged(float rmsdB) { }
            @Override public void onBufferReceived(byte[] buffer) { }

            @Override
            public void onEndOfSpeech() {
                status.setText("Ses işleniyor...");
            }

            @Override
            public void onError(int error) {
                if (!isFinishing() && !isDestroyed()) {
                    if (error == SpeechRecognizer.ERROR_INSUFFICIENT_PERMISSIONS) {
                        status.setText("Mikrofon izni verilmedi.");
                    } else if (error == SpeechRecognizer.ERROR_SPEECH_TIMEOUT
                            || error == SpeechRecognizer.ERROR_NO_MATCH) {
                        status.setText(awaitingWakeCommand
                                ? "Komutunu bekliyorum..."
                                : "‘Hey Aven’ deyip isteğini söyle...");
                        mainHandler.postDelayed(AvenAssistActivity.this::startWakeListening, 250L);
                    } else {
                        status.setText("Sesi alamadım. Mikrofona dokunup yeniden dene veya yaz.");
                    }
                }
            }

            @Override
            public void onResults(Bundle results) {
                ArrayList<String> matches = results == null ? null
                        : results.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION);
                String spoken = matches == null || matches.isEmpty() ? "" : matches.get(0);
                String command = commandAfterWakePhrase(spoken);
                if (command != null) {
                    if (command.isEmpty()) {
                        awaitingWakeCommand = true;
                        mainHandler.postDelayed(AvenAssistActivity.this::startWakeListening, 300L);
                    } else {
                        awaitingWakeCommand = false;
                        input.setText(command);
                        sendMessage();
                    }
                } else if (awaitingWakeCommand && !spoken.trim().isEmpty()) {
                    awaitingWakeCommand = false;
                    input.setText(spoken.trim());
                    sendMessage();
                } else {
                    status.setText("‘Hey Aven’ deyip isteğini söyle...");
                    mainHandler.postDelayed(AvenAssistActivity.this::startWakeListening, 250L);
                }
            }

            @Override public void onPartialResults(Bundle partialResults) { }
            @Override public void onEvent(int eventType, Bundle params) { }
        });

        Intent recognition = new Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH);
        recognition.putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL,
                RecognizerIntent.LANGUAGE_MODEL_FREE_FORM);
        recognition.putExtra(RecognizerIntent.EXTRA_LANGUAGE, "tr-TR");
        recognition.putExtra(RecognizerIntent.EXTRA_LANGUAGE_PREFERENCE, "tr-TR");
        recognition.putExtra(RecognizerIntent.EXTRA_MAX_RESULTS, 1);
        recognition.putExtra(RecognizerIntent.EXTRA_PARTIAL_RESULTS, false);
        recognition.putExtra(RecognizerIntent.EXTRA_PREFER_OFFLINE, true);
        try {
            wakeRecognizer.startListening(recognition);
        } catch (RuntimeException exception) {
            status.setText("Ses tanıma başlatılamadı. İstersen komutunu yazabilirsin.");
        }
    }

    private String commandAfterWakePhrase(String spoken) {
        String normalized = spoken == null ? "" : spoken.toLowerCase(new Locale("tr", "TR"))
                .replaceAll("[^\\p{L}\\p{N}\\s]", " ")
                .replaceAll("\\s+", " ").trim();
        if (awaitingWakeCommand) {
            return normalized.startsWith("hey aven") || normalized.startsWith("hey a ven")
                    ? normalized.replaceFirst("^hey\\s+a?\\s*ven\\s*", "").trim()
                    : normalized;
        }
        return WakePhrase.commandAfterWakePhrase(spoken);
    }

    private boolean isDefaultAssistant() {
        if (Build.VERSION.SDK_INT < Build.VERSION_CODES.Q) {
            return false;
        }
        RoleManager roleManager = getSystemService(RoleManager.class);
        return roleManager != null && roleManager.isRoleHeld(RoleManager.ROLE_ASSISTANT);
    }

    @Override
    public void onRequestPermissionsResult(
            int requestCode,
            String[] permissions,
            int[] grantResults
    ) {
        super.onRequestPermissionsResult(requestCode, permissions, grantResults);
        if (requestCode == MICROPHONE_PERMISSION_REQUEST) {
            if (grantResults.length > 0 && grantResults[0] == PackageManager.PERMISSION_GRANTED) {
                startWakeListening();
            } else if (status != null) {
                status.setText("Mikrofon izni olmadan ‘Hey Aven’ kullanılamaz.");
            }
        }
    }

    private void appendBubble(String value, boolean fromUser) {
        TextView bubble = label(value, 15, fromUser ? ACCENT_INK : INK, false);
        bubble.setPadding(dp(14), dp(11), dp(14), dp(11));
        bubble.setBackground(shape(fromUser ? ACCENT : Color.rgb(31, 38, 34),
                18, fromUser ? ACCENT : Color.rgb(48, 57, 52)));
        bubble.setMaxWidth((int) (getResources().getDisplayMetrics().widthPixels * 0.78f));
        LinearLayout.LayoutParams params = new LinearLayout.LayoutParams(-2, -2);
        params.gravity = fromUser ? Gravity.END : Gravity.START;
        params.topMargin = dp(5);
        params.bottomMargin = dp(5);
        messages.addView(bubble, params);
    }

    private void appendOpeningGreeting() {
        String[] greetings = {
                "Buradayım. Bugün aklında ne var?",
                "Selam, yeniden denk geldik. Nereden başlayalım?",
                "Buradayım; istersen kaldığımız yerden devam edelim.",
                "Bugün neyi çözüyoruz? Anlat, birlikte bakalım.",
                "Hazırım. Kısa da konuşabiliriz, detaylı da.",
                "Merhaba. Aklındaki şeyi beraber netleştirelim mi?"
        };
        SharedPreferences preferences = getSharedPreferences(SETTINGS_PREFS, MODE_PRIVATE);
        int previous = preferences.getInt("last_quick_greeting", -1);
        int selected = ThreadLocalRandom.current().nextInt(greetings.length);
        if (selected == previous) {
            selected = (selected + 1 + ThreadLocalRandom.current().nextInt(greetings.length - 1))
                    % greetings.length;
        }
        preferences.edit().putInt("last_quick_greeting", selected).apply();
        appendBubble(greetings[selected], false);
    }

    private void scrollToBottom() {
        conversation.post(() -> conversation.smoothScrollTo(0, messages.getHeight()));
    }

    private TextView label(String value, int size, int color, boolean bold) {
        TextView view = new TextView(this);
        view.setText(value);
        view.setTextSize(size);
        view.setTextColor(color);
        if (bold) {
            view.setTypeface(Typeface.DEFAULT, Typeface.BOLD);
        }
        return view;
    }

    private GradientDrawable shape(int color, int radiusDp, int strokeColor) {
        GradientDrawable shape = new GradientDrawable();
        shape.setColor(color);
        shape.setCornerRadius(dp(radiusDp));
        if (strokeColor != Color.TRANSPARENT) {
            shape.setStroke(dp(1), strokeColor);
        }
        return shape;
    }

    private int dp(int value) {
        return (int) (value * getResources().getDisplayMetrics().density + 0.5f);
    }

    private LinearLayout.LayoutParams fullWidth() {
        return new LinearLayout.LayoutParams(-1, -2);
    }

    private LinearLayout.LayoutParams wrap() {
        return new LinearLayout.LayoutParams(-2, -2);
    }

    @Override
    protected void onDestroy() {
        mainHandler.removeCallbacksAndMessages(null);
        if (wakeRecognizer != null) {
            wakeRecognizer.cancel();
            wakeRecognizer.destroy();
            wakeRecognizer = null;
        }
        if (isFinishing() && getSharedPreferences(SETTINGS_PREFS, MODE_PRIVATE)
                .getBoolean(PREF_HEY_AVEN_ENABLED, false) && WakeWordService.isRunning(this)) {
            WakeWordService.resume(this);
        }
        executor.shutdownNow();
        super.onDestroy();
    }
}
