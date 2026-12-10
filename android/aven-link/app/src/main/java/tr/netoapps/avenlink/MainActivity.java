package tr.netoapps.avenlink;

import android.Manifest;
import android.app.Activity;
import android.content.pm.PackageManager;
import android.graphics.Color;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.os.Build;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.text.InputType;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.widget.Button;
import android.widget.EditText;
import android.widget.FrameLayout;
import android.widget.ImageView;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;

import org.json.JSONObject;

import java.util.List;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

public final class MainActivity extends Activity {
    private static final int AUDIO_PERMISSION_REQUEST = 100;
    private static final int NOTIFICATION_PERMISSION_REQUEST = 101;
    private static final int BACKGROUND = Color.rgb(10, 13, 17);
    private static final int PANEL = Color.rgb(20, 25, 31);
    private static final int PANEL_DARK = Color.rgb(14, 18, 23);
    private static final int BORDER = Color.rgb(43, 53, 63);
    private static final int TEXT = Color.rgb(232, 238, 243);
    private static final int MUTED = Color.rgb(151, 164, 176);
    private static final int ACCENT = Color.rgb(68, 213, 153);
    private static final int ACCENT_DARK = Color.rgb(25, 92, 72);

    private EditText urlInput;
    private EditText nameInput;
    private EditText messageInput;
    private TextView statusText;
    private TextView connectionBadge;
    private ExecutorService executor;
    private MediaLibrary media;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        getWindow().setStatusBarColor(BACKGROUND);
        getWindow().setNavigationBarColor(BACKGROUND);
        executor = Executors.newSingleThreadExecutor();
        media = new MediaLibrary(this);
        setContentView(buildSplashView());
        new Handler(Looper.getMainLooper()).postDelayed(() -> {
            if (!isFinishing()) {
                setContentView(buildView());
            }
        }, 850);
    }

    private View buildSplashView() {
        FrameLayout root = new FrameLayout(this);
        root.setBackgroundColor(Color.BLACK);

        ImageView logo = new ImageView(this);
        logo.setImageResource(R.drawable.aven_link_logo);
        logo.setScaleType(ImageView.ScaleType.CENTER_INSIDE);
        logo.setAlpha(0f);
        FrameLayout.LayoutParams logoParams = new FrameLayout.LayoutParams(
                dp(260), dp(260), Gravity.CENTER
        );
        logoParams.bottomMargin = dp(46);
        root.addView(logo, logoParams);

        TextView label = new TextView(this);
        label.setText("AVEN LINK");
        label.setTextColor(Color.WHITE);
        label.setTextSize(15);
        label.setTypeface(Typeface.create("sans-serif-medium", Typeface.NORMAL));
        label.setGravity(Gravity.CENTER);
        label.setLetterSpacing(0.18f);
        label.setAlpha(0f);
        FrameLayout.LayoutParams labelParams = new FrameLayout.LayoutParams(
                FrameLayout.LayoutParams.MATCH_PARENT, dp(40), Gravity.BOTTOM
        );
        labelParams.bottomMargin = dp(42);
        root.addView(label, labelParams);

        logo.animate().alpha(1f).setDuration(430).start();
        label.animate().alpha(1f).setStartDelay(180).setDuration(420).start();
        return root;
    }

    private View buildView() {
        ScrollView scroll = new ScrollView(this);
        scroll.setFillViewport(true);
        scroll.setBackgroundColor(BACKGROUND);

        LinearLayout root = column();
        root.setPadding(dp(18), dp(16), dp(18), dp(28));

        root.addView(buildTopBar());
        addGap(root, 18);
        root.addView(sectionLabel("LOCAL DEVICE BRIDGE"));
        addGap(root, 8);
        root.addView(buildConnectionPanel());
        addGap(root, 12);
        root.addView(buildSetupPanel());
        addGap(root, 12);
        root.addView(buildToolsPanel());
        addGap(root, 12);
        root.addView(buildMessagePanel());

        scroll.addView(root, new ScrollView.LayoutParams(
                ScrollView.LayoutParams.MATCH_PARENT,
                ScrollView.LayoutParams.WRAP_CONTENT
        ));
        return scroll;
    }

    private View buildTopBar() {
        LinearLayout bar = row();
        bar.setGravity(Gravity.CENTER_VERTICAL);

        ImageView logo = new ImageView(this);
        logo.setImageResource(R.drawable.aven_link_logo);
        logo.setScaleType(ImageView.ScaleType.CENTER_INSIDE);
        logo.setBackground(rounded(Color.BLACK, 0, 10));
        bar.addView(logo, new LinearLayout.LayoutParams(dp(48), dp(48)));

        LinearLayout titles = column();
        titles.setPadding(dp(12), 0, 0, 0);
        titles.addView(heading("Aven Link", 22));
        TextView subtitle = body("TERMUX COMPANION / LOCAL CHANNEL", 11);
        subtitle.setTextColor(ACCENT);
        subtitle.setTypeface(Typeface.create("sans-serif-medium", Typeface.NORMAL));
        titles.addView(subtitle);
        bar.addView(titles, new LinearLayout.LayoutParams(0, -2, 1f));

        TextView version = body("v0.1", 12);
        version.setTextColor(MUTED);
        bar.addView(version);
        return bar;
    }

    private View buildConnectionPanel() {
        LinearLayout panel = panel();

        LinearLayout titleRow = row();
        titleRow.setGravity(Gravity.CENTER_VERTICAL);
        LinearLayout titleStack = column();
        titleStack.addView(heading("Termux bağlantısı", 18));
        titleStack.addView(body("Aven Core aynı cihazda çalışır.", 13));
        titleRow.addView(titleStack, new LinearLayout.LayoutParams(0, -2, 1f));

        connectionBadge = badge("KAPALI", MUTED, PANEL_DARK);
        titleRow.addView(connectionBadge);
        panel.addView(titleRow);
        addGap(panel, 16);

        urlInput = field("Core adresi", "http://127.0.0.1:8765", false);
        nameInput = field("Cihaz adı", "Aven Telefon", false);
        panel.addView(urlInput);
        addGap(panel, 10);
        panel.addView(nameInput);
        addGap(panel, 14);

        LinearLayout buttons = row();
        Button connect = actionButton("Bağlan", true);
        Button disconnect = actionButton("Kes", false);
        buttons.addView(connect, weightedButtonParams(8));
        buttons.addView(disconnect, weightedButtonParams(0));
        panel.addView(buttons);

        statusText = body("Bağlantı kapalı. Termux'ta önce aven serve çalışmalı.", 13);
        statusText.setTextColor(MUTED);
        statusText.setPadding(0, dp(14), 0, 0);
        panel.addView(statusText);

        connect.setOnClickListener(view -> connect());
        disconnect.setOnClickListener(view -> {
            LinkService.stop(this);
            setConnectionState("KAPALI", MUTED, PANEL_DARK);
            statusText.setText("Bağlantı kapatıldı.");
        });
        return panel;
    }

    private View buildSetupPanel() {
        LinearLayout panel = panel();
        panel.addView(heading("Ayarlar / Aven kurulum ipucu", 17));
        panel.addView(body("Aven Link, Termux içindeki Aven Core'a bağlanır.", 13));
        addGap(panel, 12);

        Button setup = actionButton("Aven'i Termux'a kurma ipucu", false);
        TextView setupHint = body(
                "Termux'u aç ve şu sırayla çalıştır:\n\n"
                        + "pkg update -y && pkg install -y curl\n"
                        + "curl -fsSL https://raw.githubusercontent.com/GeceKusu-TR/Aven/main/quick_install.sh | bash\n\n"
                        + "Kurulum bitince: aven serve\n"
                        + "Sonra bu ekrana dönüp Bağlan'a bas.",
                13
        );
        setupHint.setTextColor(TEXT);
        setupHint.setBackground(rounded(PANEL_DARK, BORDER, 10));
        setupHint.setPadding(dp(12), dp(12), dp(12), dp(12));
        setupHint.setVisibility(View.GONE);
        panel.addView(setup);
        addGap(panel, 8);
        panel.addView(setupHint);
        setup.setOnClickListener(view -> setupHint.setVisibility(
                setupHint.getVisibility() == View.VISIBLE ? View.GONE : View.VISIBLE
        ));
        return panel;
    }

    private View buildToolsPanel() {
        LinearLayout panel = panel();
        panel.addView(heading("Cihaz araçları", 17));
        panel.addView(body("Android izinleriyle çalışan yerel araçlar.", 13));
        addGap(panel, 14);

        LinearLayout buttons = row();
        Button music = actionButton("Müzikleri listele", true);
        Button message = actionButton("Aven mesajı", false);
        buttons.addView(music, weightedButtonParams(8));
        buttons.addView(message, weightedButtonParams(0));
        panel.addView(buttons);
        music.setOnClickListener(view -> listMusic());
        message.setOnClickListener(view -> messageInput.requestFocus());
        return panel;
    }

    private View buildMessagePanel() {
        LinearLayout panel = panel();
        panel.addView(heading("Aven mesajı", 17));
        panel.addView(body("Mesaj Aven Core'a gider; SMS veya üçüncü taraf uygulama değildir.", 13));
        addGap(panel, 12);
        messageInput = field("Aven'e mesaj yaz", "Merhaba Aven", false);
        messageInput.setInputType(InputType.TYPE_CLASS_TEXT | InputType.TYPE_TEXT_FLAG_CAP_SENTENCES);
        panel.addView(messageInput);
        addGap(panel, 10);
        Button send = actionButton("Mesaj gönder", true);
        panel.addView(send, new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, dp(48)
        ));
        send.setOnClickListener(view -> sendMessage());
        return panel;
    }

    private void connect() {
        requestNotificationPermission();
        final String url = urlInput.getText().toString().trim();
        final String name = LinkClient.normalizeName(nameInput.getText().toString());
        if (url.length() == 0) {
            statusText.setText("Core adresi gerekli: http://127.0.0.1:8765");
            return;
        }
        setConnectionState("BAĞLANIYOR", ACCENT, ACCENT_DARK);
        statusText.setText("Aven Core deneniyor...");
        executor.execute(() -> {
            try {
                LinkClient client = new LinkClient(url, "");
                JSONObject health = client.health();
                LinkService.start(this, url, "", name);
                runOnUiThread(() -> {
                    setConnectionState("BAĞLI", ACCENT, ACCENT_DARK);
                    statusText.setText("Bağlandı: " + health.optString("name", "Aven Core"));
                });
            } catch (Exception error) {
                runOnUiThread(() -> {
                    setConnectionState("HATA", Color.rgb(255, 132, 132), Color.rgb(80, 35, 40));
                    statusText.setText("Bağlantı kurulamadı: " + error.getMessage());
                });
            }
        });
    }

    private void sendMessage() {
        String text = messageInput.getText().toString().trim();
        if (text.length() == 0) {
            statusText.setText("Mesaj boş bırakılamaz.");
            return;
        }
        LinkClient client = clientFromFields();
        if (client == null) {
            return;
        }
        statusText.setText("Aven cevaplıyor...");
        executor.execute(() -> {
            try {
                JSONObject response = client.message(LinkService.deviceId(this), text);
                runOnUiThread(() -> statusText.setText(
                        "Aven: " + response.optString("reply", "Yanıt yok.")
                ));
            } catch (Exception error) {
                runOnUiThread(() -> statusText.setText(
                        "Mesaj gönderilemedi: " + error.getMessage()
                ));
            }
        });
    }

    private void listMusic() {
        if (!media.hasPermission()) {
            requestAudioPermission();
            return;
        }
        executor.execute(() -> {
            List<MediaLibrary.Track> tracks = media.tracks();
            StringBuilder text = new StringBuilder("Aven müzikleri:\n");
            if (tracks.isEmpty()) {
                text.append("Okunabilir müzik bulunamadı.");
            } else {
                for (int i = 0; i < tracks.size(); i++) {
                    MediaLibrary.Track track = tracks.get(i);
                    text.append(i + 1).append(". ").append(track.title)
                            .append(" - ").append(track.artist).append('\n');
                }
            }
            runOnUiThread(() -> statusText.setText(text.toString()));
        });
    }

    private LinkClient clientFromFields() {
        String url = urlInput.getText().toString().trim();
        if (url.length() == 0) {
            statusText.setText("Core adresi gerekli: http://127.0.0.1:8765");
            return null;
        }
        return new LinkClient(url, "");
    }

    private void setConnectionState(String text, int foreground, int background) {
        if (connectionBadge == null) {
            return;
        }
        connectionBadge.setText(text);
        connectionBadge.setTextColor(foreground);
        connectionBadge.setBackground(rounded(background, foreground, 20));
    }

    private void requestAudioPermission() {
        String permission = Build.VERSION.SDK_INT >= 33
                ? Manifest.permission.READ_MEDIA_AUDIO
                : Manifest.permission.READ_EXTERNAL_STORAGE;
        requestPermissions(new String[]{permission}, AUDIO_PERMISSION_REQUEST);
    }

    private void requestNotificationPermission() {
        if (Build.VERSION.SDK_INT >= 33
                && checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS)
                != PackageManager.PERMISSION_GRANTED) {
            requestPermissions(
                    new String[]{Manifest.permission.POST_NOTIFICATIONS},
                    NOTIFICATION_PERMISSION_REQUEST
            );
        }
    }

    private EditText field(String hint, String value, boolean password) {
        EditText field = new EditText(this);
        field.setHint(hint);
        field.setText(value);
        field.setSingleLine(true);
        field.setTextColor(TEXT);
        field.setHintTextColor(MUTED);
        field.setTextSize(14);
        field.setInputType(password
                ? InputType.TYPE_CLASS_TEXT | InputType.TYPE_TEXT_VARIATION_PASSWORD
                : InputType.TYPE_CLASS_TEXT);
        field.setPadding(dp(14), 0, dp(14), 0);
        field.setMinHeight(dp(50));
        field.setBackground(rounded(PANEL_DARK, BORDER, 10));
        return field;
    }

    private Button actionButton(String label, boolean primary) {
        Button button = new Button(this);
        button.setText(label);
        button.setAllCaps(false);
        button.setTextSize(14);
        button.setTypeface(Typeface.create("sans-serif-medium", Typeface.NORMAL));
        button.setTextColor(primary ? Color.rgb(5, 25, 20) : TEXT);
        button.setMinHeight(dp(46));
        button.setPadding(dp(14), 0, dp(14), 0);
        button.setStateListAnimator(null);
        button.setBackground(rounded(primary ? ACCENT : PANEL_DARK, primary ? ACCENT : BORDER, 10));
        return button;
    }

    private TextView badge(String text, int foreground, int background) {
        TextView badge = body(text, 11);
        badge.setTextColor(foreground);
        badge.setGravity(Gravity.CENTER);
        badge.setTypeface(Typeface.create("sans-serif-medium", Typeface.NORMAL));
        badge.setPadding(dp(10), 0, dp(10), 0);
        badge.setMinHeight(dp(28));
        badge.setBackground(rounded(background, foreground, 20));
        return badge;
    }

    private LinearLayout panel() {
        LinearLayout panel = column();
        panel.setPadding(dp(16), dp(16), dp(16), dp(16));
        panel.setBackground(rounded(PANEL, BORDER, 14));
        return panel;
    }

    private LinearLayout column() {
        LinearLayout layout = new LinearLayout(this);
        layout.setOrientation(LinearLayout.VERTICAL);
        return layout;
    }

    private LinearLayout row() {
        LinearLayout layout = new LinearLayout(this);
        layout.setOrientation(LinearLayout.HORIZONTAL);
        return layout;
    }

    private TextView sectionLabel(String text) {
        TextView label = body(text, 11);
        label.setTextColor(ACCENT);
        label.setTypeface(Typeface.create("sans-serif-medium", Typeface.NORMAL));
        label.setLetterSpacing(0.12f);
        return label;
    }

    private TextView heading(String text, int size) {
        TextView view = body(text, size);
        view.setTextColor(TEXT);
        view.setTypeface(Typeface.create("sans-serif-medium", Typeface.NORMAL));
        return view;
    }

    private TextView body(String text, int size) {
        TextView view = new TextView(this);
        view.setText(text);
        view.setTextColor(MUTED);
        view.setTextSize(size);
        return view;
    }

    private LinearLayout.LayoutParams weightedButtonParams(int rightMargin) {
        LinearLayout.LayoutParams params = new LinearLayout.LayoutParams(0, dp(46), 1f);
        params.rightMargin = dp(rightMargin);
        return params;
    }

    private void addGap(LinearLayout parent, int height) {
        parent.addView(new View(this), new LinearLayout.LayoutParams(1, dp(height)));
    }

    private GradientDrawable rounded(int fill, int stroke, int radius) {
        GradientDrawable drawable = new GradientDrawable();
        drawable.setColor(fill);
        drawable.setCornerRadius(dp(radius));
        if (stroke != 0) {
            drawable.setStroke(dp(1), stroke);
        }
        return drawable;
    }

    private int dp(int value) {
        return Math.round(value * getResources().getDisplayMetrics().density);
    }

    @Override
    protected void onDestroy() {
        if (executor != null) {
            executor.shutdownNow();
        }
        if (media != null) {
            media.release();
        }
        super.onDestroy();
    }
}
