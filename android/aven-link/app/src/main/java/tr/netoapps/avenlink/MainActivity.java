package tr.netoapps.avenlink;

import android.animation.ObjectAnimator;
import android.Manifest;
import android.app.Activity;
import android.content.pm.PackageManager;
import android.content.res.ColorStateList;
import android.content.res.Configuration;
import android.graphics.Color;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.os.Build;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.text.InputType;
import android.view.Gravity;
import android.view.Menu;
import android.view.View;
import android.view.ViewGroup;
import android.widget.EditText;
import android.widget.FrameLayout;
import android.widget.ImageView;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;

import com.google.android.material.appbar.MaterialToolbar;
import com.google.android.material.bottomnavigation.BottomNavigationView;
import com.google.android.material.button.MaterialButton;
import com.google.android.material.card.MaterialCardView;
import com.google.android.material.chip.Chip;
import com.google.android.material.color.DynamicColors;
import com.google.android.material.color.MaterialColors;
import com.google.android.material.navigation.NavigationBarView;
import com.google.android.material.textfield.TextInputEditText;
import com.google.android.material.textfield.TextInputLayout;

import org.json.JSONObject;

import java.util.List;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

public final class MainActivity extends Activity {
    private static final int AUDIO_PERMISSION_REQUEST = 100;
    private static final int NOTIFICATION_PERMISSION_REQUEST = 101;
    private static final int TAB_TOOLS = 1;
    private static final int TAB_CHAT = 2;
    private static final int TAB_SETTINGS = 3;

    private int background;
    private int surface;
    private int surfaceVariant;
    private int outline;
    private int onSurface;
    private int onSurfaceVariant;
    private int primary;
    private int onPrimary;
    private int primaryContainer;
    private int onPrimaryContainer;
    private int error;
    private int errorContainer;

