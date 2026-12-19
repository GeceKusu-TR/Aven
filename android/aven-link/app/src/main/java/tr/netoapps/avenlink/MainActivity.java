package tr.netoapps.avenlink;

import android.animation.ObjectAnimator;
import android.Manifest;
import android.app.Activity;
import android.app.AlertDialog;
import android.app.ActivityManager;
import android.app.DownloadManager;
import android.content.Intent;
import android.content.IntentFilter;
import android.content.SharedPreferences;
import android.content.pm.PackageManager;
import android.content.res.ColorStateList;
import android.content.res.Configuration;
import android.graphics.Color;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.database.Cursor;
import android.media.MediaPlayer;
import android.net.Uri;
import android.os.Build;
import android.os.BatteryManager;
import android.os.Bundle;
import android.os.Environment;
import android.os.Handler;
import android.os.Looper;
import android.provider.Settings;
import android.speech.RecognitionListener;
import android.speech.RecognizerIntent;
import android.speech.SpeechRecognizer;
import android.speech.tts.TextToSpeech;
import android.text.InputType;
import android.view.Gravity;
import android.view.KeyEvent;
import android.view.MotionEvent;
import android.view.View;
import android.view.ViewGroup;
import android.view.WindowInsets;
import android.view.WindowManager;
import android.view.inputmethod.InputMethodManager;
import android.widget.EditText;
import android.widget.FrameLayout;
import android.widget.HorizontalScrollView;
import android.widget.ImageView;
import android.widget.LinearLayout;
import android.widget.ProgressBar;
import android.widget.ScrollView;
import android.widget.TextView;

import com.google.android.material.appbar.MaterialToolbar;
import com.google.android.material.button.MaterialButton;
import com.google.android.material.card.MaterialCardView;
import com.google.android.material.chip.Chip;
import com.google.android.material.color.DynamicColors;
import com.google.android.material.color.MaterialColors;
import com.google.android.material.materialswitch.MaterialSwitch;
import com.google.android.material.textfield.TextInputEditText;
import com.google.android.material.textfield.TextInputLayout;

import org.json.JSONObject;

import java.util.ArrayList;
import java.util.List;
import java.text.SimpleDateFormat;
import java.util.Date;
import java.util.Locale;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

public final class MainActivity extends Activity {
    private static final int AUDIO_PERMISSION_REQUEST = 100;
    private static final int NOTIFICATION_PERMISSION_REQUEST = 101;
    private static final int TERMUX_COMMAND_PERMISSION_REQUEST = 102;
    private static final int VOICE_PERMISSION_REQUEST = 103;
    private static final long REBUILD_GESTURE_WINDOW_MS = 1_500L;
    private static final String TERMUX_RUN_COMMAND_PERMISSION =
            "com.termux.permission.RUN_COMMAND";
    private static final int TAB_TOOLS = 1;
    private static final int TAB_CHAT = 2;
    private static final int TAB_SETTINGS = 3;
    private static final int TRAINING_SOURCE_FALLBACK_TOTAL = 4200;
    private static final String CORE_VERSION = "7.0.0";
    private static final String GITHUB_APK_URL =
            "https://github.com/GeceKusu-TR/Aven/raw/main/downloads/Aven-Link-debug.apk";
    private static final String GITHUB_CORE_URL =
            "https://github.com/GeceKusu-TR/Aven/archive/refs/heads/main.zip";
    private static final String CORE_SETTINGS_PREFERENCES = "aven_link_settings";
    private static final String PREF_MEMORY_LIMIT = "memory_limit";
    private static final String PREF_TRAINING_LIMIT = "training_limit";
    private static final String PREF_TRAINING_DELAY = "training_delay_ms";
    private static final String PREF_TRAINING_BUDGET = "training_budget_ms";
    private static final String PREF_USER_NAME = "user_name";
    private static final String PREF_DEVICE_NAME = "device_name";
    private static final String PREF_CORE_URL = "core_url";
    private static final String PREF_CORE_TOKEN = "core_token";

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
    private EditText tokenInput;
    private EditText setupUrlInput;
    private EditText setupTokenInput;
    private EditText nameInput;
    private EditText connectionNameInput;
    private EditText userNameInput;
    private EditText messageInput;
    private TextView statusText;
    private TextView toolsStatusText;
    private TextView messageStatusText;
    private TextView voiceCaptionText;
    private TextView coreControlStatusText;
    private TextView packageDownloadStatusText;
    private Chip connectionBadge;
    private LinearLayout toolsStatusPill;
    private View toolsStatusDot;
    private TextView toolsStatusBadge;
    private ObjectAnimator statusPulse;
    private FrameLayout tabContent;
    private LinearLayout bottomNavigation;
    private MaterialToolbar topBar;
    private View toolsTab;
    private View chatTab;
    private View settingsTab;
    private View deviceDashboard;
    private View musicPanel;
    private FrameLayout toolsContent;
    private LinearLayout chatThread;
    private LinearLayout chatSuggestions;
    private View chatSuggestionsContainer;
    private LinearLayout musicQueue;
    private TextView musicTrackTitle;
    private TextView musicTrackArtist;
    private LinearLayout toolsNavItem;
    private LinearLayout chatNavItem;
    private LinearLayout settingsNavItem;
    private EditText memoryLimitInput;
    private EditText trainingLimitInput;
    private EditText trainingDelayInput;
    private EditText trainingBudgetInput;
    private ScrollView chatScroll;
    private View typingBubble;
    private ObjectAnimator typingPulse;
    private SpeechRecognizer speechRecognizer;
    private TextToSpeech textToSpeech;
    private MaterialButton voiceButton;
    private boolean voiceListening;
    private boolean speechOutputReady;
    private ExecutorService executor;
    private Handler mainHandler;
    private SharedPreferences coreSettingsPreferences;
    private int restartAttempts;
    private MediaLibrary media;
    private String pendingTermuxPath;
    private String[] pendingTermuxArguments;
    private String assistantName = "Aven";
    private String userName = "Sen";
    private String modeLabel = "VERIFIED MODE";
    private int activeTabIndex;
    private int lastVolumeKeyCode = KeyEvent.KEYCODE_UNKNOWN;
    private long lastVolumeKeyAt;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        DynamicColors.applyToActivityIfAvailable(this);
        super.onCreate(savedInstanceState);
        coreSettingsPreferences = getSharedPreferences(
                CORE_SETTINGS_PREFERENCES,
                MODE_PRIVATE
        );
        resolveThemeColors();
        getWindow().setSoftInputMode(
                WindowManager.LayoutParams.SOFT_INPUT_ADJUST_RESIZE
                        | WindowManager.LayoutParams.SOFT_INPUT_STATE_ALWAYS_HIDDEN
        );
        getWindow().setStatusBarColor(background);
        getWindow().setNavigationBarColor(surface);
        executor = Executors.newSingleThreadExecutor();
        mainHandler = new Handler(Looper.getMainLooper());
        media = new MediaLibrary(this);
        initializeSpeechOutput();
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