    private EditText urlInput;
    private EditText nameInput;
    private EditText messageInput;
    private TextView statusText;
    private TextView toolsStatusText;
    private TextView messageStatusText;
    private Chip connectionBadge;
    private LinearLayout toolsStatusPill;
    private View toolsStatusDot;
    private TextView toolsStatusBadge;
    private ObjectAnimator statusPulse;
    private FrameLayout tabContent;
    private BottomNavigationView bottomNavigation;
    private View toolsTab;
    private View chatTab;
    private View settingsTab;
    private ExecutorService executor;
    private MediaLibrary media;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        DynamicColors.applyToActivityIfAvailable(this);
        super.onCreate(savedInstanceState);
        resolveThemeColors();
        getWindow().setStatusBarColor(background);
        getWindow().setNavigationBarColor(surface);
        executor = Executors.newSingleThreadExecutor();
        media = new MediaLibrary(this);
        setContentView(buildSplashView());
        new Handler(Looper.getMainLooper()).postDelayed(() -> {
            if (!isFinishing()) {
                setContentView(buildView());
            }
        }, 600);
    }

    private void resolveThemeColors() {
        background = themeColor(
                com.google.android.material.R.attr.colorSurface,
                Color.rgb(16, 20, 18)
        );
        surface = themeColor(
                com.google.android.material.R.attr.colorSurfaceVariant,
                Color.rgb(29, 33, 31)
        );
        surfaceVariant = themeColor(
                com.google.android.material.R.attr.colorSurface,
                Color.rgb(23, 28, 25)
        );
        outline = themeColor(
                com.google.android.material.R.attr.colorOutline,
                Color.rgb(118, 130, 123)
        );
        onSurface = themeColor(
                com.google.android.material.R.attr.colorOnSurface,
                Color.rgb(225, 232, 226)
        );
        onSurfaceVariant = themeColor(
                com.google.android.material.R.attr.colorOnSurfaceVariant,
                Color.rgb(190, 201, 193)
        );
        primary = themeColor(
                com.google.android.material.R.attr.colorPrimary,
                Color.rgb(112, 219, 185)
        );
        onPrimary = themeColor(
                com.google.android.material.R.attr.colorOnPrimary,
                Color.rgb(0, 55, 41)
        );
        primaryContainer = themeColor(
                com.google.android.material.R.attr.colorPrimaryContainer,
                Color.rgb(0, 81, 62)
        );
        onPrimaryContainer = themeColor(
                com.google.android.material.R.attr.colorOnPrimaryContainer,
                Color.rgb(143, 248, 209)
        );
        error = themeColor(
                com.google.android.material.R.attr.colorError,
                Color.rgb(255, 180, 171)
        );
        errorContainer = themeColor(
                com.google.android.material.R.attr.colorErrorContainer,
                Color.rgb(147, 0, 10)
        );

        boolean dark = (getResources().getConfiguration().uiMode
                & Configuration.UI_MODE_NIGHT_MASK) == Configuration.UI_MODE_NIGHT_YES;
        if (dark) {
            background = Color.rgb(10, 13, 12);
            surface = Color.rgb(20, 25, 23);
            surfaceVariant = Color.rgb(17, 22, 19);
            outline = Color.argb(20, 255, 255, 255);
            onSurface = Color.rgb(241, 246, 242);
            onSurfaceVariant = Color.rgb(163, 177, 168);
            primary = Color.rgb(110, 231, 183);
            onPrimary = Color.rgb(3, 33, 23);
            primaryContainer = Color.rgb(24, 53, 42);
            onPrimaryContainer = Color.rgb(167, 243, 208);
            error = Color.rgb(255, 180, 171);
            errorContainer = Color.rgb(83, 16, 23);
        }
    }

    private int themeColor(int attribute, int fallback) {
        return MaterialColors.getColor(this, attribute, fallback);
    }

    private View buildSplashView() {
        FrameLayout root = new FrameLayout(this);
        root.setBackgroundColor(Color.BLACK);

        ImageView logo = new ImageView(this);
        logo.setImageResource(R.drawable.aven_link_logo);
        logo.setScaleType(ImageView.ScaleType.CENTER_INSIDE);
        logo.setAlpha(0f);
        FrameLayout.LayoutParams logoParams = new FrameLayout.LayoutParams(
                dp(250), dp(250), Gravity.CENTER
        );
        logoParams.bottomMargin = dp(42);
        root.addView(logo, logoParams);

        TextView label = heading("AVEN LINK", 15);
        label.setTextColor(Color.WHITE);
        label.setGravity(Gravity.CENTER);
        label.setLetterSpacing(0.18f);
        label.setAlpha(0f);
        FrameLayout.LayoutParams labelParams = new FrameLayout.LayoutParams(
                FrameLayout.LayoutParams.MATCH_PARENT, dp(40), Gravity.BOTTOM
        );
        labelParams.bottomMargin = dp(38);
        root.addView(label, labelParams);

        logo.animate().alpha(1f).setDuration(360).start();
        label.animate().alpha(1f).setStartDelay(140).setDuration(360).start();
        return root;
    }

    private View buildView() {
        LinearLayout root = column();
        root.setBackgroundColor(background);
        root.setPadding(0, systemBarHeight("status_bar_height"), 0, 0);

        root.addView(buildTopBar(), new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, dp(74)
        ));

        LinearLayout body = column();
        body.setPadding(dp(16), 0, dp(16), 0);
        TextView section = sectionLabel("AVEN LINK  /  YEREL CİHAZ KÖPRÜSÜ");
        body.addView(section, new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, dp(32)
        ));

        tabContent = new FrameLayout(this);
        tabContent.setBackgroundColor(background);
        body.addView(tabContent, new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, 0, 1f
        ));
        root.addView(body, new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, 0, 1f
        ));

        bottomNavigation = buildTabBar();
        root.addView(bottomNavigation, new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, dp(76)
        ));

        toolsTab = buildToolsTab();
        chatTab = buildChatTab();
        settingsTab = buildSettingsTab();
        showTab(0);
        bottomNavigation.setSelectedItemId(TAB_TOOLS);
        return root;
    }

    private View buildToolsTab() {
        LinearLayout content = column();
        content.setPadding(0, 0, 0, dp(18));
        content.addView(buildToolsPanel());
        return tabScroll(content);
    }

    private View buildChatTab() {
        LinearLayout content = column();
        content.setPadding(0, 0, 0, dp(18));
        content.addView(buildMessagePanel());
        return tabScroll(content);
    }

    private View buildSettingsTab() {
        LinearLayout content = column();
        content.setPadding(0, 0, 0, dp(18));
        content.addView(buildConnectionPanel());
        addGap(content, 12);
        content.addView(buildSetupPanel());
        return tabScroll(content);
    }

    private ScrollView tabScroll(LinearLayout content) {
        ScrollView scroll = new ScrollView(this);
        scroll.setFillViewport(true);
        scroll.setClipToPadding(false);
        scroll.setBackgroundColor(background);
        scroll.addView(content, new ScrollView.LayoutParams(
                ScrollView.LayoutParams.MATCH_PARENT,
                ScrollView.LayoutParams.WRAP_CONTENT
        ));
        return scroll;
    }

    private BottomNavigationView buildTabBar() {
        BottomNavigationView navigation = new BottomNavigationView(this);
        navigation.setBackgroundTintList(ColorStateList.valueOf(withAlpha(surface, 238)));
        navigation.setElevation(dp(8));
        navigation.setLabelVisibilityMode(NavigationBarView.LABEL_VISIBILITY_LABELED);
        navigation.setItemHorizontalTranslationEnabled(false);
        navigation.setItemIconTintList(navigationColors());
        navigation.setItemTextColor(navigationColors());
        navigation.setItemActiveIndicatorColor(ColorStateList.valueOf(primaryContainer));
        navigation.setPadding(0, dp(2), 0, 0);

        Menu menu = navigation.getMenu();
        menu.add(Menu.NONE, TAB_TOOLS, Menu.NONE, "Cihaz araçları")
                .setIcon(R.drawable.ic_device_link);
        menu.add(Menu.NONE, TAB_CHAT, Menu.NONE, "Sohbet")
                .setIcon(R.drawable.ic_chat_bubble);
        menu.add(Menu.NONE, TAB_SETTINGS, Menu.NONE, "Ayarlar")
                .setIcon(R.drawable.ic_settings);

        navigation.setOnItemSelectedListener(item -> {
            if (item.getItemId() == TAB_CHAT) {
                showTab(1);
            } else if (item.getItemId() == TAB_SETTINGS) {
                showTab(2);
            } else {
                showTab(0);
            }
            return true;
        });
        return navigation;
    }

    private ColorStateList navigationColors() {
        return new ColorStateList(
                new int[][]{
                        new int[]{android.R.attr.state_checked},
                        new int[]{}
                },
                new int[]{onPrimaryContainer, onSurfaceVariant}
        );
    }

    private void showTab(int index) {
        if (tabContent == null) {
            return;
        }
        View selected = index == 1 ? chatTab : index == 2 ? settingsTab : toolsTab;
        if (selected == null) {
            return;
        }
        tabContent.removeAllViews();
        tabContent.addView(selected, new FrameLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT,
                ViewGroup.LayoutParams.MATCH_PARENT
        ));
    }

    private MaterialToolbar buildTopBar() {
        MaterialToolbar toolbar = new MaterialToolbar(this);
        toolbar.setTitle("Aven Link");
        toolbar.setSubtitle("Aven Core cihaz köprüsü");
        toolbar.setTitleTextColor(onSurface);
        toolbar.setSubtitleTextColor(onSurfaceVariant);
        toolbar.setBackgroundColor(background);
        toolbar.setContentInsetsRelative(dp(16), dp(16));
        return toolbar;
    }

    private View buildConnectionPanel() {
        MaterialCardView card = panelCard();
        LinearLayout panel = cardContent(card);

        LinearLayout titleRow = row();
        titleRow.setGravity(Gravity.CENTER_VERTICAL);
        LinearLayout titleStack = column();
        titleStack.addView(heading("Termux bağlantısı", 20));
        titleStack.addView(body("Aven Core aynı cihazda çalışır.", 13));
        titleRow.addView(titleStack, new LinearLayout.LayoutParams(0, -2, 1f));

        connectionBadge = badge("KAPALI", onSurfaceVariant, surfaceVariant);
        titleRow.addView(connectionBadge, new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.WRAP_CONTENT, dp(32)
        ));
        panel.addView(titleRow);
        addGap(panel, 18);

        TextInputLayout urlField = field("Core adresi", "http://127.0.0.1:8765", false);
        urlInput = urlField.getEditText();
        panel.addView(urlField, fullWidthParams());
        addGap(panel, 10);

        TextInputLayout nameField = field("Cihaz adı", "Aven Telefon", false);
        nameInput = nameField.getEditText();
        panel.addView(nameField, fullWidthParams());
        addGap(panel, 14);

        LinearLayout buttons = row();
        MaterialButton connect = actionButton("Bağlan", true, R.drawable.ic_device_link);
        MaterialButton disconnect = actionButton("Bağlantıyı kes", false);
        buttons.addView(connect, weightedButtonParams(8));
        buttons.addView(disconnect, weightedButtonParams(0));
        panel.addView(buttons);

        statusText = body("Bağlantı kapalı. Termux'ta önce aven serve çalışmalı.", 13);
        statusText.setTextColor(onSurfaceVariant);
        statusText.setPadding(0, dp(14), 0, 0);
        panel.addView(statusText);

        connect.setOnClickListener(view -> connect());
        disconnect.setOnClickListener(view -> {
            LinkService.stop(this);
            setConnectionState("KAPALI", onSurfaceVariant, surfaceVariant);
            statusText.setText("Bağlantı kapatıldı.");
            if (toolsStatusText != null) {
                setToolsStatus(false, "Aven Core kapalı. Ayarlar sekmesinden yeniden bağlan.");
            }
        });
        return card;
    }

    private View buildSetupPanel() {
        MaterialCardView card = panelCard();
        LinearLayout panel = cardContent(card);
        panel.addView(heading("Ayarlar / Aven kurulum ipucu", 18));
        panel.addView(body("Aven Link, Termux içindeki Aven Core'a bağlanır.", 13));
        addGap(panel, 12);

        MaterialButton setup = actionButton("Aven'i Termux'a kurma ipucu", false);
        panel.addView(setup, fullWidthParams());
        addGap(panel, 10);

        MaterialCardView hintCard = panelCard();
        LinearLayout hintContent = cardContent(hintCard);
        TextView setupHint = body(
                "Termux'u aç ve şu sırayla çalıştır:\n\n"
                        + "pkg update -y && pkg install -y curl\n"
                        + "curl -fsSL https://raw.githubusercontent.com/GeceKusu-TR/Aven/main/quick_install.sh | bash\n\n"
                        + "Kurulum bitince: aven serve\n"
                        + "Sonra bu ekrana dönüp Bağlan'a bas.",
                13
        );
        setupHint.setTextColor(onSurface);
        hintContent.addView(setupHint);
        hintCard.setVisibility(View.GONE);
        panel.addView(hintCard, fullWidthParams());
        setup.setOnClickListener(view -> hintCard.setVisibility(
                hintCard.getVisibility() == View.VISIBLE ? View.GONE : View.VISIBLE
        ));
        return card;
    }

    private View buildToolsPanel() {
        MaterialCardView card = panelCard();
        LinearLayout panel = cardContent(card);
        LinearLayout titleRow = iconTitleRow(
                R.drawable.ic_device_link,
                "Cihaz araçları",
                "Telefonundaki medya ve Aven Core bağlantısı."
        );
        toolsStatusPill = statusPill("KAPALI", false);
        titleRow.addView(toolsStatusPill, new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.WRAP_CONTENT, dp(36)
        ));
        panel.addView(titleRow);
        addGap(panel, 20);

        MaterialCardView settingsAction = secondaryActionRow(
                "Aven Core bağlantısını Ayarlar'dan aç",
                R.drawable.ic_settings
        );
        settingsAction.setOnClickListener(view -> selectTab(TAB_SETTINGS));
        panel.addView(settingsAction, fullWidthParams());
        addGap(panel, 18);

        LinearLayout buttons = row();
        MaterialButton music = actionButton(
                "Müzikleri listele", true, R.drawable.ic_music_note
        );
        MaterialButton message = actionButton(
                "Sohbete geç", false, R.drawable.ic_chat_bubble
        );
        buttons.addView(music, weightedButtonParams(8));
        buttons.addView(message, weightedButtonParams(0));
        panel.addView(buttons);

        toolsStatusText = body("Aven Core bağlantısı kapalı.", 13);
        toolsStatusText.setTextColor(onSurfaceVariant);
        toolsStatusText.setPadding(0, dp(16), 0, 0);
        panel.addView(toolsStatusText);
        music.setOnClickListener(view -> listMusic());
        message.setOnClickListener(view -> selectTab(TAB_CHAT));
        return card;
    }

    private View buildMessagePanel() {
        MaterialCardView card = panelCard();
        LinearLayout panel = cardContent(card);
        panel.addView(iconTitleRow(
                R.drawable.ic_chat_bubble,
                "Aven sohbeti",
                "Mesaj yerel Aven Core kanalına gönderilir."
        ));
        addGap(panel, 18);

        TextInputLayout messageField = field("Aven'e mesaj yaz", "", false);
        messageInput = messageField.getEditText();
        messageInput.setInputType(
                InputType.TYPE_CLASS_TEXT | InputType.TYPE_TEXT_FLAG_CAP_SENTENCES
        );
        messageField.setEndIconMode(TextInputLayout.END_ICON_CLEAR_TEXT);
        panel.addView(messageField, fullWidthParams());
        addGap(panel, 10);

        MaterialButton send = actionButton("Mesaj gönder", true, R.drawable.ic_chat_bubble);
        panel.addView(send, fullWidthParams());
        messageStatusText = body("Bağlandıktan sonra Aven'e mesaj gönderebilirsin.", 13);
        messageStatusText.setTextColor(onSurfaceVariant);
        messageStatusText.setPadding(0, dp(14), 0, 0);
        panel.addView(messageStatusText);
        send.setOnClickListener(view -> sendMessage());
        return card;
    }

    private void selectTab(int itemId) {
        if (bottomNavigation != null) {
            bottomNavigation.setSelectedItemId(itemId);
        }
    }

    private void connect() {
        requestNotificationPermission();
        final String url = urlInput.getText().toString().trim();
        final String name = LinkClient.normalizeName(nameInput.getText().toString());
        if (url.length() == 0) {
            statusText.setText("Core adresi gerekli: http://127.0.0.1:8765");
            return;
        }
        setConnectionState("BAĞLANIYOR", primary, primaryContainer);
        statusText.setText("Aven Core deneniyor...");
        executor.execute(() -> {
            try {
                LinkClient client = new LinkClient(url, "");
                JSONObject health = client.health();
                LinkService.start(this, url, "", name);
                runOnUiThread(() -> {
                    setConnectionState("BAĞLI", primary, primaryContainer);
                    statusText.setText("Bağlandı: " + health.optString("name", "Aven Core"));
                    if (toolsStatusText != null) {
                        setToolsStatus(true, "Cihaz araçları hazır.");
                    }
                    if (messageStatusText != null) {
                        messageStatusText.setText("Aven Core hazır. Mesajını yazabilirsin.");
                    }
                });
            } catch (Exception error) {
                runOnUiThread(() -> {
                    setConnectionState("HATA", MainActivity.this.error, errorContainer);
                    statusText.setText("Bağlantı kurulamadı: " + error.getMessage());
                    if (toolsStatusText != null) {
                        setToolsStatus(false, "Aven Core'a erişilemedi. Adresi ve aven serve durumunu kontrol et.");
                    }
                });
            }
        });
    }

    private void sendMessage() {
        String text = messageInput.getText().toString().trim();
        if (text.length() == 0) {
            messageStatusText.setText("Mesaj boş bırakılamaz.");
            return;
        }
        LinkClient client = clientFromFields();
        if (client == null) {
            return;
        }
        messageStatusText.setText("Aven cevaplıyor...");
        executor.execute(() -> {
            try {
                JSONObject response = client.message(LinkService.deviceId(this), text);
                runOnUiThread(() -> messageStatusText.setText(
                        "Aven: " + response.optString("reply", "Yanıt yok.")
                ));
            } catch (Exception error) {
                runOnUiThread(() -> messageStatusText.setText(
                        "Mesaj gönderilemedi: " + error.getMessage()
                ));
            }
        });
    }

    private void listMusic() {
        if (!media.hasPermission()) {
            toolsStatusText.setText("Müzik listesi için ses izni bekleniyor...");
            requestAudioPermission();
            return;
        }
        toolsStatusText.setText("Müzik listesi okunuyor...");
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
            runOnUiThread(() -> toolsStatusText.setText(text.toString()));
        });
    }

    private LinkClient clientFromFields() {
        String url = urlInput.getText().toString().trim();
        if (url.length() == 0) {
            messageStatusText.setText("Core adresi gerekli: http://127.0.0.1:8765");
            return null;
        }
        return new LinkClient(url, "");
    }

    private void setConnectionState(String text, int foreground, int backgroundColor) {
        if (connectionBadge == null) {
            return;
        }
        connectionBadge.setText(text);
        connectionBadge.setTextColor(foreground);
        connectionBadge.setChipBackgroundColor(ColorStateList.valueOf(backgroundColor));
        connectionBadge.setChipStrokeColor(ColorStateList.valueOf(foreground));
    }

    private void setToolsStatus(boolean connected, String message) {
        if (toolsStatusText != null) {
            toolsStatusText.setText(message);
        }
        if (toolsStatusPill == null || toolsStatusDot == null || toolsStatusBadge == null) {
            return;
        }
        int foreground = connected ? onPrimaryContainer : onSurfaceVariant;
        int backgroundColor = connected ? primaryContainer : surfaceVariant;
        toolsStatusPill.setBackground(roundBackground(backgroundColor, outline, 20));
        toolsStatusDot.setBackground(circleBackground(connected ? primary : onSurfaceVariant));
        toolsStatusBadge.setText(connected ? "BAĞLI" : "KAPALI");
        toolsStatusBadge.setTextColor(foreground);
        if (statusPulse != null) {
            statusPulse.cancel();
            toolsStatusDot.setAlpha(1f);
        }
        if (connected) {
            statusPulse = ObjectAnimator.ofFloat(toolsStatusDot, "alpha", 1f, 0.35f, 1f);
            statusPulse.setDuration(1300);
            statusPulse.setRepeatCount(ObjectAnimator.INFINITE);
            statusPulse.start();
        }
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

    private TextInputLayout field(String hint, String value, boolean password) {
        TextInputLayout input = new TextInputLayout(this);
        input.setHint(hint);
        input.setBoxBackgroundMode(TextInputLayout.BOX_BACKGROUND_OUTLINE);
        input.setBoxBackgroundColor(surface);
        input.setBoxStrokeColor(outline);
        input.setBoxStrokeWidth(dp(1));
        input.setBoxStrokeWidthFocused(dp(2));
        input.setBoxCornerRadii(dp(14), dp(14), dp(14), dp(14));
        input.setDefaultHintTextColor(ColorStateList.valueOf(onSurfaceVariant));

        TextInputEditText edit = new TextInputEditText(this);
        edit.setText(value);
        edit.setSingleLine(true);
        edit.setTextColor(onSurface);
        edit.setHintTextColor(onSurfaceVariant);
        edit.setTextSize(15);
        edit.setPadding(dp(14), 0, dp(14), 0);
        edit.setInputType(password
                ? InputType.TYPE_CLASS_TEXT | InputType.TYPE_TEXT_VARIATION_PASSWORD
                : InputType.TYPE_CLASS_TEXT);
        input.addView(edit, new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, dp(56)
        ));
        return input;
    }

    private MaterialButton actionButton(String label, boolean primaryButton) {
        return actionButton(label, primaryButton, 0);
    }

    private MaterialButton actionButton(String label, boolean primaryButton, int iconResource) {
        MaterialButton button = new MaterialButton(this);
        button.setText(label);
        button.setAllCaps(false);
        button.setTextSize(13);
        button.setTypeface(Typeface.create("sans-serif-medium", Typeface.NORMAL));
        button.setTextColor(primaryButton ? onPrimary : onSurface);
        button.setMinHeight(dp(52));
        button.setSingleLine(true);
        button.setMaxLines(1);
        button.setInsetTop(0);
        button.setInsetBottom(0);
        button.setCornerRadius(dp(16));
        button.setStrokeWidth(dp(1));
        button.setStrokeColor(ColorStateList.valueOf(primaryButton ? primary : outline));
        button.setBackgroundTintList(ColorStateList.valueOf(
                primaryButton ? primary : surfaceVariant
        ));
        button.setRippleColor(ColorStateList.valueOf(primaryContainer));
        button.setElevation(primaryButton ? dp(2) : 0f);
        if (iconResource != 0) {
            button.setIconResource(iconResource);
            button.setIconTint(ColorStateList.valueOf(primaryButton ? onPrimary : onSurfaceVariant));
            button.setIconPadding(dp(8));
            button.setIconSize(dp(18));
            button.setIconGravity(MaterialButton.ICON_GRAVITY_TEXT_START);
        }
        return button;
    }

    private Chip badge(String text, int foreground, int backgroundColor) {
        Chip chip = new Chip(this);
        chip.setText(text);
        chip.setTextColor(foreground);
        chip.setTextSize(12);
        chip.setCheckable(false);
        chip.setClickable(false);
        chip.setEnsureMinTouchTargetSize(false);
        chip.setMinHeight(dp(32));
        chip.setChipMinHeight(dp(32));
        chip.setChipBackgroundColor(ColorStateList.valueOf(backgroundColor));
        chip.setChipStrokeColor(ColorStateList.valueOf(outline));
        chip.setChipStrokeWidth(dp(1));
        return chip;
    }

    private MaterialCardView panelCard() {
        MaterialCardView card = new MaterialCardView(this);
        card.setCardBackgroundColor(surface);
        card.setStrokeColor(outline);
        card.setStrokeWidth(dp(1));
        card.setRadius(dp(22));
        card.setCardElevation(0f);
        card.setUseCompatPadding(false);
        return card;
    }

    private LinearLayout cardContent(MaterialCardView card) {
        LinearLayout content = column();
        content.setPadding(dp(22), dp(22), dp(22), dp(22));
        card.addView(content, new ViewGroup.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT,
                ViewGroup.LayoutParams.WRAP_CONTENT
        ));
        return content;
    }

    private LinearLayout iconTitleRow(int iconResource, String title, String subtitle) {
        LinearLayout titleRow = row();
        titleRow.setGravity(Gravity.CENTER_VERTICAL);
        titleRow.setMinimumHeight(dp(44));

        titleRow.addView(iconView(iconResource, dp(40), surfaceVariant, dp(9)),
                new LinearLayout.LayoutParams(dp(40), dp(40)));
        LinearLayout titleStack = column();
        titleStack.setPadding(dp(12), 0, 0, 0);
        titleStack.addView(heading(title, 20));
        titleStack.addView(body(subtitle, 13));
        titleRow.addView(titleStack, new LinearLayout.LayoutParams(0, -2, 1f));
        return titleRow;
    }

    private LinearLayout statusPill(String text, boolean connected) {
        LinearLayout pill = row();
        pill.setGravity(Gravity.CENTER_VERTICAL);
        pill.setPadding(dp(12), 0, dp(12), 0);
        pill.setBackground(roundBackground(
                connected ? primaryContainer : surfaceVariant,
                outline,
                20
        ));

        toolsStatusDot = new View(this);
        toolsStatusDot.setBackground(circleBackground(connected ? primary : onSurfaceVariant));
        pill.addView(toolsStatusDot, new LinearLayout.LayoutParams(dp(8), dp(8)));

        toolsStatusBadge = body(text, 11);
        toolsStatusBadge.setTextColor(connected ? onPrimaryContainer : onSurfaceVariant);
        toolsStatusBadge.setTypeface(Typeface.create("sans-serif-medium", Typeface.NORMAL));
        toolsStatusBadge.setPadding(dp(7), 0, 0, 0);
        pill.addView(toolsStatusBadge, new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.WRAP_CONTENT, ViewGroup.LayoutParams.MATCH_PARENT
        ));
        return pill;
    }

    private MaterialCardView secondaryActionRow(String text, int iconResource) {
        MaterialCardView card = panelCard();
        card.setCardBackgroundColor(surfaceVariant);
        card.setRadius(dp(16));
        card.setClickable(true);
        card.setFocusable(true);

        LinearLayout content = row();
        content.setGravity(Gravity.CENTER_VERTICAL);
        content.setPadding(dp(14), dp(8), dp(10), dp(8));
        ImageView icon = iconView(iconResource, dp(28), Color.TRANSPARENT, dp(5));
        content.addView(icon, new LinearLayout.LayoutParams(dp(28), dp(28)));

        TextView label = body(text, 14);
        label.setTextColor(onSurface);
        label.setTypeface(Typeface.create("sans-serif-medium", Typeface.NORMAL));
        label.setPadding(dp(12), 0, dp(8), 0);
        content.addView(label, new LinearLayout.LayoutParams(0, -2, 1f));

        ImageView chevron = iconView(
                R.drawable.ic_chevron_right, dp(28), Color.TRANSPARENT, dp(3)
        );
        chevron.setImageTintList(ColorStateList.valueOf(onSurfaceVariant));
        content.addView(chevron, new LinearLayout.LayoutParams(dp(28), dp(28)));
        card.addView(content, new ViewGroup.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, dp(56)
        ));
        return card;
    }

    private ImageView iconView(int iconResource, int size, int backgroundColor, int padding) {
        ImageView icon = new ImageView(this);
        icon.setImageResource(iconResource);
        icon.setImageTintList(ColorStateList.valueOf(primary));
        icon.setPadding(padding, padding, padding, padding);
        icon.setBackground(roundBackground(backgroundColor, 0, 12));
        icon.setContentDescription(null);
        return icon;
    }

    private GradientDrawable roundBackground(int fill, int stroke, int radius) {
        GradientDrawable drawable = new GradientDrawable();
        drawable.setColor(fill);
        drawable.setCornerRadius(dp(radius));
        if (stroke != 0) {
            drawable.setStroke(dp(1), stroke);
        }
        return drawable;
    }

    private GradientDrawable circleBackground(int fill) {
        GradientDrawable drawable = new GradientDrawable();
        drawable.setShape(GradientDrawable.OVAL);
        drawable.setColor(fill);
        return drawable;
    }

    private int withAlpha(int color, int alpha) {
        return Color.argb(alpha, Color.red(color), Color.green(color), Color.blue(color));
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
        label.setTextColor(primary);
        label.setTypeface(Typeface.create("sans-serif-medium", Typeface.NORMAL));
        label.setLetterSpacing(0.1f);
        label.setGravity(Gravity.CENTER_VERTICAL);
        return label;
    }

    private TextView heading(String text, int size) {
        TextView view = body(text, size);
        view.setTextColor(onSurface);
        view.setTypeface(Typeface.create("sans-serif-medium", Typeface.NORMAL));
        return view;
    }

    private TextView body(String text, int size) {
        TextView view = new TextView(this);
        view.setText(text);
        view.setTextColor(onSurfaceVariant);
        view.setTextSize(size);
        view.setIncludeFontPadding(false);
        return view;
    }

    private LinearLayout.LayoutParams fullWidthParams() {
        return new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT,
                ViewGroup.LayoutParams.WRAP_CONTENT
        );
    }

    private LinearLayout.LayoutParams weightedButtonParams(int rightMargin) {
        LinearLayout.LayoutParams params = new LinearLayout.LayoutParams(0, dp(52), 1f);
        params.rightMargin = dp(rightMargin);
        return params;
    }

    private void addGap(LinearLayout parent, int height) {
        parent.addView(new View(this), new LinearLayout.LayoutParams(1, dp(height)));
    }

    private int dp(int value) {
        return Math.round(value * getResources().getDisplayMetrics().density);
    }

    private int systemBarHeight(String resourceName) {
        int resourceId = getResources().getIdentifier(resourceName, "dimen", "android");
        return resourceId == 0 ? 0 : getResources().getDimensionPixelSize(resourceId);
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