        tabContent = new FrameLayout(this);
        tabContent.setBackgroundColor(background);
        root.addView(tabContent, new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, 0, 1f
        ));

        bottomNavigation = buildTabBar();
        root.addView(bottomNavigation, new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, dp(88)
        ));

        toolsTab = buildToolsTab();
        chatTab = buildChatTab();
        settingsTab = buildSettingsTab();
        showTab(0);
        updateNavigationSelection(TAB_TOOLS);
        root.setOnApplyWindowInsetsListener((view, insets) -> {
            int imeBottom = 0;
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.R) {
                imeBottom = insets.getInsets(WindowInsets.Type.ime()).bottom;
            }
            if (imeBottom > 0 && bottomNavigation != null) {
                imeBottom = Math.max(0, imeBottom - bottomNavigation.getHeight());
            }
            tabContent.setPadding(0, 0, 0, imeBottom);
            return insets;
        });
        root.post(root::requestApplyInsets);
        return root;
    }

    private View buildToolsTab() {
        toolsContent = new FrameLayout(this);
        deviceDashboard = buildDeviceDashboard();
        musicPanel = buildMusicPanel();
        musicPanel.setVisibility(View.GONE);
        toolsContent.addView(deviceDashboard, frameMatchParams());
        toolsContent.addView(musicPanel, frameMatchParams());
        return toolsContent;
    }

    private View buildChatTab() {
        return buildReferenceChat();
    }

    private View buildSettingsTab() {
        return buildReferenceSettings();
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

    private LinearLayout buildTabBar() {
        LinearLayout navigation = row();
        navigation.setBackgroundColor(withAlpha(surface, 238));
        navigation.setElevation(dp(8));
        navigation.setGravity(Gravity.CENTER_VERTICAL);
        navigation.setPadding(dp(12), dp(6), dp(12), dp(6));

        toolsNavItem = navigationItem(
                TAB_TOOLS, "Cihaz araçları", R.drawable.ic_device_link
        );
        chatNavItem = navigationItem(TAB_CHAT, "Sohbet", R.drawable.ic_chat_bubble);
        settingsNavItem = navigationItem(TAB_SETTINGS, "Ayarlar", R.drawable.ic_settings);
        navigation.addView(toolsNavItem, new LinearLayout.LayoutParams(0, dp(72), 1f));
        navigation.addView(chatNavItem, new LinearLayout.LayoutParams(0, dp(72), 1f));
        navigation.addView(settingsNavItem, new LinearLayout.LayoutParams(0, dp(72), 1f));
        return navigation;
    }

    private LinearLayout navigationItem(int itemId, String label, int iconResource) {
        LinearLayout item = column();
        item.setGravity(Gravity.CENTER);
        item.setPadding(dp(8), dp(4), dp(8), dp(4));
        item.setClickable(true);
        item.setFocusable(true);
        item.setContentDescription(label);
        item.setOnClickListener(view -> selectTab(itemId));

        ImageView icon = iconView(iconResource, dp(26), Color.TRANSPARENT, dp(1));
        icon.setLayoutParams(new LinearLayout.LayoutParams(dp(26), dp(26)));
        TextView labelView = body(label, 12);
        labelView.setGravity(Gravity.CENTER);
        labelView.setSingleLine(true);
        labelView.setTypeface(Typeface.create("sans-serif-medium", Typeface.NORMAL));
        labelView.setPadding(0, dp(4), 0, 0);
        item.addView(icon);
        item.addView(labelView, new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, dp(26)
        ));
        return item;
    }

    private void updateNavigationSelection(int selectedId) {
        updateNavigationItem(toolsNavItem, selectedId == TAB_TOOLS);
        updateNavigationItem(chatNavItem, selectedId == TAB_CHAT);
        updateNavigationItem(settingsNavItem, selectedId == TAB_SETTINGS);
    }

    private void updateNavigationItem(View item, boolean selected) {
        if (!(item instanceof ViewGroup)) {
            return;
        }
        item.setBackground(roundBackground(
                selected ? primaryContainer : Color.TRANSPARENT,
                0,
                20
        ));
        ViewGroup group = (ViewGroup) item;
        View icon = group.getChildAt(0);
        View label = group.getChildAt(1);
        if (icon instanceof ImageView) {
            ((ImageView) icon).setImageTintList(ColorStateList.valueOf(
                    selected ? onPrimaryContainer : onSurfaceVariant
            ));
        }
        if (label instanceof TextView) {
            ((TextView) label).setTextColor(selected ? onPrimaryContainer : onSurfaceVariant);
        }
    }

    private void showTab(int index) {
        if (tabContent == null) {
            return;
        }
        View selected = index == 1 ? chatTab : index == 2 ? settingsTab : toolsTab;
        if (selected == null) {
            return;
        }
        if (index != 1) {
            hideChatKeyboard();
        }
        tabContent.removeAllViews();
        tabContent.addView(selected, new FrameLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT,
                ViewGroup.LayoutParams.MATCH_PARENT
        ));
        if (index == 1) {
            requestChatSurfaceFocus();
            animateChatTab(selected);
        }
        if (topBar != null) {
            activeTabIndex = index;
            updateTopBarSubtitle();
        }
        updateNavigationSelection(index == 0 ? TAB_TOOLS : index == 1 ? TAB_CHAT : TAB_SETTINGS);
    }

    private MaterialToolbar buildTopBar() {
        topBar = new MaterialToolbar(this);
        topBar.setTitle("Aven Link");
        topBar.setSubtitle("");
        topBar.setTitleTextColor(onSurface);
        topBar.setSubtitleTextColor(onSurfaceVariant);
        topBar.setBackgroundColor(background);
        topBar.setContentInsetsRelative(dp(16), dp(16));
        return topBar;
    }

    private void updateTopBarSubtitle() {
        if (topBar == null) {
            return;
        }
        String base = activeTabIndex == 0 ? "" : activeTabIndex == 1 ? "Sohbet" : "Ayarlar";
        if ("REBUILD MODE".equalsIgnoreCase(modeLabel)) {
            base = base.length() == 0 ? "REBUILD MODE" : base + " · REBUILD MODE";
        }
        topBar.setSubtitle(base);
    }

    private void applyMode(JSONObject payload) {
        if (payload == null) {
            return;
        }
        String candidate = payload.optString("mode_label", "").trim();
        if (candidate.length() > 0) {
            modeLabel = candidate;
            updateTopBarSubtitle();
        }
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
        setupUrlInput = urlField.getEditText();
        panel.addView(urlField, fullWidthParams());
        addGap(panel, 10);
        TextInputLayout tokenField = field("Aven Core tokenı", "Yerel bağlantıda boş", false);
        setupTokenInput = tokenField.getEditText();
        tokenField.setEndIconMode(TextInputLayout.END_ICON_PASSWORD_TOGGLE);
        setupTokenInput.setInputType(
                InputType.TYPE_CLASS_TEXT
                        | InputType.TYPE_TEXT_VARIATION_PASSWORD
        );
        panel.addView(tokenField, fullWidthParams());
        addGap(panel, 10);

        TextInputLayout nameField = field("Cihaz adı", "Telefon adı", false);
        connectionNameInput = nameField.getEditText();
        connectionNameInput.setText(phoneIdentityName());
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

    private View buildDeviceDashboard() {
        ScrollView scroll = new ScrollView(this);
        scroll.setFillViewport(true);
        scroll.setClipToPadding(false);
        scroll.setBackgroundColor(background);

        LinearLayout content = column();
        content.setPadding(dp(16), dp(16), dp(16), dp(28));
        content.addView(heading("Cihaz araçları", 25));
        addGap(content, 18);

        MaterialCardView coreCard = panelCard();
        coreCard.setOnClickListener(view -> selectTab(TAB_SETTINGS));
        LinearLayout coreContent = column();
        coreContent.setPadding(dp(16), dp(16), dp(16), dp(16));
        LinearLayout coreRow = row();
        coreRow.setGravity(Gravity.CENTER_VERTICAL);
        coreRow.addView(iconView(
                R.drawable.ic_device_link, dp(48), surfaceVariant, dp(11)
        ), new LinearLayout.LayoutParams(dp(48), dp(48)));

        LinearLayout coreStack = column();
        coreStack.setPadding(dp(14), 0, dp(8), 0);
        coreStack.addView(heading("Aven Core", 18));
        coreStack.addView(body("Cihaz köprüsü", 13));
        toolsStatusPill = statusPill("KAPALI", false);
        coreRow.addView(coreStack, new LinearLayout.LayoutParams(0, -2, 1f));
        coreRow.addView(toolsStatusPill, new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.WRAP_CONTENT, dp(34)
        ));
        ImageView coreChevron = iconView(
                R.drawable.ic_chevron_right, dp(28), Color.TRANSPARENT, dp(3)
        );
        coreChevron.setImageTintList(ColorStateList.valueOf(onSurfaceVariant));
        coreRow.addView(coreChevron, new LinearLayout.LayoutParams(dp(28), dp(28)));
        coreContent.addView(coreRow);
        coreCard.addView(coreContent, fullWidthParams());
        content.addView(coreCard, fullWidthParams());

        toolsStatusText = body("Aven Core bağlantısı kapalı.", 13);
        toolsStatusText.setTextColor(onSurfaceVariant);
        toolsStatusText.setPadding(dp(4), dp(12), dp(4), 0);
        content.addView(toolsStatusText);
        addGap(content, 18);

        MaterialCardView metricsCard = panelCard();
        LinearLayout metrics = cardContent(metricsCard);
        int battery = batteryPercent();
        metrics.addView(metricRow(
                "Pil", "%" + battery + " · Yerel cihaz", battery, R.drawable.ic_battery, true
        ));
        metrics.addView(divider());
        int memory = memoryPercent();
        metrics.addView(metricRow(
                "Bellek", memoryDetail(), memory, R.drawable.ic_memory, true
        ));
        metrics.addView(divider());
        metrics.addView(metricRow(
                "Ağ", "Yerel kanal · 127.0.0.1", 0, R.drawable.ic_wifi, false
        ));
        content.addView(metricsCard, fullWidthParams());
        addGap(content, 18);

        MaterialCardView musicCard = panelCard();
        musicCard.setOnClickListener(view -> {
            showMusicPanel();
            listMusic();
        });
        LinearLayout musicContent = row();
        musicContent.setGravity(Gravity.CENTER_VERTICAL);
        musicContent.setPadding(dp(16), dp(12), dp(14), dp(12));
        musicContent.addView(iconView(
                R.drawable.ic_music_note, dp(44), surfaceVariant, dp(10)
        ), new LinearLayout.LayoutParams(dp(44), dp(44)));
        LinearLayout musicStack = column();
        musicStack.setPadding(dp(14), 0, dp(8), 0);
        musicStack.addView(heading("Müzik", 17));
        musicStack.addView(body("Listeyi görüntüle ve kontrol et", 13));
        musicContent.addView(musicStack, new LinearLayout.LayoutParams(0, -2, 1f));
        ImageView musicChevron = iconView(
                R.drawable.ic_chevron_right, dp(28), Color.TRANSPARENT, dp(3)
        );
        musicChevron.setImageTintList(ColorStateList.valueOf(onSurfaceVariant));
        musicContent.addView(musicChevron, new LinearLayout.LayoutParams(dp(28), dp(28)));
        musicCard.addView(musicContent, new ViewGroup.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, dp(70)
        ));
        content.addView(musicCard, fullWidthParams());

        scroll.addView(content, new ScrollView.LayoutParams(
                ScrollView.LayoutParams.MATCH_PARENT,
                ScrollView.LayoutParams.WRAP_CONTENT
        ));
        return scroll;
    }

    private View buildReferenceChat() {
        LinearLayout root = column();
        root.setBackgroundColor(background);
        root.setPadding(dp(16), dp(8), dp(16), dp(10));
        root.setFocusableInTouchMode(true);

        LinearLayout header = row();
        header.setGravity(Gravity.CENTER_VERTICAL);
        header.addView(iconView(
                R.drawable.ic_chat_bubble, dp(40), surfaceVariant, dp(10)
        ), new LinearLayout.LayoutParams(dp(40), dp(40)));
        LinearLayout titleStack = column();
        titleStack.setPadding(dp(10), 0, dp(6), 0);
        titleStack.addView(heading("Aven sohbeti", 19));
        titleStack.addView(body("Yerel Core ile doğrudan konuş", 12));
        header.addView(titleStack, new LinearLayout.LayoutParams(0, -2, 1f));
        MaterialButton clear = actionButton("Temizle", false);
        clear.setMinWidth(0);
        clear.setMinHeight(dp(40));
        clear.setContentDescription("Sohbeti temizle");
        clear.setPadding(dp(10), 0, dp(10), 0);
        header.addView(clear, new LinearLayout.LayoutParams(dp(88), dp(40)));
        root.addView(header, fullWidthParams());

        LinearLayout statusRow = row();
        statusRow.setGravity(Gravity.CENTER_VERTICAL);
        statusRow.setPadding(dp(2), dp(9), dp(2), 0);
        View statusDot = new View(this);
        statusDot.setBackground(circleBackground(onSurfaceVariant));
        statusRow.addView(statusDot, new LinearLayout.LayoutParams(dp(7), dp(7)));
        messageStatusText = body("Core bağlantısı bekleniyor", 12);
        messageStatusText.setTextColor(onSurfaceVariant);
        messageStatusText.setPadding(dp(8), 0, 0, 0);
        statusRow.addView(messageStatusText, new LinearLayout.LayoutParams(0, -2, 1f));
        root.addView(statusRow, fullWidthParams());

        voiceCaptionText = body("Altyazı hazır. Mikrofonla konuşabilirsin.", 11);
        voiceCaptionText.setTextColor(onSurfaceVariant);
        voiceCaptionText.setMaxLines(3);
        voiceCaptionText.setPadding(dp(2), dp(5), dp(2), 0);
        root.addView(voiceCaptionText, fullWidthParams());

        chatScroll = new ScrollView(this);
        chatScroll.setFillViewport(true);
        chatScroll.setClipToPadding(false);
        chatScroll.setBackgroundColor(background);
        chatThread = column();
        chatThread.setGravity(Gravity.BOTTOM);
        chatThread.setPadding(dp(2), dp(12), dp(2), dp(8));
        chatScroll.addView(chatThread, new ScrollView.LayoutParams(
                ScrollView.LayoutParams.MATCH_PARENT,
                ScrollView.LayoutParams.MATCH_PARENT
        ));
        LinearLayout.LayoutParams transcriptParams = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, 0, 1f
        );
        transcriptParams.topMargin = dp(4);
        transcriptParams.bottomMargin = dp(6);
        root.addView(chatScroll, transcriptParams);

        appendChatBubble(
                assistantName,
                "Merhaba. Buradayım; konuşmayı bu ekrandan sürdürebiliriz.",
                false
        );

        HorizontalScrollView suggestionsScroll = new HorizontalScrollView(this);
        suggestionsScroll.setHorizontalScrollBarEnabled(false);
        chatSuggestions = row();
        chatSuggestions.setGravity(Gravity.CENTER_VERTICAL);
        MaterialButton deviceSuggestion = chatSuggestion("Cihaz durumunu göster");
        MaterialButton capabilitySuggestion = chatSuggestion("Aven ne yapabilir?");
        chatSuggestions.addView(deviceSuggestion, new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.WRAP_CONTENT, dp(38)
        ));
        LinearLayout.LayoutParams capabilityParams = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.WRAP_CONTENT, dp(38)
        );
        capabilityParams.leftMargin = dp(8);
        chatSuggestions.addView(capabilitySuggestion, capabilityParams);
        suggestionsScroll.addView(chatSuggestions, new ViewGroup.LayoutParams(
                ViewGroup.LayoutParams.WRAP_CONTENT, dp(42)
        ));
        chatSuggestionsContainer = suggestionsScroll;
        chatThread.addView(chatSuggestionsContainer, fullWidthParams());

        MaterialCardView composerCard = panelCard();
        composerCard.setCardBackgroundColor(surface);
        composerCard.setRadius(dp(24));
        LinearLayout composer = row();
        composer.setGravity(Gravity.CENTER_VERTICAL);
        composer.setPadding(dp(6), dp(4), dp(6), dp(4));
        TextInputLayout messageField = field("Mesaj yaz", "", false);
        messageInput = messageField.getEditText();
        messageInput.setSingleLine(false);
        messageInput.setMinLines(1);
        messageInput.setMaxLines(5);
        messageInput.setGravity(Gravity.TOP | Gravity.START);
        messageInput.setPadding(dp(14), dp(10), dp(14), dp(10));
        messageInput.setInputType(
                InputType.TYPE_CLASS_TEXT
                        | InputType.TYPE_TEXT_FLAG_CAP_SENTENCES
                        | InputType.TYPE_TEXT_FLAG_MULTI_LINE
        );
        messageInput.getLayoutParams().height = ViewGroup.LayoutParams.WRAP_CONTENT;
        messageInput.setMinHeight(dp(52));
        messageField.setHint("Mesaj yaz...");
        messageField.setEndIconMode(TextInputLayout.END_ICON_CLEAR_TEXT);
        messageInput.setFocusableInTouchMode(false);
        messageInput.setShowSoftInputOnFocus(false);
        messageInput.setOnTouchListener((view, event) -> {
            if (event.getAction() == MotionEvent.ACTION_DOWN) {
                focusChatInput();
            }
            return false;
        });
        messageField.setOnClickListener(view -> focusChatInput());
        composer.addView(messageField, new LinearLayout.LayoutParams(0, -2, 1f));
        addHorizontalGap(composer, 8);
        voiceButton = iconButton(R.drawable.ic_mic, false);
        voiceButton.setContentDescription("Sesli konuşmayı başlat");
        voiceButton.setOnClickListener(view -> toggleVoiceInput());
        composer.addView(voiceButton, new LinearLayout.LayoutParams(dp(52), dp(52)));
        addHorizontalGap(composer, 6);
        MaterialButton send = iconButton(R.drawable.ic_send, true);
        send.setContentDescription("Mesaj gönder");
        composer.addView(send, new LinearLayout.LayoutParams(dp(52), dp(52)));
        composerCard.addView(composer, new ViewGroup.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT,
                ViewGroup.LayoutParams.WRAP_CONTENT
        ));
        root.addView(composerCard, fullWidthParams());

        clear.setOnClickListener(view -> clearChat());
        send.setOnClickListener(view -> sendMessage());
        root.setOnClickListener(view -> root.requestFocus());
        root.requestFocus();
        return root;
    }

    private View buildReferenceSettings() {
        ScrollView scroll = new ScrollView(this);
        scroll.setFillViewport(true);
        scroll.setClipToPadding(false);
        scroll.setBackgroundColor(background);

        LinearLayout content = column();
        content.setPadding(dp(16), dp(16), dp(16), dp(28));
        content.addView(sectionLabel("Genel"));
        addGap(content, 8);

        TextInputLayout userNameField = field("Kullanıcı adı", "Telefon adı", false);
        userNameInput = userNameField.getEditText();
        content.addView(userNameField, fullWidthParams());
        content.addView(body(
                "Varsayılan olarak telefonun Android cihaz adı kullanılır; istediğinde değiştirebilirsin.",
                12
        ), fullWidthParams());
        addGap(content, 8);
        MaterialButton saveUserName = actionButton(
                "Kullanıcı adını kaydet", false, R.drawable.ic_settings
        );
        content.addView(saveUserName, fullWidthParams());
        addGap(content, 14);

        TextInputLayout nameField = field("Cihaz adı", "Aven Core", false);
        nameInput = nameField.getEditText();
        nameInput.setText(phoneIdentityName());
        content.addView(nameField, fullWidthParams());
        content.addView(divider());

        content.addView(sectionLabel("Bağlantı"));
        addGap(content, 8);
        TextInputLayout urlField = field("Sunucu URL'si", "http://127.0.0.1:8765", false);
        urlInput = urlField.getEditText();
        content.addView(urlField, fullWidthParams());
        addGap(content, 12);
        TextInputLayout tokenField = field("Aven Core erişim tokenı", "Yerel bağlantıda boş bırakın", false);
        tokenInput = tokenField.getEditText();
        tokenField.setEndIconMode(TextInputLayout.END_ICON_PASSWORD_TOGGLE);
        tokenInput.setInputType(
                InputType.TYPE_CLASS_TEXT
                        | InputType.TYPE_TEXT_VARIATION_PASSWORD
        );
        content.addView(tokenField, fullWidthParams());
        addGap(content, 12);

        LinearLayout connectionRow = row();
        connectionRow.setGravity(Gravity.CENTER_VERTICAL);
        connectionBadge = badge("KAPALI", onSurfaceVariant, surfaceVariant);
        connectionRow.addView(connectionBadge, new LinearLayout.LayoutParams(0, dp(32), 1f));
        MaterialButton connect = actionButton("Bağlan", true, R.drawable.ic_device_link);
        connectionRow.addView(connect, new LinearLayout.LayoutParams(dp(128), dp(48)));
        content.addView(connectionRow, fullWidthParams());
        addGap(content, 8);

        statusText = body("Bağlantı kapalı. Termux'ta önce aven serve çalışmalı.", 13);
        statusText.setTextColor(onSurfaceVariant);
        content.addView(statusText, fullWidthParams());
        addGap(content, 8);
        MaterialButton startTermux = actionButton("Core'u Termux'ta başlat", false, R.drawable.ic_device_link);
        content.addView(startTermux, fullWidthParams());
        content.addView(divider());

        content.addView(sectionLabel("Aven hafızası ve eğitim"));
        addGap(content, 6);
        content.addView(body(
                "Bu ayarlar telefondan Aven Core'a gönderilir. Kayıtlar cihazdaki SQLite hafızasında kalır.",
                13
        ), fullWidthParams());
        addGap(content, 10);

        TextInputLayout memoryField = field("Öğrenme kayıt limiti", "100000", false);
        memoryLimitInput = memoryField.getEditText();
        memoryLimitInput.setInputType(InputType.TYPE_CLASS_NUMBER);
        content.addView(memoryField, fullWidthParams());
        addGap(content, 8);

        TextInputLayout trainingLimitField = field("Eğitim kayıt limiti", "4200", false);
        trainingLimitInput = trainingLimitField.getEditText();
        trainingLimitInput.setInputType(InputType.TYPE_CLASS_NUMBER);
        content.addView(trainingLimitField, fullWidthParams());
        addGap(content, 8);

        LinearLayout trainingTiming = row();
        TextInputLayout delayField = field("Gecikme (ms)", "250", false);
        trainingDelayInput = delayField.getEditText();
        trainingDelayInput.setInputType(InputType.TYPE_CLASS_NUMBER);
        trainingTiming.addView(delayField, new LinearLayout.LayoutParams(0, -2, 1f));
        addHorizontalGap(trainingTiming, 8);
        TextInputLayout budgetField = field("CPU bütçesi (ms)", "2", false);
        trainingBudgetInput = budgetField.getEditText();
        trainingBudgetInput.setInputType(
                InputType.TYPE_CLASS_NUMBER | InputType.TYPE_NUMBER_FLAG_DECIMAL
        );
        trainingTiming.addView(budgetField, new LinearLayout.LayoutParams(0, -2, 1f));
        content.addView(trainingTiming, fullWidthParams());
        addGap(content, 10);

        coreControlStatusText = body("Core ayarları henüz okunmadı.", 13);
        coreControlStatusText.setTextColor(onSurfaceVariant);
        content.addView(coreControlStatusText, fullWidthParams());
        addGap(content, 10);

        LinearLayout controlActions = row();
        MaterialButton saveControl = actionButton("Kaydet", false, R.drawable.ic_settings);
        MaterialButton refreshControl = actionButton("Durumu yenile", false);
        controlActions.addView(saveControl, new LinearLayout.LayoutParams(0, dp(48), 1f));
        addHorizontalGap(controlActions, 8);
        controlActions.addView(refreshControl, new LinearLayout.LayoutParams(0, dp(48), 1f));
        content.addView(controlActions, fullWidthParams());
        addGap(content, 8);

        LinearLayout trainingActions = row();
        MaterialButton startTraining = actionButton("Eğitimi başlat", true);
        MaterialButton stopTraining = actionButton("Durdur", false);
        trainingActions.addView(startTraining, new LinearLayout.LayoutParams(0, dp(48), 1f));
        addHorizontalGap(trainingActions, 8);
        trainingActions.addView(stopTraining, new LinearLayout.LayoutParams(0, dp(48), 1f));
        content.addView(trainingActions, fullWidthParams());
        addGap(content, 8);

        MaterialButton restartCore = actionButton("Aven Core'u yeniden başlat", false);
        content.addView(restartCore, fullWidthParams());
        addGap(content, 8);
        MaterialButton updateCore = actionButton("GitHub'dan güncelle", false, R.drawable.ic_settings);
        content.addView(updateCore, fullWidthParams());
        addGap(content, 18);

        content.addView(sectionLabel("GitHub paket merkezi"));
        addGap(content, 6);
        TextView packageInfo = body(
                "Aven Link, GitHub'dan doğrudan APK veya kaynak paketi indirebilir. "
                        + "APK, Android'in kendi kurucusunu açar. Kaynak paket Python Core'dur; "
                        + "Android'de çalıştırmak için Termux veya PC gerekir.",
                13
        );
        packageInfo.setTextColor(onSurfaceVariant);
        content.addView(packageInfo, fullWidthParams());
        addGap(content, 10);

        MaterialButton downloadApk = actionButton(
                "Aven Link APK'sını indir",
                true,
                R.drawable.ic_device_link
        );
        content.addView(downloadApk, fullWidthParams());
        addGap(content, 8);

        MaterialButton downloadCore = actionButton(
                "Aven kaynak paketini indir",
                false,
                R.drawable.ic_settings
        );
        content.addView(downloadCore, fullWidthParams());
        addGap(content, 8);

        packageDownloadStatusText = body("GitHub indirme durumu hazır.", 13);
        packageDownloadStatusText.setTextColor(onSurfaceVariant);
        content.addView(packageDownloadStatusText, fullWidthParams());
        addGap(content, 12);
        content.addView(divider());

        MaterialSwitch backgroundSwitch = settingSwitch(
                "Arka planda bağlantı",
                "Uygulama kapalıyken de bağlı kalır",
                R.drawable.ic_device_link,
                false
        );
        backgroundSwitch.setOnCheckedChangeListener((button, checked) -> {
            if (checked) {
                connect();
            } else {
                LinkService.stop(this);
            }
        });
        content.addView(backgroundSwitch.getTag() instanceof View
                ? (View) backgroundSwitch.getTag() : backgroundSwitch, fullWidthParams());
        content.addView(divider());

        MaterialSwitch notificationsSwitch = settingSwitch(
                "Bildirimler",
                "Bağlantı, cihaz durumu ve müzik bildirimleri",
                R.drawable.ic_settings,
                false
        );
        notificationsSwitch.setOnCheckedChangeListener((button, checked) -> {
            if (checked) {
                requestNotificationPermission();
            }
        });
        content.addView(notificationsSwitch.getTag() instanceof View
                ? (View) notificationsSwitch.getTag() : notificationsSwitch, fullWidthParams());
        content.addView(divider());

        content.addView(settingRow(
                "Aven Core sürümü", CORE_VERSION, R.drawable.ic_device_link
        ), fullWidthParams());
        addGap(content, 18);
        content.addView(sectionLabel("Ayarlar / Aven kurulum ipucu"));
        addGap(content, 8);
        MaterialButton setup = actionButton("Kurulum yönergesini göster", false);
        content.addView(setup, fullWidthParams());
        TextView setupHint = body(
                "Termux'u aç ve şu sırayla çalıştır:\n\n"
                        + "pkg update -y && pkg install -y curl\n"
                        + "curl -fsSL https://raw.githubusercontent.com/GeceKusu-TR/Aven/main/quick_install.sh | bash\n\n"
                        + "Kurulum bitince: aven serve",
                13
        );
        setupHint.setTextColor(onSurface);
        setupHint.setPadding(dp(14), dp(14), dp(14), dp(14));
        setupHint.setBackground(roundBackground(surfaceVariant, outline, 16));
        setupHint.setVisibility(View.GONE);
        content.addView(setupHint, fullWidthParams());
        setup.setOnClickListener(view -> setupHint.setVisibility(
                setupHint.getVisibility() == View.VISIBLE ? View.GONE : View.VISIBLE
        ));

        saveControl.setOnClickListener(view -> saveCoreControl());
        saveUserName.setOnClickListener(view -> saveUserName());
        refreshControl.setOnClickListener(view -> refreshCoreControl());
        startTraining.setOnClickListener(view -> startCoreTraining());
        stopTraining.setOnClickListener(view -> stopCoreTraining());
        restartCore.setOnClickListener(view -> restartCore());
        startTermux.setOnClickListener(view -> startCoreInTermux());
        updateCore.setOnClickListener(view -> updateCoreFromGithub());
        downloadApk.setOnClickListener(view -> downloadGithubApk());
        downloadCore.setOnClickListener(view -> downloadGithubCore());
        restoreLocalCoreSettings();

        scroll.addView(content, new ScrollView.LayoutParams(
                ScrollView.LayoutParams.MATCH_PARENT,
                ScrollView.LayoutParams.WRAP_CONTENT
        ));
        return scroll;
    }

    private View buildMusicPanel() {
        ScrollView scroll = new ScrollView(this);
        scroll.setFillViewport(true);
        scroll.setClipToPadding(false);
        scroll.setBackgroundColor(background);

        LinearLayout content = column();
        content.setPadding(dp(16), dp(16), dp(16), dp(28));
        LinearLayout titleRow = row();
        titleRow.setGravity(Gravity.CENTER_VERTICAL);
        titleRow.addView(heading("Müzik", 25), new LinearLayout.LayoutParams(0, -2, 1f));
        MaterialButton back = actionButton("Cihaz araçları", false, R.drawable.ic_chevron_right);
        back.setRotation(180f);
        titleRow.addView(back, new LinearLayout.LayoutParams(dp(170), dp(48)));
        content.addView(titleRow, fullWidthParams());
        addGap(content, 18);

        ImageView artwork = iconView(R.drawable.ic_music_note, dp(148), surfaceVariant, dp(48));
        artwork.setImageTintList(ColorStateList.valueOf(onSurface));
        LinearLayout artworkRow = row();
        artworkRow.setGravity(Gravity.CENTER);
        artworkRow.addView(artwork, new LinearLayout.LayoutParams(dp(148), dp(148)));
        content.addView(artworkRow, fullWidthParams());
        addGap(content, 16);

        musicTrackTitle = heading("Müzik bekleniyor", 20);
        musicTrackTitle.setGravity(Gravity.CENTER);
        content.addView(musicTrackTitle, fullWidthParams());
        musicTrackArtist = body("Aven", 14);
        musicTrackArtist.setGravity(Gravity.CENTER);
        content.addView(musicTrackArtist, fullWidthParams());
        addGap(content, 16);

        ProgressBar progress = progressBar(0);
        content.addView(progress, new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, dp(6)
        ));
        addGap(content, 12);

        LinearLayout controls = row();
        controls.setGravity(Gravity.CENTER);
        controls.addView(iconButton(android.R.drawable.ic_media_previous, false),
                new LinearLayout.LayoutParams(dp(56), dp(56)));
        addHorizontalGap(controls, 14);
        controls.addView(iconButton(android.R.drawable.ic_media_play, true),
                new LinearLayout.LayoutParams(dp(64), dp(64)));
        addHorizontalGap(controls, 14);
        controls.addView(iconButton(android.R.drawable.ic_media_next, false),
                new LinearLayout.LayoutParams(dp(56), dp(56)));
        content.addView(controls, fullWidthParams());
        addGap(content, 24);

        content.addView(sectionLabel("Sıradaki"));
        addGap(content, 8);
        musicQueue = column();
        musicQueue.addView(body("Müzik listesi yüklendiğinde burada görünür.", 13));
        content.addView(musicQueue, fullWidthParams());

        scroll.addView(content, new ScrollView.LayoutParams(
                ScrollView.LayoutParams.MATCH_PARENT,
                ScrollView.LayoutParams.WRAP_CONTENT
        ));
        return scroll;
    }

    private void showMusicPanel() {
        if (deviceDashboard != null) {
            deviceDashboard.setVisibility(View.GONE);
        }
        if (musicPanel != null) {
            musicPanel.setVisibility(View.VISIBLE);
        }
    }

    private void showDeviceDashboard() {
        if (musicPanel != null) {
            musicPanel.setVisibility(View.GONE);
        }
        if (deviceDashboard != null) {
            deviceDashboard.setVisibility(View.VISIBLE);
        }
    }

    private FrameLayout.LayoutParams frameMatchParams() {
        return new FrameLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT,
                ViewGroup.LayoutParams.MATCH_PARENT
        );
    }

    private View metricRow(
            String title,
            String detail,
            int progressValue,
            int iconResource,
            boolean showProgress
    ) {
        LinearLayout row = row();
        row.setGravity(Gravity.CENTER_VERTICAL);
        row.setMinimumHeight(dp(64));
        row.addView(iconView(iconResource, dp(34), Color.TRANSPARENT, dp(5)),
                new LinearLayout.LayoutParams(dp(34), dp(34)));
        LinearLayout stack = column();
        stack.setPadding(dp(14), 0, dp(10), 0);
        stack.addView(heading(title, 16));
        stack.addView(body(detail, 13));
        row.addView(stack, new LinearLayout.LayoutParams(0, -2, 1f));
        if (showProgress) {
            row.addView(progressBar(progressValue), new LinearLayout.LayoutParams(dp(112), dp(6)));
        } else {
            ImageView chevron = iconView(
                    R.drawable.ic_chevron_right, dp(26), Color.TRANSPARENT, dp(2)
            );
            chevron.setImageTintList(ColorStateList.valueOf(onSurfaceVariant));
            row.addView(chevron, new LinearLayout.LayoutParams(dp(26), dp(26)));
        }
        return row;
    }

    private View divider() {
        View divider = new View(this);
        divider.setBackgroundColor(outline);
        LinearLayout.LayoutParams params = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, dp(1)
        );
        params.topMargin = dp(4);
        params.bottomMargin = dp(4);
        divider.setLayoutParams(params);
        return divider;
    }

    private ProgressBar progressBar(int value) {
        ProgressBar progress = new ProgressBar(this, null, android.R.attr.progressBarStyleHorizontal);
        progress.setMax(100);
        progress.setProgress(Math.max(0, Math.min(100, value)));
        progress.setIndeterminate(false);
        progress.setProgressTintList(ColorStateList.valueOf(primary));
        progress.setProgressBackgroundTintList(ColorStateList.valueOf(surfaceVariant));
        progress.setScaleY(0.55f);
        return progress;
    }

    private int batteryPercent() {
        Intent battery = registerReceiver(null, new IntentFilter(Intent.ACTION_BATTERY_CHANGED));
        if (battery == null) {
            return 0;
        }
        int level = battery.getIntExtra(BatteryManager.EXTRA_LEVEL, -1);
        int scale = battery.getIntExtra(BatteryManager.EXTRA_SCALE, -1);
        if (level < 0 || scale <= 0) {
            return 0;
        }
        return Math.round(level * 100f / scale);
    }

    private int memoryPercent() {
        ActivityManager manager = (ActivityManager) getSystemService(ACTIVITY_SERVICE);
        if (manager == null) {
            return 0;
        }
        ActivityManager.MemoryInfo info = new ActivityManager.MemoryInfo();
        manager.getMemoryInfo(info);
        if (info.totalMem <= 0) {
            return 0;
        }
        return (int) (((info.totalMem - info.availMem) * 100L) / info.totalMem);
    }

    private String memoryDetail() {
        ActivityManager manager = (ActivityManager) getSystemService(ACTIVITY_SERVICE);
        if (manager == null) {
            return "Bellek bilgisi yok";
        }
        ActivityManager.MemoryInfo info = new ActivityManager.MemoryInfo();
        manager.getMemoryInfo(info);
        long usedMb = (info.totalMem - info.availMem) / (1024 * 1024);
        long totalMb = info.totalMem / (1024 * 1024);
        return usedMb + " MB / " + totalMb + " MB";
    }

    private MaterialSwitch settingSwitch(
            String title,
            String subtitle,
            int iconResource,
            boolean checked
    ) {
        LinearLayout row = row();
        row.setGravity(Gravity.CENTER_VERTICAL);
        row.setPadding(0, dp(8), 0, dp(8));
        row.addView(iconView(iconResource, dp(32), Color.TRANSPARENT, dp(4)),
                new LinearLayout.LayoutParams(dp(32), dp(32)));
        LinearLayout stack = column();
        stack.setPadding(dp(14), 0, dp(8), 0);
        stack.addView(heading(title, 16));
        stack.addView(body(subtitle, 13));
        row.addView(stack, new LinearLayout.LayoutParams(0, -2, 1f));
        MaterialSwitch toggle = new MaterialSwitch(this);
        toggle.setChecked(checked);
        toggle.setText("");
        toggle.setContentDescription(title);
        row.addView(toggle, new LinearLayout.LayoutParams(dp(52), dp(48)));
        toggle.setTag(row);
        return toggle;
    }

    private View settingRow(String title, String value, int iconResource) {
        LinearLayout row = row();
        row.setGravity(Gravity.CENTER_VERTICAL);
        row.setPadding(0, dp(12), 0, dp(12));
        row.addView(iconView(iconResource, dp(32), Color.TRANSPARENT, dp(4)),
                new LinearLayout.LayoutParams(dp(32), dp(32)));
        TextView label = heading(title, 16);
        label.setPadding(dp(14), 0, 0, 0);
        row.addView(label, new LinearLayout.LayoutParams(0, -2, 1f));
        TextView valueView = body(value, 14);
        valueView.setTextColor(onSurface);
        row.addView(valueView);
        return row;
    }

    private MaterialButton iconButton(int iconResource, boolean primaryButton) {
        MaterialButton button = actionButton("", primaryButton, iconResource);
        button.setCornerRadius(dp(28));
        button.setIconPadding(0);
        button.setIconGravity(MaterialButton.ICON_GRAVITY_TEXT_START);
        button.setContentDescription("Medya kontrolü");
        return button;
    }

    private void addHorizontalGap(LinearLayout parent, int width) {
        parent.addView(new View(this), new LinearLayout.LayoutParams(dp(width), 1));
    }

    private MaterialButton chatSuggestion(String label) {
        MaterialButton button = actionButton(label, false);
        button.setTextSize(12);
        button.setMinHeight(dp(38));
        button.setCornerRadius(dp(19));
        button.setPadding(dp(12), 0, dp(12), 0);
        button.setOnClickListener(view -> {
            if (messageInput == null) {
                return;
            }
            messageInput.setText(label);
            messageInput.setSelection(messageInput.length());
            focusChatInput();
        });
        return button;
    }

    private void animateChatEntry(View header, View transcript, View composer) {
        animateChatView(header, 0);
        animateChatView(transcript, 70);
        animateChatView(composer, 140);
    }

    private void animateChatTab(View chatView) {
        chatView.setAlpha(0f);
        chatView.setTranslationY(dp(8));
        chatView.animate()
                .alpha(1f)
                .translationY(0f)
                .setDuration(220)
                .setInterpolator(new android.view.animation.DecelerateInterpolator())
                .start();
    }

    private void animateChatView(View view, long delay) {
        view.setAlpha(0f);
        view.setTranslationY(dp(10));
        view.animate()
                .alpha(1f)
                .translationY(0f)
                .setStartDelay(delay)
                .setDuration(240)
                .setInterpolator(new android.view.animation.DecelerateInterpolator())
                .start();
    }

    private void animateChatMessage(View item, boolean user) {
        item.setAlpha(0f);
        item.setTranslationY(dp(user ? 8 : 12));
        item.animate()
                .alpha(1f)
                .translationY(0f)
                .setDuration(220)
                .setInterpolator(new android.view.animation.DecelerateInterpolator())
                .start();
    }

    private void startTypingAnimation(View bubble) {
        stopTypingAnimation();
        if (bubble == null) {
            return;
        }
        typingPulse = ObjectAnimator.ofFloat(bubble, "alpha", 0.55f, 1f);
        typingPulse.setDuration(700);
        typingPulse.setRepeatCount(ObjectAnimator.INFINITE);
        typingPulse.setRepeatMode(ObjectAnimator.REVERSE);
        typingPulse.start();
    }

    private void stopTypingAnimation() {
        if (typingPulse != null) {
            typingPulse.cancel();
            typingPulse = null;
        }
    }

    private View appendChatBubble(String sender, String text, boolean user) {
        if (chatThread == null) {
            return null;
        }
        MaterialCardView bubble = panelCard();
        bubble.setCardBackgroundColor(user ? primary : surface);
        bubble.setStrokeColor(Color.TRANSPARENT);
        bubble.setRadius(dp(18));
        LinearLayout bubbleContent = column();
        bubbleContent.setPadding(dp(14), dp(10), dp(14), dp(10));
        TextView author = body(sender, 11);
        author.setTextColor(user ? onPrimary : primary);
        author.setTypeface(Typeface.create("sans-serif-medium", Typeface.NORMAL));
        bubbleContent.addView(author);
        TextView message = body(text, 15);
        message.setTextColor(user ? onPrimary : onSurface);
        message.setMaxWidth((int) (getResources().getDisplayMetrics().widthPixels * 0.82f));
        bubbleContent.addView(message);
        TextView timestamp = body(
                new SimpleDateFormat("HH:mm", Locale.getDefault()).format(new Date()),
                10
        );
        timestamp.setTextColor(user ? withAlpha(onPrimary, 190) : onSurfaceVariant);
        timestamp.setGravity(Gravity.END);
        timestamp.setPadding(0, dp(6), 0, 0);
        bubbleContent.addView(timestamp);
        bubble.addView(bubbleContent, new ViewGroup.LayoutParams(
                ViewGroup.LayoutParams.WRAP_CONTENT, ViewGroup.LayoutParams.WRAP_CONTENT
        ));
        LinearLayout line = row();
        line.setGravity(user ? Gravity.END : Gravity.START);
        line.addView(bubble, new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.WRAP_CONTENT, ViewGroup.LayoutParams.WRAP_CONTENT
        ));
        LinearLayout item = column();
        item.addView(line, fullWidthParams());
        addGap(item, 10);
        chatThread.addView(item, fullWidthParams());
        animateChatMessage(item, user);
        scrollToChatBottom();
        return item;
    }

    private void clearChat() {
        if (chatThread == null) {
            return;
        }
        stopTypingAnimation();
        typingBubble = null;
        chatThread.removeAllViews();
        appendChatBubble(
                assistantName,
                "Sohbet temizlendi. Yeni mesajını yazabilirsin.",
                false
        );
        if (chatSuggestionsContainer != null) {
            chatSuggestionsContainer.setVisibility(View.VISIBLE);
            chatThread.addView(chatSuggestionsContainer, fullWidthParams());
        }
        scrollToChatBottom();
        if (messageStatusText != null) {
            messageStatusText.setText("Yeni bir konuşma başladı.");
        }
    }

    private void removeTypingBubble() {
        stopTypingAnimation();
        if (typingBubble == null || chatThread == null) {
            return;
        }
        chatThread.removeView(typingBubble);
        typingBubble = null;
    }

    private void scrollToChatBottom() {
        if (chatScroll != null) {
            chatScroll.post(() -> chatScroll.fullScroll(View.FOCUS_DOWN));
        }
    }

    private void renderMusicQueue(List<MediaLibrary.Track> tracks) {
        if (musicQueue == null) {
            return;
        }
        musicQueue.removeAllViews();
        if (tracks.isEmpty()) {
            musicQueue.addView(body("Okunabilir müzik bulunamadı.", 13));
            return;
        }
        for (int index = 0; index < tracks.size() && index < 8; index++) {
            MediaLibrary.Track track = tracks.get(index);
            LinearLayout row = row();
            row.setGravity(Gravity.CENTER_VERTICAL);
            row.setPadding(0, dp(8), 0, dp(8));
            row.addView(iconView(R.drawable.ic_music_note, dp(38), surfaceVariant, dp(8)),
                    new LinearLayout.LayoutParams(dp(38), dp(38)));
            LinearLayout stack = column();
            stack.setPadding(dp(12), 0, 0, 0);
            stack.addView(heading(track.title, 15));
            stack.addView(body(track.artist, 12));
            row.addView(stack, new LinearLayout.LayoutParams(0, -2, 1f));
            row.setOnClickListener(view -> {
                if (media.play(track.id)) {
                    musicTrackTitle.setText(track.title);
                    musicTrackArtist.setText(track.artist);
                }
            });
            musicQueue.addView(row, fullWidthParams());
            if (index < tracks.size() - 1 && index < 7) {
                musicQueue.addView(divider());
            }
        }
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
        if (itemId == TAB_CHAT) {
            showTab(1);
        } else if (itemId == TAB_SETTINGS) {
            showTab(2);
        } else {
            showTab(0);
        }
    }

    private void hideChatKeyboard() {
        if (messageInput == null) {
            return;
        }
        messageInput.clearFocus();
        messageInput.setFocusableInTouchMode(false);
        messageInput.setShowSoftInputOnFocus(false);
        InputMethodManager inputMethodManager =
                (InputMethodManager) getSystemService(INPUT_METHOD_SERVICE);
        if (inputMethodManager != null) {
            inputMethodManager.hideSoftInputFromWindow(messageInput.getWindowToken(), 0);
        }
    }

    private void focusChatInput() {
        if (messageInput == null) {
            return;
        }
        messageInput.setFocusableInTouchMode(true);
        messageInput.setShowSoftInputOnFocus(true);
        messageInput.requestFocus();
        InputMethodManager inputMethodManager =
                (InputMethodManager) getSystemService(INPUT_METHOD_SERVICE);
        if (inputMethodManager != null) {
            inputMethodManager.showSoftInput(messageInput, InputMethodManager.SHOW_IMPLICIT);
        }
    }

    private void requestChatSurfaceFocus() {
        hideChatKeyboard();
        if (chatTab != null) {
            chatTab.setFocusableInTouchMode(true);
            chatTab.requestFocus();
        }
    }

    private void connect() {
        requestNotificationPermission();
        EditText activeUrlInput = activeTabIndex == 0 ? setupUrlInput : urlInput;
        EditText activeTokenInput = activeTabIndex == 0 ? setupTokenInput : tokenInput;
        final String url = activeUrlInput == null
                ? ""
                : activeUrlInput.getText().toString().trim();
        final String token = activeTokenInput == null
                ? ""
                : activeTokenInput.getText().toString().trim();
        EditText activeNameInput = activeTabIndex == 2 ? nameInput : connectionNameInput;
        String rawDeviceName = activeNameInput == null
                ? ""
                : activeNameInput.getText().toString().trim();
        if (rawDeviceName.length() == 0) {
            rawDeviceName = phoneIdentityName();
        }
        final String name = LinkClient.normalizeName(rawDeviceName);
        coreSettingsPreferences.edit()
                .putString(PREF_DEVICE_NAME, rawDeviceName)
                .putString(PREF_CORE_URL, url)
                .putString(PREF_CORE_TOKEN, token)
                .apply();
        if (url.length() == 0) {
            statusText.setText("Core adresi gerekli: http://127.0.0.1:8765");
            return;
        }
        setConnectionState("BAĞLANIYOR", primary, primaryContainer);
        statusText.setText("Aven Core deneniyor...");
        executor.execute(() -> {
            try {
                LinkClient client = new LinkClient(url, token);
                JSONObject health = client.health();
                String remoteAssistantName = health.optString("assistant_name", "Aven");
                LinkService.start(this, url, token, name);
                runOnUiThread(() -> {
                    assistantName = remoteAssistantName;
                    if (hasRemoteUserName(health)) {
                        applyUserName(health);
                    }
                    applyMode(health);
                    setConnectionState("BAĞLI", primary, primaryContainer);
                    statusText.setText(
                            "Bağlandı: " + health.optString("name", "Aven Core")
                                    + " · " + modeLabel
                    );
                    if (toolsStatusText != null) {
                        setToolsStatus(true, "Cihaz araçları hazır.");
                    }
                    if (messageStatusText != null) {
                        messageStatusText.setText("Aven Core hazır. Mesajını yazabilirsin.");
                    }
                    refreshCoreControl();
                    if (!hasRemoteUserName(health)) {
                        syncStoredUserName(client);
                    }
                });
            } catch (Exception error) {
                runOnUiThread(() -> {
                    setConnectionState("HATA", MainActivity.this.error, errorContainer);
                    statusText.setText(connectionError(error));
                    if (coreControlStatusText != null) {
                        coreControlStatusText.setText(connectionError(error));
                    }
                    if (toolsStatusText != null) {
                        setToolsStatus(false, "Aven Core'a erişilemedi. Adresi ve aven serve durumunu kontrol et.");
                    }
                });
            }
        });
    }

    private void sendMessage() {
        sendMessage(false);
    }

    private void sendMessage(boolean speakReply) {
        if (messageInput == null) {
            return;
        }
        String text = messageInput.getText().toString().trim();
        if (text.length() == 0) {
            if (messageStatusText != null) {
                messageStatusText.setText("Mesaj boş bırakılamaz.");
            }
            return;
        }
        LinkClient client = clientFromFields();
        if (client == null) {
            return;
        }
        if (messageStatusText != null) {
            messageStatusText.setText("Aven cevaplıyor...");
        }
        if (chatSuggestionsContainer != null) {
            chatSuggestionsContainer.setVisibility(View.GONE);
        }
        appendChatBubble(userName, text, true);
        messageInput.setText("");
        typingBubble = appendChatBubble(assistantName, "Yazıyor...", false);
        startTypingAnimation(typingBubble);
        executor.execute(() -> {
            try {
                JSONObject response = client.message(LinkService.deviceId(this), text);
                runOnUiThread(() -> {
                    assistantName = response.optString("assistant_name", assistantName);
                    applyUserName(response);
                    applyMode(response);
                    removeTypingBubble();
                    String reply = response.optString("reply", "Yanıt yok.");
                    appendChatBubble(assistantName, reply, false);
                    if (messageStatusText != null) {
                        messageStatusText.setText("Aven yanıt verdi.");
                    }
                    if (speakReply) {
                        setVoiceCaption("Altyazı: " + reply);
                        speakResponse(reply);
                    }
                });
            } catch (Exception error) {
                runOnUiThread(() -> {
                    removeTypingBubble();
                    appendChatBubble(
                            assistantName,
                            "Mesaj gönderilemedi. Core bağlantısını ve aven serve durumunu kontrol et.",
                            false
                    );
                    if (messageStatusText != null) {
                        messageStatusText.setText(
                                "Mesaj gönderilemedi. Tekrar denemeye hazır."
                        );
                    }
                });
            }
        });
    }

    private void initializeSpeechOutput() {
        textToSpeech = new TextToSpeech(this, status -> {
            if (status != TextToSpeech.SUCCESS || textToSpeech == null) {
                speechOutputReady = false;
                return;
            }
            int languageStatus = textToSpeech.setLanguage(new Locale("tr", "TR"));
            speechOutputReady = languageStatus != TextToSpeech.LANG_MISSING_DATA
                    && languageStatus != TextToSpeech.LANG_NOT_SUPPORTED;
            if (!speechOutputReady && voiceCaptionText != null) {
                setVoiceCaption("Altyazı hazır; cihazda Türkçe seslendirme bulunamadı.");
            }
        });
    }

    private void toggleVoiceInput() {
        if (voiceListening) {
            stopVoiceInput();
            return;
        }
        if (checkSelfPermission(Manifest.permission.RECORD_AUDIO)
                != PackageManager.PERMISSION_GRANTED) {
            setVoiceCaption("Altyazı: Mikrofon izni isteniyor...");
            requestPermissions(
                    new String[]{Manifest.permission.RECORD_AUDIO},
                    VOICE_PERMISSION_REQUEST
            );
            return;
        }
        startVoiceInput();
    }

    private void startVoiceInput() {
        if (!SpeechRecognizer.isRecognitionAvailable(this)) {
            setVoiceCaption("Ses tanıma bu cihazda kullanılamıyor; metinle devam edebilirsin.");
            return;
        }
        if (textToSpeech != null) {
            textToSpeech.stop();
        }
        if (speechRecognizer == null) {
            speechRecognizer = SpeechRecognizer.createSpeechRecognizer(this);
            speechRecognizer.setRecognitionListener(new RecognitionListener() {
                @Override
                public void onReadyForSpeech(Bundle params) {
                    voiceListening = true;
                    updateVoiceButton();
                    setVoiceCaption("Altyazı: Dinliyorum...");
                }

                @Override
                public void onBeginningOfSpeech() {
                    setVoiceCaption("Altyazı: Dinliyorum...");
                }

                @Override
                public void onRmsChanged(float rmsdB) {
                    // The native recognizer owns the audio level; no extra polling is needed.
                }

                @Override
                public void onBufferReceived(byte[] buffer) {
                    // Partial results are enough for the live subtitle line.
                }

                @Override
                public void onEndOfSpeech() {
                    setVoiceCaption("Altyazı: Cümle işleniyor...");
                }

                @Override
                public void onError(int error) {
                    voiceListening = false;
                    updateVoiceButton();
                    setVoiceCaption("Ses alınamadı: " + speechErrorMessage(error));
                }

                @Override
                public void onResults(Bundle results) {
                    voiceListening = false;
                    updateVoiceButton();
                    String text = firstRecognition(results);
                    if (text.length() == 0) {
                        setVoiceCaption("Ses alınamadı: Anlaşılır bir cümle duyamadım.");
                        return;
                    }
                    messageInput.setText(text);
                    messageInput.setSelection(messageInput.length());
                    setVoiceCaption("Duyduğum: " + text);
                    sendMessage(true);
                }

                @Override
                public void onPartialResults(Bundle partialResults) {
                    String text = firstRecognition(partialResults);
                    if (text.length() > 0) {
                        setVoiceCaption("Altyazı: " + text);
                    }
                }

                @Override
                public void onEvent(int eventType, Bundle params) {
                    // Reserved for recognizer implementations that expose extra events.
                }
            });
        }

        Intent intent = new Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH);
        intent.putExtra(
                RecognizerIntent.EXTRA_LANGUAGE_MODEL,
                RecognizerIntent.LANGUAGE_MODEL_FREE_FORM
        );
        intent.putExtra(RecognizerIntent.EXTRA_LANGUAGE, "tr-TR");
        intent.putExtra(RecognizerIntent.EXTRA_LANGUAGE_PREFERENCE, "tr-TR");
        intent.putExtra(RecognizerIntent.EXTRA_PARTIAL_RESULTS, true);
        intent.putExtra(RecognizerIntent.EXTRA_MAX_RESULTS, 1);
        intent.putExtra(RecognizerIntent.EXTRA_PREFER_OFFLINE, true);
        try {
            voiceListening = true;
            updateVoiceButton();
            setVoiceCaption("Altyazı: Mikrofon hazırlanıyor...");
            speechRecognizer.startListening(intent);
        } catch (Exception error) {
            voiceListening = false;
            updateVoiceButton();
            setVoiceCaption("Ses tanıma başlatılamadı; metinle devam edebilirsin.");
        }
    }

    private void stopVoiceInput() {
        if (speechRecognizer != null) {
            speechRecognizer.cancel();
        }
        voiceListening = false;
        updateVoiceButton();
        setVoiceCaption("Altyazı: Dinleme durduruldu.");
    }

    private String firstRecognition(Bundle results) {
        if (results == null) {
            return "";
        }
        ArrayList<String> matches = results.getStringArrayList(
                SpeechRecognizer.RESULTS_RECOGNITION
        );
        if (matches == null || matches.isEmpty() || matches.get(0) == null) {
            return "";
        }
        return matches.get(0).trim();
    }

    private void setVoiceCaption(String text) {
        if (voiceCaptionText != null) {
            voiceCaptionText.setText(text);
        }
    }

    private void updateVoiceButton() {
        if (voiceButton == null) {
            return;
        }
        voiceButton.setContentDescription(
                voiceListening ? "Sesli konuşmayı durdur" : "Sesli konuşmayı başlat"
        );
        voiceButton.setIconTint(ColorStateList.valueOf(
                voiceListening ? onPrimaryContainer : onSurfaceVariant
        ));
        voiceButton.setBackgroundTintList(ColorStateList.valueOf(
                voiceListening ? primaryContainer : surfaceVariant
        ));
        voiceButton.setStrokeColor(ColorStateList.valueOf(
                voiceListening ? primary : outline
        ));
    }

    private void speakResponse(String response) {
        if (!speechOutputReady || textToSpeech == null) {
            setVoiceCaption("Altyazı hazır; cihazın Türkçe seslendirme motoru kullanılamıyor.");
            return;
        }
        String text = response == null ? "" : response.trim();
        if (text.length() == 0) {
            return;
        }
        if (text.length() > 4000) {
            text = text.substring(0, 4000);
        }
        try {
            textToSpeech.speak(text, TextToSpeech.QUEUE_FLUSH, null, "aven-reply");
        } catch (Exception error) {
            setVoiceCaption("Altyazı hazır; yanıt seslendirilemedi.");
        }
    }

    private String speechErrorMessage(int error) {
        switch (error) {
            case SpeechRecognizer.ERROR_AUDIO:
                return "mikrofon açılamadı";
            case SpeechRecognizer.ERROR_CLIENT:
                return "ses tanıma istemcisi yanıt vermedi";
            case SpeechRecognizer.ERROR_INSUFFICIENT_PERMISSIONS:
                return "mikrofon izni verilmedi";
            case SpeechRecognizer.ERROR_NETWORK:
            case SpeechRecognizer.ERROR_NETWORK_TIMEOUT:
                return "konuşma hizmetine ulaşılamadı";
            case SpeechRecognizer.ERROR_NO_MATCH:
                return "anlaşılır bir cümle duyamadım";
            case SpeechRecognizer.ERROR_RECOGNIZER_BUSY:
                return "mikrofon zaten kullanımda";
            case SpeechRecognizer.ERROR_SPEECH_TIMEOUT:
                return "ses gelmedi";
            default:
                return "ses tanınamadı";
        }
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
            runOnUiThread(() -> {
                renderMusicQueue(tracks);
                if (!tracks.isEmpty()) {
                    musicTrackTitle.setText(tracks.get(0).title);
                    musicTrackArtist.setText(tracks.get(0).artist);
                }
                toolsStatusText.setText(text.toString());
            });
        });
    }

    private LinkClient clientFromFields() {
        LinkClient client = coreClient();
        if (client == null && messageStatusText != null) {
            messageStatusText.setText("Core adresi gerekli: http://127.0.0.1:8765");
        }
        return client;
    }

    private LinkClient coreClient() {
        EditText activeUrlInput = activeTabIndex == 0 ? setupUrlInput : urlInput;
        EditText activeTokenInput = activeTabIndex == 0 ? setupTokenInput : tokenInput;
        if (activeUrlInput == null) {
            return null;
        }
        String url = activeUrlInput.getText().toString().trim();
        String token = activeTokenInput == null
                ? coreSettingsPreferences.getString(PREF_CORE_TOKEN, "")
                : activeTokenInput.getText().toString().trim();
        if (url.length() > 0) {
            coreSettingsPreferences.edit()
                    .putString(PREF_CORE_URL, url)
                    .putString(PREF_CORE_TOKEN, token)
                    .apply();
        }
        return url.length() == 0 ? null : new LinkClient(url, token);
    }

    private String connectionError(Exception error) {
        String detail = error.getMessage();
        if (detail == null || detail.trim().length() == 0) {
            detail = error.getClass().getSimpleName();
        }
        return "Ağ bağlantısı kurulamadı. Termux'ta Aven Core açık mı?\n"
                + "Adres: " + urlInput.getText().toString().trim() + "\n"
                + detail;
    }

    private JSONObject readCoreSettings() throws Exception {
        if (memoryLimitInput == null || trainingLimitInput == null
                || trainingDelayInput == null || trainingBudgetInput == null) {
            throw new IllegalStateException("Aven Core ayar alanları hazır değil.");
        }
        JSONObject settings = new JSONObject();
        settings.put("memory_limit", Integer.parseInt(
                memoryLimitInput.getText().toString().trim()
        ));
        settings.put("training_limit", Integer.parseInt(
                trainingLimitInput.getText().toString().trim()
        ));
        settings.put("training_delay_ms", Integer.parseInt(
                trainingDelayInput.getText().toString().trim()
        ));
        settings.put("training_budget_ms", Double.parseDouble(
                trainingBudgetInput.getText().toString().trim()
        ));
        return settings;
    }

    private void persistLocalCoreSettings(JSONObject settings) {
        if (coreSettingsPreferences == null || settings == null) {
            return;
        }
        coreSettingsPreferences.edit()
                .putString(PREF_MEMORY_LIMIT, String.valueOf(
                        settings.optInt("memory_limit", 100000)
                ))
                .putString(PREF_TRAINING_LIMIT, String.valueOf(
                        settings.optInt("training_limit", TRAINING_SOURCE_FALLBACK_TOTAL)
                ))
                .putString(PREF_TRAINING_DELAY, String.valueOf(
                        settings.optInt("training_delay_ms", 250)
                ))
                .putString(PREF_TRAINING_BUDGET, String.valueOf(
                        settings.optDouble("training_budget_ms", 2.0)
                ))
                .apply();
    }

    private void restoreLocalCoreSettings() {
        if (coreSettingsPreferences == null) {
            return;
        }
        if (urlInput != null) {
            urlInput.setText(coreSettingsPreferences.getString(
                    PREF_CORE_URL,
                    "http://127.0.0.1:8765"
            ));
        }
        if (setupUrlInput != null) {
            setupUrlInput.setText(coreSettingsPreferences.getString(
                    PREF_CORE_URL,
                    "http://127.0.0.1:8765"
            ));
        }
        if (tokenInput != null) {
            tokenInput.setText(coreSettingsPreferences.getString(PREF_CORE_TOKEN, ""));
        }
        if (setupTokenInput != null) {
            setupTokenInput.setText(coreSettingsPreferences.getString(PREF_CORE_TOKEN, ""));
        }
        if (memoryLimitInput != null) {
            memoryLimitInput.setText(coreSettingsPreferences.getString(
                    PREF_MEMORY_LIMIT, "100000"
            ));
        }
        if (trainingLimitInput != null) {
            trainingLimitInput.setText(coreSettingsPreferences.getString(
                    PREF_TRAINING_LIMIT, String.valueOf(TRAINING_SOURCE_FALLBACK_TOTAL)
            ));
        }
        if (trainingDelayInput != null) {
            trainingDelayInput.setText(coreSettingsPreferences.getString(
                    PREF_TRAINING_DELAY, "250"
            ));
        }
        if (trainingBudgetInput != null) {
            trainingBudgetInput.setText(coreSettingsPreferences.getString(
                    PREF_TRAINING_BUDGET, "2"
            ));
        }
        if (userNameInput != null) {
            String savedUserName = coreSettingsPreferences.getString(
                    PREF_USER_NAME, ""
            ).trim();
            if (savedUserName.length() == 0) {
                savedUserName = phoneIdentityName();
                coreSettingsPreferences.edit()
                        .putString(PREF_USER_NAME, savedUserName)
                        .apply();
            }
            userNameInput.setText(savedUserName);
            if (savedUserName.length() > 0) {
                userName = savedUserName;
            }
        }
        if (nameInput != null) {
            String savedDeviceName = coreSettingsPreferences.getString(
                    PREF_DEVICE_NAME, ""
            ).trim();
            if (savedDeviceName.length() == 0) {
                savedDeviceName = phoneIdentityName();
                coreSettingsPreferences.edit()
                        .putString(PREF_DEVICE_NAME, savedDeviceName)
                        .apply();
            }
            nameInput.setText(savedDeviceName);
            if (connectionNameInput != null) {
                connectionNameInput.setText(savedDeviceName);
            }
        }
    }

    private String phoneIdentityName() {
        String deviceName = null;
        String bluetoothName = null;
        try {
            deviceName = Settings.Global.getString(
                    getContentResolver(), Settings.Global.DEVICE_NAME
            );
        } catch (RuntimeException ignored) {
            // Some vendor builds restrict direct access to the global device name.
        }
        try {
            bluetoothName = Settings.Secure.getString(
                    getContentResolver(), "bluetooth_name"
            );
        } catch (RuntimeException ignored) {
            // Fall back to the model when the secure setting is unavailable.
        }
        String[] candidates = new String[]{deviceName, bluetoothName, Build.MODEL};
        for (String candidate : candidates) {
            if (candidate == null) {
                continue;
            }
            String clean = candidate.trim();
            if (clean.length() > 0
                    && !"unknown".equalsIgnoreCase(clean)
                    && !"null".equalsIgnoreCase(clean)) {
                return clean.length() > 80 ? clean.substring(0, 80) : clean;
            }
        }
        return "Aven Telefon";
    }

    private String storedUserName() {
        if (coreSettingsPreferences == null) {
            return "";
        }
        return coreSettingsPreferences.getString(PREF_USER_NAME, "").trim();
    }

    private void applyUserName(JSONObject payload) {
        if (payload == null) {
            return;
        }
        String name = payload.optString("user_name", "").trim();
        if (name.length() > 0 && !"yerel".equalsIgnoreCase(name)) {
            userName = name;
            if (userNameInput != null) {
                userNameInput.setText(name);
            }
            if (coreSettingsPreferences != null) {
                coreSettingsPreferences.edit().putString(PREF_USER_NAME, name).apply();
            }
        }
    }

    private boolean hasRemoteUserName(JSONObject payload) {
        if (payload == null) {
            return false;
        }
        String name = payload.optString("user_name", "").trim();
        return name.length() > 0 && !"yerel".equalsIgnoreCase(name);
    }

    private void syncStoredUserName(LinkClient client) {
        String name = storedUserName();
        if (name.length() == 0) {
            name = phoneIdentityName();
            userName = name;
            if (coreSettingsPreferences != null) {
                coreSettingsPreferences.edit().putString(PREF_USER_NAME, name).apply();
            }
        }
        if (client == null || name.length() == 0) {
            return;
        }
        final String userNameToSync = name;
        executor.execute(() -> {
            try {
                JSONObject response = client.message(
                        LinkService.deviceId(this), "/ad " + userNameToSync
                );
                runOnUiThread(() -> applyUserName(response));
            } catch (Exception ignored) {
                // Keep the local value and retry on the next connection.
            }
        });
    }

    private void saveUserName() {
        if (userNameInput == null) {
            return;
        }
        String name = userNameInput.getText().toString().trim();
        if (name.length() == 0) {
            coreControlStatusText.setText("Kullanıcı adı boş bırakılamaz.");
            return;
        }
        if (name.length() > 80) {
            coreControlStatusText.setText("Kullanıcı adı 80 karakteri geçemez.");
            return;
        }
        userName = name;
        coreSettingsPreferences.edit().putString(PREF_USER_NAME, name).apply();
        LinkClient client = coreClient();
        if (client == null) {
            coreControlStatusText.setText(
                    "Kullanıcı adı cihazda kaydedildi. Core bağlanınca gönderilecek."
            );
            return;
        }
        coreControlStatusText.setText("Kullanıcı adı Core'a kaydediliyor...");
        executor.execute(() -> {
            try {
                JSONObject response = client.message(
                        LinkService.deviceId(this), "/ad " + name
                );
                runOnUiThread(() -> {
                    applyUserName(response);
                    coreControlStatusText.setText("Kullanıcı adı kaydedildi: " + name);
                });
            } catch (Exception error) {
                runOnUiThread(() -> coreControlStatusText.setText(connectionError(error)));
            }
        });
    }

    private int trainingTotal(JSONObject training) {
        int total = training == null ? 0 : training.optInt("total", 0);
        return total > 0 ? total : TRAINING_SOURCE_FALLBACK_TOTAL;
    }

    private void applyCoreControl(JSONObject payload) {
        JSONObject settings = payload.optJSONObject("settings");
        if (settings != null) {
            if (memoryLimitInput != null) {
                memoryLimitInput.setText(String.valueOf(settings.optInt("memory_limit", 100000)));
            }
            if (trainingLimitInput != null) {
                trainingLimitInput.setText(String.valueOf(
                        settings.optInt("training_limit", TRAINING_SOURCE_FALLBACK_TOTAL)
                ));
            }
            if (trainingDelayInput != null) {
                trainingDelayInput.setText(String.valueOf(settings.optInt("training_delay_ms", 250)));
            }
            if (trainingBudgetInput != null) {
                trainingBudgetInput.setText(String.valueOf(settings.optDouble("training_budget_ms", 2.0)));
            }
            persistLocalCoreSettings(settings);
        }
        JSONObject memory = payload.optJSONObject("memory");
        JSONObject training = payload.optJSONObject("training");
        if (coreControlStatusText == null) {
            return;
        }
        if (training != null && training.optBoolean("running", false)) {
            int index = training.optInt("index", 0);
            int total = trainingTotal(training);
            coreControlStatusText.setText(
                    "Eğitim sürüyor: "
                            + index + "/" + total + " kayıt işlendi. "
                            + "Hafızaya eklenen benzersiz: "
                            + (memory == null ? 0 : memory.optInt("learning_examples", 0))
            );
            return;
        }
        if (training != null && training.optString("error", "").length() > 0) {
            coreControlStatusText.setText("Eğitim hatası: " + training.optString("error"));
            return;
        }
        int index = training == null ? 0 : training.optInt("index", 0);
        int total = trainingTotal(training);
        String completion = training != null && training.optBoolean("completed", false)
                ? "Eğitim tamamlandı: " + index + "/" + total + " kayıt işlendi. "
                : "Core hazır. Kaynak kayıt: " + index + "/" + total + ". ";
        coreControlStatusText.setText(
                completion + "Hafızaya eklenen benzersiz: "
                        + (memory == null ? 0 : memory.optInt("learning_examples", 0))
        );
    }

    private void refreshCoreControl() {
        LinkClient client = coreClient();
        if (client == null || coreControlStatusText == null) {
            if (coreControlStatusText != null) {
                coreControlStatusText.setText(
                        "Core kapalı. Yerel ayarlar cihazda korunuyor."
                );
            }
            return;
        }
        coreControlStatusText.setText("Aven Core ayarları okunuyor...");
        executor.execute(() -> {
            try {
                JSONObject response = client.control();
                runOnUiThread(() -> applyCoreControl(response));
            } catch (Exception error) {
                runOnUiThread(() -> coreControlStatusText.setText(connectionError(error)));
            }
        });
    }

    private void saveCoreControl() {
        final JSONObject settings;
        try {
            settings = readCoreSettings();
        } catch (Exception error) {
            coreControlStatusText.setText("Ayarları kontrol et: " + error.getMessage());
            return;
        }
        persistLocalCoreSettings(settings);
        LinkClient client = coreClient();
        if (client == null) {
            if (coreControlStatusText != null) {
                coreControlStatusText.setText(
                        "Ayarlar cihazda kaydedildi. Core kapalı; bağlanınca gönderilecek."
                );
            }
            return;
        }
        coreControlStatusText.setText("Aven Core ayarları kaydediliyor...");
        executor.execute(() -> {
            try {
                JSONObject response = client.updateControl(settings);
                runOnUiThread(() -> {
                    applyCoreControl(response);
                    coreControlStatusText.setText("Aven Core ayarları kaydedildi.");
                });
            } catch (Exception error) {
                runOnUiThread(() -> coreControlStatusText.setText(connectionError(error)));
            }
        });
    }

    private void startCoreTraining() {
        final JSONObject settings;
        try {
            settings = readCoreSettings();
        } catch (Exception error) {
            coreControlStatusText.setText("Eğitim ayarlarını kontrol et: " + error.getMessage());
            return;
        }
        persistLocalCoreSettings(settings);
        LinkClient client = coreClient();
        if (client == null) {
            coreControlStatusText.setText(
                    "Ayarlar cihazda kaydedildi. Eğitim için önce Core'u başlat."
            );
            return;
        }
        coreControlStatusText.setText("Aven eğitimi başlatılıyor...");
        executor.execute(() -> {
            try {
                client.updateControl(settings);
                JSONObject response = client.startTraining(new JSONObject());
                runOnUiThread(() -> {
                    applyCoreControl(response);
                    pollTraining(client);
                });
            } catch (Exception error) {
                runOnUiThread(() -> coreControlStatusText.setText(connectionError(error)));
            }
        });
    }

    private void stopCoreTraining() {
        LinkClient client = coreClient();
        if (client == null) {
            coreControlStatusText.setText("Core adresi gerekli: http://127.0.0.1:8765");
            return;
        }
        coreControlStatusText.setText("Aven eğitimi durduruluyor...");
        executor.execute(() -> {
            try {
                JSONObject response = client.stopTraining();
                runOnUiThread(() -> applyCoreControl(response));
            } catch (Exception error) {
                runOnUiThread(() -> coreControlStatusText.setText(connectionError(error)));
            }
        });
    }

    private void startCoreInTermux() {
        LinkClient existing = coreClient();
        if (existing != null) {
            if (coreControlStatusText != null) {
                coreControlStatusText.setText("Aven Core durumu kontrol ediliyor...");
            }
            executor.execute(() -> {
                try {
                    JSONObject health = existing.health();
                    runOnUiThread(() -> {
                        assistantName = health.optString("assistant_name", assistantName);
                        if (hasRemoteUserName(health)) {
                            applyUserName(health);
                        }
                        applyMode(health);
                        setConnectionState("BAĞLI", primary, primaryContainer);
                        statusText.setText(
                                "Aven Core zaten çalışıyor: "
                                        + health.optString("name", "Aven Core")
                        );
                        if (coreControlStatusText != null) {
                            coreControlStatusText.setText(
                                    "Core zaten açık; Termux'ta ikinci bir serve başlatılmadı."
                            );
                        }
                        if (toolsStatusText != null) {
                            setToolsStatus(true, "Cihaz araçları hazır.");
                        }
                        if (!hasRemoteUserName(health)) {
                            syncStoredUserName(existing);
                        }
                    });
                } catch (Exception ignored) {
                    runOnUiThread(this::dispatchCoreToTermux);
                }
            });
            return;
        }
        dispatchCoreToTermux();
    }

    private void dispatchCoreToTermux() {
        if (coreControlStatusText != null) {
            coreControlStatusText.setText("Termux'ta Aven Core başlatılıyor...");
        }
        statusText.setText("Termux'a Aven serve komutu gönderiliyor...");
        try {
            dispatchTermuxCommand(
                    "/data/data/com.termux/files/usr/bin/aven",
                    new String[]{"serve"}
            );
            restartAttempts = 0;
            LinkClient client = coreClient();
            if (client != null) {
                mainHandler.postDelayed(() -> pollCoreRestart(client), 1000);
            }
        } catch (Exception error) {
            showTermuxCommandPermissionHelp();
        }
    }

    private void dispatchTermuxCommand(String path, String[] arguments) {
        if (checkSelfPermission(TERMUX_RUN_COMMAND_PERMISSION)
                != PackageManager.PERMISSION_GRANTED) {
            pendingTermuxPath = path;
            pendingTermuxArguments = arguments == null ? new String[0] : arguments.clone();
            requestPermissions(
                    new String[]{TERMUX_RUN_COMMAND_PERMISSION},
                    TERMUX_COMMAND_PERMISSION_REQUEST
            );
            return;
        }
        sendTermuxCommand(path, arguments);
    }

    private void sendTermuxCommand(String path, String[] arguments) {
        Intent command = new Intent("com.termux.RUN_COMMAND");
        command.setClassName("com.termux", "com.termux.app.RunCommandService");
        command.putExtra("com.termux.RUN_COMMAND_PATH", path);
        command.putExtra("com.termux.RUN_COMMAND_ARGUMENTS", arguments);
        command.putExtra(
                "com.termux.RUN_COMMAND_WORKDIR",
                "/data/data/com.termux/files/home"
        );
        command.putExtra("com.termux.RUN_COMMAND_BACKGROUND", false);
        command.putExtra("com.termux.RUN_COMMAND_SESSION_ACTION", 0);
        startService(command);
    }

    private void showTermuxCommandPermissionHelp() {
        Intent termux = getPackageManager().getLaunchIntentForPackage("com.termux");
        String message;
        if (termux != null) {
            startActivity(termux);
            message = "Termux açıldı. Aven Link'in Termux komutu iznini ver, "
                    + "sonra Core'u yeniden başlat.";
        } else {
            message = "Termux bulunamadı. Önce Termux'u kurmalısın.";
        }
        if (statusText != null) {
            statusText.setText(message);
        }
        if (coreControlStatusText != null) {
            coreControlStatusText.setText(message);
        }
    }

    private void updateTermuxAndRestartCore() {
        String updateScript =
                "set -e; "
                        + "if [ -f \"$HOME/.aven/app/install.sh\" ]; then "
                        + "bash \"$HOME/.aven/app/install.sh\" --update; "
                        + "else pkg update -y && pkg upgrade -y aven; fi; "
                        + "pkill -f '[p]ython -m aven serve' 2>/dev/null || true; "
                        + "exec /data/data/com.termux/files/usr/bin/aven serve";
        dispatchTermuxCommand(
                "/data/data/com.termux/files/usr/bin/bash",
                new String[]{"-lc", updateScript}
        );
    }

    private void updateCoreFromGithub() {
        LinkClient client = coreClient();
        if (client == null) {
            coreControlStatusText.setText("Core adresi gerekli: http://127.0.0.1:8765");
            return;
        }
        coreControlStatusText.setText("GitHub güncellemesi denetleniyor...");
        executor.execute(() -> {
            try {
                JSONObject response = client.updateCore();
                boolean updated = "updated".equals(response.optString("status"));
                runOnUiThread(() -> {
                    coreControlStatusText.setText(
                            updated
                                    ? "GitHub güncellemesi tamamlandı. Core yeniden başlatılıyor.\n"
                                    + response.optString("message", "")
                                    : response.optString("message", "Güncelleme başarısız.")
                    );
                    if (updated) {
                        mainHandler.postDelayed(this::restartCore, 350);
                    }
                });
            } catch (Exception error) {
                try {
                    updateTermuxAndRestartCore();
                    runOnUiThread(() -> coreControlStatusText.setText(
                            "Eski Core güncelleme API'sini desteklemiyor. "
                                    + "GitHub güncellemesi Termux'ta başlatıldı; "
                                    + "işlem bitince Aven yeniden açılacak."
                    ));
                } catch (Exception fallbackError) {
                    runOnUiThread(() -> coreControlStatusText.setText(
                            connectionError(fallbackError)
                    ));
                }
            }
        });
    }

    private void downloadGithubApk() {
        enqueueGithubDownload(
                GITHUB_APK_URL,
                "Aven-Link-update",
                ".apk",
                "application/vnd.android.package-archive",
                true
        );
    }

    private void downloadGithubCore() {
        enqueueGithubDownload(
                GITHUB_CORE_URL,
                "Aven-source",
                ".zip",
                "application/zip",
                false
        );
    }

    private void enqueueGithubDownload(
            String url,
            String filePrefix,
            String extension,
            String mimeType,
            boolean installApk
    ) {
        if (packageDownloadStatusText == null) {
            return;
        }
        DownloadManager manager =
                (DownloadManager) getSystemService(DOWNLOAD_SERVICE);
        if (manager == null) {
            packageDownloadStatusText.setText("Android indirme yöneticisi kullanılamıyor.");
            return;
        }

        String filename = filePrefix + "-" + System.currentTimeMillis() + extension;
        DownloadManager.Request request = new DownloadManager.Request(Uri.parse(url));
        request.setTitle(filePrefix);
        request.setDescription("GitHub'dan Aven paketi indiriliyor");
        request.setMimeType(mimeType);
        request.setNotificationVisibility(
                DownloadManager.Request.VISIBILITY_VISIBLE_NOTIFY_COMPLETED
        );
        request.setAllowedOverMetered(true);
        request.setAllowedOverRoaming(true);
        request.setDestinationInExternalPublicDir(
                Environment.DIRECTORY_DOWNLOADS,
                filename
        );

        try {
            long downloadId = manager.enqueue(request);
            packageDownloadStatusText.setText(
                    "GitHub'dan indiriliyor... Downloads/" + filename
            );
            pollGithubDownload(manager, downloadId, filename, mimeType, installApk);
        } catch (Exception error) {
            packageDownloadStatusText.setText(
                    "İndirme başlatılamadı: " + safeError(error)
            );
        }
    }

    private void pollGithubDownload(
            DownloadManager manager,
            long downloadId,
            String filename,
            String mimeType,
            boolean installApk
    ) {
        if (isFinishing() || packageDownloadStatusText == null) {
            return;
        }

        Cursor cursor = null;
        try {
            cursor = manager.query(new DownloadManager.Query().setFilterById(downloadId));
            if (cursor != null && cursor.moveToFirst()) {
                int status = cursor.getInt(
                        cursor.getColumnIndexOrThrow(DownloadManager.COLUMN_STATUS)
                );
                if (status == DownloadManager.STATUS_SUCCESSFUL) {
                    Uri uri = manager.getUriForDownloadedFile(downloadId);
                    packageDownloadStatusText.setText(
                            "İndirildi: Downloads/" + filename
                    );
                    if (installApk) {
                        openDownloadedApk(uri, mimeType);
                    } else {
                        packageDownloadStatusText.setText(
                                "Kaynak paket indirildi: Downloads/" + filename
                                        + "\nPython Core'u çalıştırmak için Termux veya PC gerekir."
                        );
                    }
                    return;
                }
                if (status == DownloadManager.STATUS_FAILED) {
                    int reason = cursor.getInt(
                            cursor.getColumnIndexOrThrow(DownloadManager.COLUMN_REASON)
                    );
                    packageDownloadStatusText.setText(
                            "GitHub indirmesi başarısız oldu (" + reason + ")."
                    );
                    return;
                }
            }
        } catch (Exception error) {
            packageDownloadStatusText.setText(
                    "İndirme durumu okunamadı: " + safeError(error)
            );
            return;
        } finally {
            if (cursor != null) {
                cursor.close();
            }
        }

        mainHandler.postDelayed(
                () -> pollGithubDownload(
                        manager,
                        downloadId,
                        filename,
                        mimeType,
                        installApk
                ),
                500
        );
    }

    private void openDownloadedApk(Uri uri, String mimeType) {
        if (uri == null) {
            packageDownloadStatusText.setText(
                    "APK indirildi fakat Android dosya konumunu açamadı."
            );
            return;
        }
        Intent install = new Intent(Intent.ACTION_VIEW);
        install.setDataAndType(uri, mimeType);
        install.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION);
        try {
            startActivity(install);
        } catch (Exception error) {
            packageDownloadStatusText.setText(
                    "APK indirildi. Kurulum iznini açıp Downloads klasöründeki APK'yı çalıştır."
            );
        }
    }

    private String safeError(Exception error) {
        String message = error.getMessage();
        return message == null || message.trim().isEmpty()
                ? error.getClass().getSimpleName()
                : message;
    }

    private void pollTraining(LinkClient client) {
        if (isFinishing() || coreControlStatusText == null) {
            return;
        }
        executor.execute(() -> {
            try {
                JSONObject response = client.control();
                runOnUiThread(() -> {
                    applyCoreControl(response);
                    JSONObject training = response.optJSONObject("training");
                    if (training != null && training.optBoolean("running", false)) {
                        mainHandler.postDelayed(() -> pollTraining(client), 700);
                    }
                });
            } catch (Exception error) {
                runOnUiThread(() -> coreControlStatusText.setText(connectionError(error)));
            }
        });
    }

    private void restartCore() {
        LinkClient client = coreClient();
        if (client == null) {
            coreControlStatusText.setText("Core adresi gerekli: http://127.0.0.1:8765");
            return;
        }
        restartAttempts = 0;
        coreControlStatusText.setText("Aven yeniden başlıyor... Termux Core yeniden kuruluyor.");
        executor.execute(() -> {
            try {
                client.restartCore();
            } catch (Exception ignored) {
                // The Core can close the socket immediately after sending the acknowledgement.
            }
            runOnUiThread(() -> pollCoreRestart(client));
        });
    }

    private void pollCoreRestart(LinkClient client) {
        if (restartAttempts == 5) {
            startCoreInTermux();
            return;
        }
        if (restartAttempts++ >= 15) {
            coreControlStatusText.setText(
                    "Core yeniden başlatılamadı. Termux'ta `aven serve` durumunu kontrol et."
            );
            return;
        }
        executor.execute(() -> {
            try {
                JSONObject health = client.health();
                runOnUiThread(() -> {
                    assistantName = health.optString("assistant_name", assistantName);
                    applyMode(health);
                    setConnectionState("BAĞLI", primary, primaryContainer);
                    statusText.setText(
                            "Yeniden başladı: " + health.optString("name", "Aven Core")
                                    + " · " + modeLabel
                    );
                    coreControlStatusText.setText("Aven Core yeniden başladı ve hazır.");
                    setToolsStatus(true, "Cihaz araçları hazır.");
                });
            } catch (Exception ignored) {
                mainHandler.postDelayed(() -> pollCoreRestart(client), 700);
            }
        });
    }

    private void enterRebuildMode() {
        LinkClient client = coreClient();
        if (client == null) {
            showRebuildStatus("Core adresi gerekli: http://127.0.0.1:8765");
            return;
        }
        showRebuildStatus("Rebuild Mode onayı Core'a gönderiliyor...");
        executor.execute(() -> {
            try {
                JSONObject response = client.enterRebuildMode();
                runOnUiThread(() -> {
                    applyMode(response);
                    playRebuildSound();
                    showRebuildStatus(
                            response.optString(
                                    "message",
                                    "REBUILD MODE etkin. Değişiklikler bu cihazla sınırlı."
                            )
                    );
                });
            } catch (Exception error) {
                runOnUiThread(() -> showRebuildStatus(connectionError(error)));
            }
        });
    }

    private void showRebuildStatus(String message) {
        if (coreControlStatusText != null) {
            coreControlStatusText.setText(message);
        }
        if (statusText != null) {
            statusText.setText(message);
        }
    }

    private void playRebuildSound() {
        MediaPlayer player = MediaPlayer.create(this, R.raw.rebuild_enter);
        if (player == null) {
            return;
        }
        player.setOnCompletionListener(MediaPlayer::release);
        player.start();
    }

    private boolean registerRebuildGesture(int keyCode) {
        if ("REBUILD MODE".equalsIgnoreCase(modeLabel)) {
            return false;
        }
        long now = System.currentTimeMillis();
        boolean paired = lastVolumeKeyCode != KeyEvent.KEYCODE_UNKNOWN
                && lastVolumeKeyCode != keyCode
                && now - lastVolumeKeyAt <= REBUILD_GESTURE_WINDOW_MS;
        lastVolumeKeyCode = keyCode;
        lastVolumeKeyAt = now;
        if (!paired) {
            return false;
        }
        lastVolumeKeyCode = KeyEvent.KEYCODE_UNKNOWN;
        lastVolumeKeyAt = 0L;
        new AlertDialog.Builder(this)
                .setTitle("Rebuild Mode")
                .setMessage(
                        "Deneysel çalışma moduna geçilecek. Kritik Aven dosyaları korunur; "
                                + "GitHub'a gönderim yapılmaz ve bu mod uygulama içinden kapatılamaz."
                )
                .setNegativeButton("Vazgeç", null)
                .setPositiveButton("Rebuild'e geç", (dialog, which) -> enterRebuildMode())
                .show();
        return true;
    }

    @Override
    public boolean dispatchKeyEvent(KeyEvent event) {
        int keyCode = event.getKeyCode();
        boolean volumeKey = keyCode == KeyEvent.KEYCODE_VOLUME_UP
                || keyCode == KeyEvent.KEYCODE_VOLUME_DOWN;
        if (volumeKey && event.getAction() == KeyEvent.ACTION_DOWN
                && event.getRepeatCount() == 0
                && registerRebuildGesture(keyCode)) {
            return true;
        }
        return super.dispatchKeyEvent(event);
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

    @Override
    public void onRequestPermissionsResult(
            int requestCode,
            String[] permissions,
            int[] grantResults
    ) {
        super.onRequestPermissionsResult(requestCode, permissions, grantResults);
        if (requestCode == VOICE_PERMISSION_REQUEST) {
            if (grantResults.length > 0
                    && grantResults[0] == PackageManager.PERMISSION_GRANTED) {
                startVoiceInput();
            } else {
                setVoiceCaption("Altyazı kullanılamıyor: mikrofon izni verilmedi.");
            }
            return;
        }
        if (requestCode != TERMUX_COMMAND_PERMISSION_REQUEST) {
            return;
        }
        String path = pendingTermuxPath;
        String[] arguments = pendingTermuxArguments;
        pendingTermuxPath = null;
        pendingTermuxArguments = null;
        if (grantResults.length > 0
                && grantResults[0] == PackageManager.PERMISSION_GRANTED
                && path != null) {
            try {
                dispatchTermuxCommand(path, arguments);
            } catch (Exception error) {
                showTermuxCommandPermissionHelp();
            }
            return;
        }
        showTermuxCommandPermissionHelp();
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
        if (mainHandler != null) {
            mainHandler.removeCallbacksAndMessages(null);
        }
        stopTypingAnimation();
        if (executor != null) {
            executor.shutdownNow();
        }
        if (media != null) {
            media.release();
        }
        if (speechRecognizer != null) {
            speechRecognizer.cancel();
            speechRecognizer.destroy();
        }
        if (textToSpeech != null) {
            textToSpeech.stop();
            textToSpeech.shutdown();
        }
        super.onDestroy();
    }
}
