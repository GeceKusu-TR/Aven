package tr.netoapps.avenlink;

import android.animation.ObjectAnimator;
import android.Manifest;
import android.app.Activity;
import android.app.AlertDialog;
import android.app.ActivityManager;
import android.app.DownloadManager;
import android.app.role.RoleManager;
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
import android.media.session.MediaController;
import android.provider.Settings;
import android.net.Uri;
import android.net.ConnectivityManager;
import android.net.NetworkCapabilities;
import android.os.Build;
import android.os.BatteryManager;
import android.os.Bundle;
import android.os.Environment;
import android.os.Handler;
import android.os.Looper;
import android.os.SystemClock;
import android.provider.Settings;
import android.speech.RecognitionListener;
import android.speech.RecognizerIntent;
import android.speech.SpeechRecognizer;
import android.speech.tts.TextToSpeech;
import android.text.InputType;
import android.view.Gravity;
import android.view.KeyEvent;
import android.view.MenuItem;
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
import rikka.shizuku.Shizuku;
import tr.netoapps.avenlink.shizuku.IShizukuCommandService;
import tr.netoapps.avenlink.shizuku.ShizukuCommandService;
import android.content.ComponentName;
import android.content.ServiceConnection;
import android.os.IBinder;

import org.json.JSONObject;

import java.util.ArrayList;
import java.util.List;
import java.text.SimpleDateFormat;
import java.util.Date;
import java.util.Locale;
import java.io.File;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

public final class MainActivity extends Activity {
    private static final int AUDIO_PERMISSION_REQUEST = 100;
    private static final int NOTIFICATION_PERMISSION_REQUEST = 101;
    private static final int VOICE_PERMISSION_REQUEST = 103;
    private static final int ASSISTANT_ROLE_REQUEST = 104;
    private static final int AVN_FILE_REQUEST = 105;
    private static final int SHIZUKU_PERMISSION_REQUEST = 106;
    private static final int HEY_AVEN_MIC_PERMISSION_REQUEST = 107;
    private static final int HEY_AVEN_NOTIFICATION_PERMISSION_REQUEST = 108;
    private static final long REBUILD_GESTURE_WINDOW_MS = 1_500L;
    private static final int TAB_TOOLS = 1;
    private static final int TAB_CHAT = 2;
    private static final int TAB_SETTINGS = 3;
    private static final int TAB_SHIZUKU = 4;
    private static final int MENU_INSTALL_AVEN = 9001;
    private static final int TRAINING_SOURCE_FALLBACK_TOTAL = 10000;
    private static final String CORE_VERSION = "7.0.0";
    private static final String CORE_URL = "http://127.0.0.1:8765";
    private static final String GITHUB_APK_URL =
            "https://media.githubusercontent.com/media/GeceKusu-TR/Aven/refs/heads/"
                    + "codex/aven-link-hidden-shizuku/downloads/Aven.apk";
    private static final String GITHUB_CORE_URL =
            "https://github.com/GeceKusu-TR/Aven/archive/refs/heads/main.zip";
    private static final String CORE_SETTINGS_PREFERENCES = "aven_link_settings";
    private static final String PREF_MEMORY_LIMIT = "memory_limit";
    private static final String PREF_TRAINING_LIMIT = "training_limit";
    private static final String PREF_TRAINING_DELAY = "training_delay_ms";
    private static final String PREF_TRAINING_BUDGET = "training_budget_ms";
    private static final String PREF_USER_NAME = "user_name";
    private static final String PREF_DEVICE_NAME = "device_name";
    private static final String PREF_HEY_AVEN_ENABLED = "hey_aven_enabled";
    private static final String PREF_SHIZUKU_TOOLS_ENABLED = "shizuku_tools_unlocked_7tap_v2";
    private static final long PROCESS_STARTED_AT = SystemClock.elapsedRealtime();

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

    private EditText nameInput;
    private EditText connectionNameInput;
    private EditText userNameInput;
    private EditText messageInput;
    private TextView statusText;
    private TextView toolsStatusText;
    private TextView netOpsNetworkText;
    private TextView netOpsMusicText;
    private TextView nowPlayingArtist;
    private ImageView nowPlayingArtwork;
    private MaterialButton nowPlayingToggle;
    private View nowPlayingAccess;
    private MediaController activeMediaController;
    private TextView messageStatusText;
    private TextView voiceCaptionText;
    private TextView coreControlStatusText;
    private TextView packageDownloadStatusText;
    private TextView shizukuTabStatusText;
    private TextView heyAvenStatusText;
    private TextView appUptimeText;
    private MaterialSwitch heyAvenSwitch;
    private boolean updatingHeyAvenSwitch;
    private boolean heyAvenEnablePending;
    private boolean awaitingOverlayPermission;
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
    private FrameLayout toolsContent;
    private LinearLayout chatThread;
    private LinearLayout chatSuggestions;
    private View chatSuggestionsContainer;
    private LinearLayout toolsNavItem;
    private LinearLayout chatNavItem;
    private LinearLayout settingsNavItem;
    private LinearLayout shizukuNavItem;
    private View shizukuTab;
    private TextView shizukuOutputText;
    private int platformTapCount;
    private IShizukuCommandService shizukuCommandService;
    private Shizuku.UserServiceArgs shizukuServiceArgs;
    private ServiceConnection shizukuServiceConnection;
    private boolean shizukuServiceBinding;
    private EditText memoryLimitInput;
    private EditText trainingLimitInput;
    private EditText trainingDelayInput;
    private EditText trainingBudgetInput;
    private TextView assistantRoleStatusText;
    private ScrollView chatScroll;
    private View typingBubble;
    private ObjectAnimator typingPulse;
    private SpeechRecognizer speechRecognizer;
    private TextToSpeech textToSpeech;
    private MaterialButton voiceButton;
    private boolean voiceListening;
    private boolean speechOutputReady;
    private boolean activityVisible;
    private boolean embeddedCoreStarting;
    private boolean coreAutoRecoveryAttempted;
    private ExecutorService executor;
    private Handler mainHandler;
    private SharedPreferences coreSettingsPreferences;
    private MediaLibrary media;
    private MediaPlayer quickChatPlayer;
    private String assistantName = "Aven";
    private String userName = "Sen";
    private String modeLabel = "VERIFIED MODE";
    private int activeTabIndex;
    private int brandTapCount;
    private long brandTapWindowStarted;
    private int lastVolumeKeyCode = KeyEvent.KEYCODE_UNKNOWN;
    private long lastVolumeKeyAt;
    private final Runnable uptimeTicker = new Runnable() {
        @Override
        public void run() {
            updateUptimeDisplay();
            if (activityVisible && mainHandler != null) {
                mainHandler.postDelayed(this, 1_000L);
            }
        }
    };
    private final Runnable nowPlayingTicker = new Runnable() {
        @Override
        public void run() {
            updateNowPlaying();
            if (activityVisible && mainHandler != null) {
                mainHandler.postDelayed(this, 1_500L);
            }
        }
    };
    private final Shizuku.OnRequestPermissionResultListener shizukuPermissionListener =
            (requestCode, grantResult) -> {
                if (requestCode == SHIZUKU_PERMISSION_REQUEST) {
                    updateShizukuStatus();
                }
            };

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
        Shizuku.addRequestPermissionResultListener(shizukuPermissionListener);
        media = new MediaLibrary(this);
        initializeSpeechOutput();
        setContentView(buildSplashView());
        new Handler(Looper.getMainLooper()).postDelayed(() -> {
            if (!isFinishing()) {
                setContentView(buildView());
                startEmbeddedCore();
            }
        }, 600);
    }

    @Override
    protected void onNewIntent(Intent intent) {
        super.onNewIntent(intent);
        setIntent(intent);
    }

    @Override
    protected void onStart() {
        super.onStart();
        activityVisible = true;
        if (mainHandler != null) mainHandler.post(nowPlayingTicker);
    }

    @Override
    protected void onStop() {
        activityVisible = false;
        if (mainHandler != null) {
            mainHandler.removeCallbacks(uptimeTicker);
            mainHandler.removeCallbacks(nowPlayingTicker);
        }
        super.onStop();
    }

    @Override
    protected void onResume() {
        super.onResume();
        updateUptimeDisplay();
        if (mainHandler != null) {
            mainHandler.removeCallbacks(uptimeTicker);
            mainHandler.postDelayed(uptimeTicker, 1_000L);
        }
        updateShizukuStatus();
        if (awaitingOverlayPermission) {
            awaitingOverlayPermission = false;
            if (Build.VERSION.SDK_INT < Build.VERSION_CODES.M || Settings.canDrawOverlays(this)) {
                continueHeyAvenEnable();
            } else {
                heyAvenEnablePending = false;
                setHeyAvenDisabled("Yüzen sohbet için diğer uygulamaların üstünde görünme izni gerekli.");
            }
        }
        if (coreSettingsPreferences.getBoolean(PREF_HEY_AVEN_ENABLED, false)
                && !WakeWordService.isRunning(this) && !heyAvenEnablePending) {
            coreSettingsPreferences.edit().putBoolean(PREF_HEY_AVEN_ENABLED, false).apply();
        }
        updateHeyAvenStatus();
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
        logo.setImageResource(R.drawable.aven_mark);
        logo.setScaleType(ImageView.ScaleType.FIT_CENTER);
        logo.setAlpha(0f);
        FrameLayout.LayoutParams logoParams = new FrameLayout.LayoutParams(
                dp(250), dp(250), Gravity.CENTER
        );
        root.addView(logo, logoParams);

        logo.animate().alpha(1f).setDuration(360).start();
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
        toolsContent.addView(deviceDashboard, frameMatchParams());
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
                TAB_TOOLS, "NetOps", R.drawable.ic_wifi
        );
        chatNavItem = navigationItem(TAB_CHAT, "Sohbet", R.drawable.ic_chat_bubble);
        settingsNavItem = navigationItem(TAB_SETTINGS, "Ayarlar", R.drawable.ic_settings);
        toolsNavItem.setContentDescription("NetOps");
        toolsNavItem.getChildAt(1).setContentDescription("NetOps");
        navigation.addView(toolsNavItem, new LinearLayout.LayoutParams(0, dp(72), 1f));
        navigation.addView(chatNavItem, new LinearLayout.LayoutParams(0, dp(72), 1f));
        navigation.addView(settingsNavItem, new LinearLayout.LayoutParams(0, dp(72), 1f));
        if (coreSettingsPreferences.getBoolean(PREF_SHIZUKU_TOOLS_ENABLED, false)) {
            addShizukuNavigation(navigation);
        }
        return navigation;
    }

    private void addShizukuNavigation(LinearLayout navigation) {
        if (shizukuNavItem != null) return;
        shizukuTab = buildShizukuToolsTab();
        shizukuNavItem = navigationItem(TAB_SHIZUKU, "Shizuku", R.drawable.ic_settings);
        navigation.addView(shizukuNavItem, new LinearLayout.LayoutParams(0, dp(72), 1f));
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
        updateNavigationItem(shizukuNavItem, selectedId == TAB_SHIZUKU);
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
        View selected = index == 1 ? chatTab : index == 2 ? settingsTab
                : index == 3 ? shizukuTab : toolsTab;
        if (selected == null) {
            return;
        }
        boolean enteringChat = index == 1 && activeTabIndex != 1;
        boolean enteringNetOps = index == 0 && activeTabIndex != 0;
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
            if (enteringChat) {
                playQuickChatSound();
            }
        }
        if (enteringNetOps) playNetOpsOpenSound();
        if (topBar != null) {
            activeTabIndex = index;
            View brand = topBar.getChildAt(0);
            if (brand instanceof ImageView) {
                int brandSize = dp(index == 0 ? 50 : 40);
                androidx.appcompat.widget.Toolbar.LayoutParams brandParams =
                        (androidx.appcompat.widget.Toolbar.LayoutParams) brand.getLayoutParams();
                brandParams.width = brandSize;
                brandParams.height = brandSize;
                brand.setLayoutParams(brandParams);
                ((ImageView) brand).setImageResource(
                        index == 0 ? R.drawable.netops_logo : R.drawable.aven_mark
                );
                ((ImageView) brand).setContentDescription(
                        index == 0 ? "NetOps logosu" : "Aven logosu"
                );
            }
            updateTopBarSubtitle();
        }
        updateNavigationSelection(index == 0 ? TAB_TOOLS
                : index == 1 ? TAB_CHAT : index == 2 ? TAB_SETTINGS : TAB_SHIZUKU);
    }

    private MaterialToolbar buildTopBar() {
        topBar = new MaterialToolbar(this);
        topBar.setTitle("");
        topBar.setSubtitle("");
        topBar.setTitleTextColor(onSurface);
        topBar.setSubtitleTextColor(onSurfaceVariant);
        topBar.setBackgroundColor(background);
        topBar.setContentInsetsRelative(dp(16), dp(16));
        ImageView brand = new ImageView(this);
        brand.setImageResource(R.drawable.aven_mark);
        brand.setScaleType(ImageView.ScaleType.FIT_CENTER);
        brand.setContentDescription("Aven logosu");
        brand.setOnClickListener(view -> {
            long now = SystemClock.elapsedRealtime();
            if (now - brandTapWindowStarted > 2_500L) {
                brandTapCount = 0;
            }
            if (brandTapCount == 0) {
                brandTapWindowStarted = now;
            }
            brandTapCount++;
            if (brandTapCount >= 5) {
                brandTapCount = 0;
                String[] notes = {
                        "Gizli selam bulundu. Aven burada.",
                        "Beş dokunuş, bir küçük sürpriz. İyi yakaladın.",
                        "Aven’in gizli kapısını buldun. Devam et, merak güzel şey."
                };
                int note = (int) ((now / 2_500L) % notes.length);
                brand.performHapticFeedback(android.view.HapticFeedbackConstants.KEYBOARD_TAP);
                brand.animate().scaleX(1.08f).scaleY(1.08f).setDuration(110L)
                        .withEndAction(() -> brand.animate().scaleX(1f).scaleY(1f)
                                .setDuration(150L).start()).start();
                android.widget.Toast.makeText(this, notes[note],
                        android.widget.Toast.LENGTH_SHORT).show();
            }
        });
        topBar.addView(brand, new androidx.appcompat.widget.Toolbar.LayoutParams(
                dp(40), dp(40), Gravity.START | Gravity.CENTER_VERTICAL));
        MenuItem installItem = topBar.getMenu().add(0, MENU_INSTALL_AVEN, 0, "Aven kur");
        installItem.setIcon(R.drawable.ic_add);
        installItem.setShowAsAction(MenuItem.SHOW_AS_ACTION_ALWAYS);
        installItem.setContentDescription("GitHub .avn paketini indir veya dosyadan kur");
        topBar.setOnMenuItemClickListener(item -> {
            if (item.getItemId() == MENU_INSTALL_AVEN) {
                showAvnInstallOptions();
                return true;
            }
            return false;
        });
        return topBar;
    }

    private void updateTopBarSubtitle() {
        if (topBar == null) {
            return;
        }
        String base = "";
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
        titleStack.addView(heading("Aven Core", 20));
        titleStack.addView(body("Çekirdek bu uygulamanın içinde çalışır.", 13));
        titleRow.addView(titleStack, new LinearLayout.LayoutParams(0, -2, 1f));

        connectionBadge = badge("KAPALI", onSurfaceVariant, surfaceVariant);
        titleRow.addView(connectionBadge, new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.WRAP_CONTENT, dp(32)
        ));
        panel.addView(titleRow);
        addGap(panel, 18);

        panel.addView(body("Bu telefondaki Aven Core'a yerel bağlantı.", 13));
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

        statusText = body("Aven Core uygulama içinde başlatılıyor...", 13);
        statusText.setTextColor(onSurfaceVariant);
        statusText.setPadding(0, dp(14), 0, 0);
        panel.addView(statusText);

        connect.setOnClickListener(view -> {
            coreAutoRecoveryAttempted = false;
            connect();
        });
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
        panel.addView(heading("Aven kurulumu", 18));
        panel.addView(body(
                "Aven Core ve Python çalışma zamanı uygulamanın içindedir. "
                        + "Kurulum ve başlatma Aven içinden yapılır.",
                13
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
        content.addView(body("Ağ, cihaz ve medya araçları", 13));
        addGap(content, 16);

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
        content.addView(metricsCard, fullWidthParams());
        addGap(content, 18);

        MaterialCardView networkCard = panelCard();
        LinearLayout network = cardContent(networkCard);
        network.addView(heading("Ağ durumu", 18));
        netOpsNetworkText = body(NetOpsDeviceTools.connectionSummary(this), 13);
        netOpsNetworkText.setTextColor(onSurfaceVariant);
        netOpsNetworkText.setPadding(0, dp(6), 0, dp(12));
        network.addView(netOpsNetworkText, fullWidthParams());
        LinearLayout networkActions = row();
        MaterialButton refreshNetwork = actionButton("Yenile", false, R.drawable.ic_wifi);
        MaterialButton testHttps = actionButton("HTTPS testi", true, R.drawable.ic_terminal);
        networkActions.addView(refreshNetwork, new LinearLayout.LayoutParams(0, dp(48), 1f));
        LinearLayout.LayoutParams httpsParams = new LinearLayout.LayoutParams(0, dp(48), 1f);
        httpsParams.leftMargin = dp(8);
        networkActions.addView(testHttps, httpsParams);
        network.addView(networkActions, fullWidthParams());
        LinearLayout.LayoutParams dnsParams = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, dp(48));
        dnsParams.topMargin = dp(8);
        MaterialButton dnsTest = actionButton("Tek alan adında DNS testi", false, R.drawable.ic_wifi);
        network.addView(dnsTest, dnsParams);
        MaterialButton shareNetOps = actionButton(
                "NetOps sonucunu sohbete aktar", false, R.drawable.ic_chat_bubble);
        LinearLayout.LayoutParams shareParams = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, dp(46));
        shareParams.topMargin = dp(8);
        network.addView(shareNetOps, shareParams);
        refreshNetwork.setOnClickListener(view -> refreshNetOpsSummary());
        testHttps.setOnClickListener(view -> runNetOpsCheck("HTTPS testi", NetOpsDeviceTools::checkInternet));
        dnsTest.setOnClickListener(view -> showDnsCheckDialog());
        shareNetOps.setOnClickListener(view -> shareNetOpsToChat());
        content.addView(networkCard, fullWidthParams());
        addGap(content, 18);

        MaterialCardView musicCard = panelCard();
        LinearLayout music = cardContent(musicCard);
        LinearLayout musicTitle = row();
        musicTitle.setGravity(Gravity.CENTER_VERTICAL);
        musicTitle.addView(heading("Now Playing", 18),
                new LinearLayout.LayoutParams(0, -2, 1f));
        MaterialButton refreshMedia = actionButton("Yenile", false);
        refreshMedia.setMinHeight(dp(38));
        musicTitle.addView(refreshMedia, new LinearLayout.LayoutParams(dp(92), dp(40)));
        music.addView(musicTitle, fullWidthParams());
        LinearLayout nowPlayingRow = row();
        nowPlayingRow.setGravity(Gravity.CENTER_VERTICAL);
        nowPlayingArtwork = new ImageView(this);
        nowPlayingArtwork.setScaleType(ImageView.ScaleType.CENTER_CROP);
        nowPlayingArtwork.setBackground(roundBackground(surfaceVariant, 0, 14));
        nowPlayingArtwork.setImageResource(R.drawable.ic_music_note);
        nowPlayingArtwork.setContentDescription("Albüm kapağı");
        nowPlayingRow.addView(nowPlayingArtwork, new LinearLayout.LayoutParams(dp(76), dp(76)));
        LinearLayout nowPlayingDetails = column();
        nowPlayingDetails.setPadding(dp(14), 0, 0, 0);
        netOpsMusicText = heading("Şu an çalan parça yok", 16);
        netOpsMusicText.setMaxLines(2);
        TextView musicArtist = body("Bir müzik uygulamasında parça başlat", 12);
        musicArtist.setTextColor(onSurfaceVariant);
        musicArtist.setTag("now_playing_artist");
        nowPlayingArtist = musicArtist;
        nowPlayingDetails.addView(netOpsMusicText);
        nowPlayingDetails.addView(musicArtist);
        nowPlayingRow.addView(nowPlayingDetails, new LinearLayout.LayoutParams(0, -2, 1f));
        music.addView(nowPlayingRow, fullWidthParams());
        if (!media.hasPermission()) {
            MaterialButton grantMusic = actionButton(
                    "Müzik kitaplığı izni ver", false, R.drawable.ic_music_note);
            LinearLayout.LayoutParams permissionParams = new LinearLayout.LayoutParams(
                    ViewGroup.LayoutParams.MATCH_PARENT, dp(46));
            permissionParams.bottomMargin = dp(8);
            music.addView(grantMusic, permissionParams);
            grantMusic.setOnClickListener(view -> requestAudioPermission());
        }
        LinearLayout musicActions = row();
        MaterialButton previousTrack = actionButton("Önceki", false, R.drawable.ic_music_note);
        nowPlayingToggle = actionButton("Oynat", true, R.drawable.ic_send);
        MaterialButton nextTrack = actionButton("Sonraki", false, R.drawable.ic_chevron_right);
        musicActions.addView(previousTrack, new LinearLayout.LayoutParams(0, dp(46), 1f));
        LinearLayout.LayoutParams toggleParams = new LinearLayout.LayoutParams(0, dp(46), 1.2f);
        toggleParams.leftMargin = dp(6);
        toggleParams.rightMargin = dp(6);
        musicActions.addView(nowPlayingToggle, toggleParams);
        musicActions.addView(nextTrack, new LinearLayout.LayoutParams(0, dp(46), 1f));
        previousTrack.setOnClickListener(view -> controlNowPlaying("previous"));
        nowPlayingToggle.setOnClickListener(view -> controlNowPlaying("toggle"));
        nextTrack.setOnClickListener(view -> controlNowPlaying("next"));
        refreshMedia.setOnClickListener(view -> updateNowPlaying());
        music.addView(musicActions, fullWidthParams());
        MaterialButton notificationAccess = actionButton(
                "Medya oturumu erişimini aç", false, R.drawable.ic_settings);
        notificationAccess.setTag("netops_media_access");
        nowPlayingAccess = notificationAccess;
        LinearLayout.LayoutParams accessParams = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, dp(44));
        accessParams.topMargin = dp(8);
        music.addView(notificationAccess, accessParams);
        notificationAccess.setOnClickListener(view -> startActivity(
                new Intent(Settings.ACTION_NOTIFICATION_LISTENER_SETTINGS)));
        TextView localTracksHeading = heading("Telefonundaki şarkılar", 16);
        localTracksHeading.setPadding(0, dp(16), 0, dp(8));
        music.addView(localTracksHeading);
        LinearLayout localTracks = column();
        localTracks.setTag("netops_local_tracks");
        music.addView(localTracks, fullWidthParams());
        populateLocalTracks(localTracks);
        content.addView(musicCard, fullWidthParams());
        updateNowPlaying();

        scroll.addView(content, new ScrollView.LayoutParams(
                ScrollView.LayoutParams.MATCH_PARENT,
                ScrollView.LayoutParams.WRAP_CONTENT
        ));
        return scroll;
    }

    private interface NetOpsCheck {
        String run() throws Exception;
    }

    private void addMediaAction(LinearLayout parent, String label, int icon, Runnable action) {
        MaterialButton button = actionButton(label, false, icon);
        button.setTextSize(11);
        button.setMinWidth(0);
        button.setPadding(dp(4), 0, dp(4), 0);
        LinearLayout.LayoutParams params = new LinearLayout.LayoutParams(0, dp(46), 1f);
        params.leftMargin = dp(3);
        params.rightMargin = dp(3);
        parent.addView(button, params);
        button.setOnClickListener(view -> {
            action.run();
            updateNowPlaying();
        });
    }

    private String currentTrackSummary() {
        try {
            JSONObject snapshot = media.snapshot();
            return snapshot.has("title")
                    ? snapshot.optString("title") : "Şu an çalan parça yok";
        } catch (Exception ignored) {
            return "Çalma durumu okunamadı.";
        }
    }

    private void updateNowPlaying() {
        if (netOpsMusicText == null) return;
        NowPlayingBridge.TrackState active = NowPlayingBridge.current(this);
        if (nowPlayingAccess != null) nowPlayingAccess.setVisibility(
                NowPlayingBridge.hasAccess(this) ? View.GONE : View.VISIBLE);
        if (active != null) {
            activeMediaController = active.controller;
            netOpsMusicText.setText(active.title);
            if (nowPlayingArtist != null) nowPlayingArtist.setText(active.artist + " · " + active.app);
            if (active.artwork != null && nowPlayingArtwork != null) {
                nowPlayingArtwork.setImageBitmap(active.artwork);
            } else if (nowPlayingArtwork != null) {
                nowPlayingArtwork.setImageResource(R.drawable.ic_music_note);
            }
            if (nowPlayingToggle != null) nowPlayingToggle.setText(active.playing ? "Duraklat" : "Devam et");
            return;
        }
        activeMediaController = null;
        try {
            JSONObject snapshot = media.snapshot();
            boolean hasLocalTrack = snapshot.has("title");
            netOpsMusicText.setText(hasLocalTrack ? snapshot.optString("title")
                    : "Şu an çalan parça yok");
            if (nowPlayingArtist != null) {
                nowPlayingArtist.setText(hasLocalTrack
                        ? snapshot.optString("artist", "Bilinmeyen sanatçı") + " · Aven yerel oynatıcı"
                        : NowPlayingBridge.hasAccess(this)
                        ? "Müzik uygulamasında bir parça başlat"
                        : "Diğer uygulamalardaki parçaları görmek için medya erişimini aç");
            }
            if (nowPlayingArtwork != null) nowPlayingArtwork.setImageResource(R.drawable.ic_music_note);
            if (nowPlayingToggle != null) {
                nowPlayingToggle.setText(hasLocalTrack ? "Duraklat" : "Oynat");
            }
        } catch (Exception ignored) {
            netOpsMusicText.setText("Çalma durumu okunamadı.");
        }
    }

    private void controlNowPlaying(String command) {
        NowPlayingBridge.TrackState current = NowPlayingBridge.current(this);
        if (current != null) {
            MediaController.TransportControls controls = current.controller.getTransportControls();
            if ("previous".equals(command)) controls.skipToPrevious();
            else if ("next".equals(command)) controls.skipToNext();
            else if (current.playing) controls.pause();
            else controls.play();
        } else if ("previous".equals(command)) {
            media.previous();
        } else if ("next".equals(command)) {
            media.next();
        } else {
            try {
                JSONObject local = media.snapshot();
                if (local.has("title") && "playing".equals(local.optString("state"))) media.pause();
                else if (local.has("title")) media.resume();
                else {
                    android.widget.Toast.makeText(this,
                            "Önce bir müzik uygulamasında parça başlat.",
                            android.widget.Toast.LENGTH_SHORT).show();
                }
            } catch (Exception ignored) {
                // The next refresh will show the current player state.
            }
        }
        mainHandler.postDelayed(this::updateNowPlaying, 250L);
    }

    private void populateLocalTracks(LinearLayout list) {
        list.removeAllViews();
        if (!media.hasPermission()) {
            list.addView(body("Müzik kitaplığı izni verilince telefondaki parçalar burada listelenir.", 12));
            return;
        }
        List<MediaLibrary.Track> tracks = media.tracks();
        if (tracks.isEmpty()) {
            list.addView(body("Telefonda yerel müzik bulunamadı.", 12));
            return;
        }
        int count = Math.min(12, tracks.size());
        for (int i = 0; i < count; i++) {
            MediaLibrary.Track track = tracks.get(i);
            LinearLayout item = row();
            item.setGravity(Gravity.CENTER_VERTICAL);
            item.setMinimumHeight(dp(48));
            TextView number = body(String.format(Locale.ROOT, "%02d", i + 1), 12);
            number.setTextColor(primary);
            item.addView(number, new LinearLayout.LayoutParams(dp(34), -2));
            LinearLayout labels = column();
            TextView title = body(track.title, 14);
            title.setMaxLines(1);
            TextView subtitle = body(track.artist, 11);
            subtitle.setTextColor(onSurfaceVariant);
            labels.addView(title);
            labels.addView(subtitle);
            item.addView(labels, new LinearLayout.LayoutParams(0, -2, 1f));
            item.addView(iconView(R.drawable.ic_send, dp(26), Color.TRANSPARENT, dp(2)),
                    new LinearLayout.LayoutParams(dp(26), dp(26)));
            item.setClickable(true);
            item.setFocusable(true);
            item.setOnClickListener(view -> {
                if (media.play(track.id)) updateNowPlaying();
            });
            list.addView(item, fullWidthParams());
            if (i + 1 < count) list.addView(divider());
        }
    }

    private void refreshNetOpsSummary() {
        if (netOpsNetworkText != null) netOpsNetworkText.setText(
                NetOpsDeviceTools.connectionSummary(this));
        updateNowPlaying();
    }

    private void shareNetOpsToChat() {
        if (chatThread == null) return;
        String report = netOpsNetworkText == null
                ? NetOpsDeviceTools.connectionSummary(this)
                : netOpsNetworkText.getText().toString();
        showTab(1);
        appendChatBubble(assistantName, "NetOps ölçüm sonucu\n" + report, false);
        if (messageStatusText != null) messageStatusText.setText("NetOps sonucu sohbete aktarıldı.");
    }

    private String handleLocalNetOpsCommand(String input) {
        String command = normalizeMusicText(input);
        if (!(command.equals("netops ozeti") || command.equals("netops durumu")
                || command.equals("ag durumu") || command.equals("cihaz durumu"))) {
            return null;
        }
        StringBuilder result = new StringBuilder("NetOps cihaz özeti\n")
                .append(NetOpsDeviceTools.connectionSummary(this))
                .append("\nPil: %").append(batteryPercent())
                .append("\nBellek: ").append(memoryDetail());
        NowPlayingBridge.TrackState current = NowPlayingBridge.current(this);
        if (current != null) {
            result.append("\nÇalan: ").append(current.title).append(" — ").append(current.artist);
        } else {
            result.append("\nÇalan: ").append(currentTrackSummary());
        }
        return result.toString();
    }

    private void runNetOpsCheck(String label, NetOpsCheck check) {
        if (netOpsNetworkText != null) netOpsNetworkText.setText(label + " sürüyor…");
        executor.execute(() -> {
            String result;
            try {
                result = check.run();
            } catch (Exception exception) {
                result = label + " başarısız: " + (exception.getMessage() == null
                        ? "ağ yanıt vermedi" : exception.getMessage());
            }
            String finalResult = result;
            mainHandler.post(() -> {
                if (netOpsNetworkText != null) netOpsNetworkText.setText(
                        NetOpsDeviceTools.connectionSummary(this) + "\n\n" + finalResult);
            });
        });
    }

    private void showDnsCheckDialog() {
        EditText input = new EditText(this);
        input.setSingleLine(true);
        input.setHint("example.com");
        input.setInputType(InputType.TYPE_CLASS_TEXT | InputType.TYPE_TEXT_VARIATION_URI);
        LinearLayout wrapper = column();
        wrapper.setPadding(dp(20), dp(8), dp(20), 0);
        wrapper.addView(input, fullWidthParams());
        new AlertDialog.Builder(this)
                .setTitle("DNS çözümlemesi")
                .setMessage("Yalnızca girdiğin tek alan adı sorgulanır; ağ taraması yapılmaz.")
                .setView(wrapper)
                .setNegativeButton("İptal", null)
                .setPositiveButton("Sorgula", (dialog, which) -> runNetOpsCheck(
                        "DNS testi", () -> NetOpsDeviceTools.resolve(input.getText().toString())))
                .show();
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
        MaterialButton musicSuggestion = chatSuggestion("Müzik listesi");
        MaterialButton netOpsSuggestion = chatSuggestion("NetOps özeti");
        chatSuggestions.addView(deviceSuggestion, new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.WRAP_CONTENT, dp(38)
        ));
        LinearLayout.LayoutParams capabilityParams = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.WRAP_CONTENT, dp(38)
        );
        capabilityParams.leftMargin = dp(8);
        chatSuggestions.addView(capabilitySuggestion, capabilityParams);
        LinearLayout.LayoutParams musicParams = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.WRAP_CONTENT, dp(38)
        );
        musicParams.leftMargin = dp(8);
        chatSuggestions.addView(musicSuggestion, musicParams);
        LinearLayout.LayoutParams netOpsParams = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.WRAP_CONTENT, dp(38));
        netOpsParams.leftMargin = dp(8);
        chatSuggestions.addView(netOpsSuggestion, netOpsParams);
        musicSuggestion.setOnClickListener(view -> {
            messageInput.setText("Müzik listesi");
            sendMessage();
        });
        netOpsSuggestion.setOnClickListener(view -> {
            messageInput.setText("NetOps özeti");
            sendMessage();
        });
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
        content.addView(heading("Ayarlar", 24));
        addGap(content, 16);
        TextInputLayout nameField = field("Cihaz adı", "Aven Core", false);
        nameInput = nameField.getEditText();
        nameInput.setText(phoneIdentityName());
        content.addView(nameField, fullWidthParams());
        addGap(content, 8);
        MaterialButton saveDeviceName = actionButton(
                "Cihaz adını kaydet", true, R.drawable.ic_device_link
        );
        content.addView(saveDeviceName, fullWidthParams());
        saveDeviceName.setOnClickListener(view -> saveDeviceName());
        addGap(content, 20);
        boolean heyAvenEnabled = coreSettingsPreferences.getBoolean(PREF_HEY_AVEN_ENABLED, false);
        if (!coreSettingsPreferences.contains(PREF_HEY_AVEN_ENABLED)) {
            coreSettingsPreferences.edit()
                    .putBoolean(PREF_HEY_AVEN_ENABLED, heyAvenEnabled).apply();
        }
        MaterialSwitch heyAven = settingSwitch(
                "Hey Aven",
                "Varsayılan asistan paneli açılınca sesli komutu dinle",
                R.drawable.ic_mic,
                heyAvenEnabled
        );
        heyAvenSwitch = heyAven;
        heyAven.setOnCheckedChangeListener((button, enabled) -> {
            if (updatingHeyAvenSwitch) {
                return;
            }
            if (enabled) {
                setHeyAvenSwitchChecked(false);
                requestHeyAvenEnable();
                return;
            }
            heyAvenEnablePending = false;
            coreSettingsPreferences.edit().putBoolean(PREF_HEY_AVEN_ENABLED, false).apply();
            WakeWordService.stop(this);
            updateHeyAvenStatus();
        });
        content.addView(heyAven.getTag() instanceof View
                ? (View) heyAven.getTag() : heyAven, fullWidthParams());
        heyAvenStatusText = body("Sesli komut durumu denetleniyor...", 12);
        content.addView(heyAvenStatusText, fullWidthParams());
        updateHeyAvenStatus();
        MaterialButton heyAvenTest = actionButton(
                "Yüzen sohbeti aç", false, R.drawable.ic_mic
        );
        heyAvenTest.setOnClickListener(view -> testHeyAven());
        content.addView(heyAvenTest, fullWidthParams());
        addGap(content, 18);

        View uptimeRow = settingRow(
                "Açık kalma süresi", "hesaplanıyor...", R.drawable.ic_device_link
        );
        appUptimeText = (TextView) ((ViewGroup) uptimeRow).getChildAt(2);
        appUptimeText.setMaxWidth(dp(168));
        appUptimeText.setGravity(Gravity.END | Gravity.CENTER_VERTICAL);
        content.addView(uptimeRow, fullWidthParams());
        View platformRow = settingRow("Platform", platformDescription(), R.drawable.ic_settings);
        platformRow.setClickable(true);
        platformRow.setFocusable(true);
        platformRow.setOnClickListener(view -> {
            platformTapCount++;
            if (platformTapCount >= 7) {
                platformTapCount = 0;
                coreSettingsPreferences.edit().putBoolean(PREF_SHIZUKU_TOOLS_ENABLED, true).apply();
                addShizukuNavigation(bottomNavigation);
                android.widget.Toast.makeText(this, "Shizuku sekmesi etkinleştirildi.",
                        android.widget.Toast.LENGTH_SHORT).show();
            }
        });
        content.addView(platformRow, fullWidthParams());
        updateUptimeDisplay();

        addGap(content, 18);
        content.addView(heading("Uygulama güncellemesi", 18));
        addGap(content, 4);
        content.addView(body(
                "GitHub'daki Aven APK'sini indir. Kurulumu Android onayıyla tamamlanır.", 12
        ), fullWidthParams());
        packageDownloadStatusText = body("GitHub sürümü denetlenmeye hazır.", 12);
        packageDownloadStatusText.setTextColor(onSurfaceVariant);
        content.addView(packageDownloadStatusText, fullWidthParams());
        MaterialButton updateAven = actionButton(
                "GitHub'dan Aven'i güncelle", false, R.drawable.ic_add
        );
        updateAven.setOnClickListener(view -> downloadGithubApk());
        content.addView(updateAven, fullWidthParams());

        scroll.addView(content, new ScrollView.LayoutParams(
                ScrollView.LayoutParams.MATCH_PARENT,
                ScrollView.LayoutParams.WRAP_CONTENT
        ));
        return scroll;
    }

    private View buildShizukuToolsTab() {
        ScrollView scroll = new ScrollView(this);
        scroll.setFillViewport(true);
        scroll.setBackgroundColor(background);
        LinearLayout content = column();
        content.setPadding(dp(16), dp(16), dp(16), dp(28));

        MaterialButton back = actionButton("‹  Ayarlara dön", false);
        back.setGravity(Gravity.START | Gravity.CENTER_VERTICAL);
        back.setOnClickListener(view -> selectTab(TAB_SETTINGS));
        content.addView(back, new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, dp(44)));
        addGap(content, 14);
        content.addView(heading("Shizuku", 24));
        content.addView(body("İzinli cihaz tanılama araçları", 13), fullWidthParams());
        addGap(content, 12);

        MaterialCardView statusCard = panelCard();
        LinearLayout statusContent = cardContent(statusCard);
        shizukuTabStatusText = body("Shizuku bağlantı durumu denetleniyor...", 13);
        statusContent.addView(shizukuTabStatusText, fullWidthParams());
        MaterialButton grant = actionButton("Shizuku iznini denetle", false);
        LinearLayout.LayoutParams grantParams = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, dp(46));
        grantParams.topMargin = dp(10);
        statusContent.addView(grant, grantParams);
        grant.setOnClickListener(view -> requestShizukuAccess());
        content.addView(statusCard, fullWidthParams());
        addGap(content, 14);

        MaterialCardView commandsCard = panelCard();
        LinearLayout commands = cardContent(commandsCard);
        commands.addView(heading("Cihaz komutları", 18));
        commands.addView(body("Yalnızca aşağıdaki sabit tanılama komutları çalışır. Serbest shell girişi yoktur.", 12),
                fullWidthParams());
        addGap(commands, 10);
        addShizukuCommandButton(commands, "Cihaz ve Android bilgisini oku", "device");
        addShizukuCommandButton(commands, "Pil servis raporunu oku", "battery");
        addShizukuCommandButton(commands, "Kullanıcı uygulamalarını listele", "packages");
        shizukuOutputText = body("Komut sonucu burada görünecek.", 12);
        shizukuOutputText.setTextColor(onSurfaceVariant);
        shizukuOutputText.setTextIsSelectable(true);
        shizukuOutputText.setPadding(dp(12), dp(12), dp(12), dp(12));
        shizukuOutputText.setBackground(roundBackground(surfaceVariant, 0, 12));
        LinearLayout.LayoutParams outputParams = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        outputParams.topMargin = dp(12);
        commands.addView(shizukuOutputText, outputParams);
        content.addView(commandsCard, fullWidthParams());
        updateShizukuStatus();
        scroll.addView(content, new ScrollView.LayoutParams(
                ScrollView.LayoutParams.MATCH_PARENT, ScrollView.LayoutParams.WRAP_CONTENT));
        return scroll;
    }

    private void addShizukuCommandButton(LinearLayout parent, String label, String commandId) {
        MaterialButton button = actionButton(label, false);
        LinearLayout.LayoutParams params = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, dp(48));
        params.topMargin = dp(7);
        parent.addView(button, params);
        button.setOnClickListener(view -> runShizukuCommand(label, commandId));
    }

    private void runShizukuCommand(String label, String commandId) {
        if (shizukuOutputText == null) return;
        if (!Shizuku.pingBinder()
                || Shizuku.checkSelfPermission() != PackageManager.PERMISSION_GRANTED) {
            shizukuOutputText.setText("Önce Shizuku servisini başlatıp Aven için izni onayla.");
            requestShizukuAccess();
            return;
        }
        if (shizukuCommandService == null) {
            bindShizukuCommandService(label, commandId);
            return;
        }
        shizukuOutputText.setText(label + " çalışıyor...");
        executor.execute(() -> {
            String result;
            try {
                result = shizukuCommandService.runCommand(commandId);
            } catch (Exception exception) {
                result = "Komut çalıştırılamadı: " + (exception.getMessage() == null
                        ? exception.getClass().getSimpleName() : exception.getMessage());
            }
            String finalResult = result;
            mainHandler.post(() -> {
                if (shizukuOutputText != null) shizukuOutputText.setText(finalResult);
            });
        });
    }

    private void bindShizukuCommandService(String label, String commandId) {
        if (shizukuServiceBinding) return;
        shizukuOutputText.setText("Shizuku kullanıcı servisine bağlanıyor...");
        shizukuServiceArgs = new Shizuku.UserServiceArgs(
                new ComponentName(this, ShizukuCommandService.class))
                .daemon(false)
                .processNameSuffix("aven_shizuku")
                .tag("aven-shizuku-tools")
                .version(1);
        shizukuServiceConnection = new ServiceConnection() {
            @Override
            public void onServiceConnected(ComponentName name, IBinder service) {
                shizukuCommandService = IShizukuCommandService.Stub.asInterface(service);
                shizukuServiceBinding = false;
                runShizukuCommand(label, commandId);
            }

            @Override
            public void onServiceDisconnected(ComponentName name) {
                shizukuCommandService = null;
                shizukuServiceBinding = false;
            }
        };
        try {
            Shizuku.bindUserService(shizukuServiceArgs, shizukuServiceConnection);
            shizukuServiceBinding = true;
        } catch (RuntimeException error) {
            shizukuServiceBinding = false;
            shizukuOutputText.setText("Shizuku servisine bağlanılamadı. Servisi başlatıp tekrar dene.");
        }
    }

    private void updateHeyAvenStatus() {
        if (heyAvenStatusText == null) {
            return;
        }
        boolean enabled = coreSettingsPreferences.getBoolean(PREF_HEY_AVEN_ENABLED, false);
        if (heyAvenSwitch != null && heyAvenSwitch.isChecked() != enabled) {
            setHeyAvenSwitchChecked(enabled);
        }
        if (!isDefaultAssistant()) {
            heyAvenStatusText.setText("Aven varsayılan asistan değil. Anahtarı açıp Android seçim ekranında Aven'i seç.");
        } else if (!enabled) {
            heyAvenStatusText.setText("Kapalı. Açınca cihaz içi dinleme, kalıcı bildirim ve yüzen Aven düğmesi etkinleşir.");
        } else if (checkSelfPermission(Manifest.permission.RECORD_AUDIO)
                != PackageManager.PERMISSION_GRANTED) {
            heyAvenStatusText.setText("Mikrofon izni bekleniyor.");
        } else if (!WakeWordService.isRunning(this)) {
            heyAvenStatusText.setText("Açık seçilmiş, fakat dinleme servisi çalışmıyor. Anahtarı kapatıp yeniden aç.");
        } else {
            heyAvenStatusText.setText(
                    "Dinliyor: Türkçe yerel tanıyıcı ve yüzen Aven düğmesi. "
                            + "Dinlemeyi kapatmak için anahtarı veya bildirimi kullan."
            );
        }
    }

    private void testHeyAven() {
        if (!isDefaultAssistant()) {
            requestDefaultAssistantRole();
            return;
        }
        if (!WakeWordService.isRunning(this)) {
            requestHeyAvenEnable();
            return;
        }
        try {
            startActivity(new Intent(Intent.ACTION_ASSIST));
        } catch (RuntimeException error) {
            if (heyAvenStatusText != null) {
                heyAvenStatusText.setText("Asistan paneli açılamadı: " + safeError(error));
            }
        }
    }

    private void requestHeyAvenEnable() {
        heyAvenEnablePending = true;
        if (!isDefaultAssistant()) {
            requestDefaultAssistantRole();
            return;
        }
        continueHeyAvenEnable();
    }

    private void continueHeyAvenEnable() {
        if (!heyAvenEnablePending || !isDefaultAssistant()) {
            return;
        }
        if (Build.VERSION.SDK_INT < Build.VERSION_CODES.S
                || !SpeechRecognizer.isOnDeviceRecognitionAvailable(this)) {
            heyAvenEnablePending = false;
            setHeyAvenDisabled("Bu Android sürümünde cihaz içi konuşma tanıyıcısı yok; güvenli yerel dinleme açılamadı.");
            return;
        }
        if (checkSelfPermission(Manifest.permission.RECORD_AUDIO)
                != PackageManager.PERMISSION_GRANTED) {
            requestPermissions(
                    new String[]{Manifest.permission.RECORD_AUDIO},
                    HEY_AVEN_MIC_PERMISSION_REQUEST
            );
            return;
        }
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.M && !Settings.canDrawOverlays(this)) {
            awaitingOverlayPermission = true;
            if (heyAvenStatusText != null) {
                heyAvenStatusText.setText("Diğer uygulamaların üstünde görünme izni ekranı açılıyor...");
            }
            try {
                Intent overlaySettings = new Intent(
                        Settings.ACTION_MANAGE_OVERLAY_PERMISSION,
                        Uri.parse("package:" + getPackageName())
                );
                startActivity(overlaySettings);
            } catch (RuntimeException exception) {
                awaitingOverlayPermission = false;
                heyAvenEnablePending = false;
                setHeyAvenDisabled("Yüzen sohbet izni ekranı açılamadı.");
            }
            return;
        }
        if (Build.VERSION.SDK_INT >= 33
                && checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS)
                != PackageManager.PERMISSION_GRANTED) {
            requestPermissions(
                    new String[]{Manifest.permission.POST_NOTIFICATIONS},
                    HEY_AVEN_NOTIFICATION_PERMISSION_REQUEST
            );
            return;
        }
        if (!WakeWordService.start(this)) {
            heyAvenEnablePending = false;
            setHeyAvenDisabled("Android Hey Aven dinleme servisini başlatmadı. Tekrar deneyebilirsin.");
            return;
        }
        heyAvenEnablePending = false;
        coreSettingsPreferences.edit().putBoolean(PREF_HEY_AVEN_ENABLED, true).apply();
        setHeyAvenSwitchChecked(true);
        updateHeyAvenStatus();
    }

    private void setHeyAvenDisabled(String message) {
        coreSettingsPreferences.edit().putBoolean(PREF_HEY_AVEN_ENABLED, false).apply();
        setHeyAvenSwitchChecked(false);
        if (heyAvenStatusText != null) {
            heyAvenStatusText.setText(message);
        }
    }

    private void setHeyAvenSwitchChecked(boolean checked) {
        if (heyAvenSwitch == null) {
            return;
        }
        updatingHeyAvenSwitch = true;
        heyAvenSwitch.setChecked(checked);
        updatingHeyAvenSwitch = false;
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

    private View buildToolsPanel() {
        MaterialCardView card = panelCard();
        LinearLayout panel = cardContent(card);
        LinearLayout titleRow = iconTitleRow(
                R.drawable.ic_device_link,
                "Cihaz araçları",
                "Telefon durumu ve Aven Core bağlantısı."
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
        MaterialButton message = actionButton(
                "Sohbete geç", false, R.drawable.ic_chat_bubble
        );
        buttons.addView(message, weightedButtonParams(0));
        panel.addView(buttons);

        toolsStatusText = body("Aven Core bağlantısı kapalı.", 13);
        toolsStatusText.setTextColor(onSurfaceVariant);
        toolsStatusText.setPadding(0, dp(16), 0, 0);
        panel.addView(toolsStatusText);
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
        } else if (itemId == TAB_SHIZUKU) {
            showTab(3);
        } else {
            showTab(0);
        }
    }

    private void showAvnInstallOptions() {
        new AlertDialog.Builder(this)
                .setTitle("Aven Core paketi")
                .setItems(new String[]{
                        "Bu Aven ile gelen install.avn'i kur",
                        "GitHub'da ara; yoksa uygulamadaki paketi kur",
                        "Telefondaki .avn dosyasını seç"
                }, (dialog, which) -> {
                    if (which == 0) {
                        installBundledAvnPackage();
                    } else if (which == 1) {
                        installAvnPackage(AvnPackageSource.DEFAULT_INSTALL_URL);
                    } else {
                        Intent picker = new Intent(Intent.ACTION_OPEN_DOCUMENT);
                        picker.addCategory(Intent.CATEGORY_OPENABLE);
                        picker.setType("*/*");
                        startActivityForResult(picker, AVN_FILE_REQUEST);
                    }
                })
                .setNegativeButton("İptal", null)
                .show();
    }

    private void installBundledAvnPackage() {
        runAvnInstall("Aven içindeki paket kuruluyor...", listener ->
                NativeAvnInstaller.installBundledAsset(getApplicationContext(), listener));
    }

    private void installAvnPackage(String sourceUrl) {
        runAvnInstall(".avn paketi doğrulanıyor...", listener ->
                NativeAvnInstaller.downloadLatestOrBundled(
                        getApplicationContext(), sourceUrl, listener));
    }

    private void runAvnInstall(String initialMessage, AvnInstallTask task) {
        AlertDialog progress = new AlertDialog.Builder(this)
                .setTitle("Aven paketi kuruluyor")
                .setMessage(initialMessage)
                .setCancelable(false)
                .create();
        progress.show();
        executor.execute(() -> {
            try {
                String result = task.install(
                        status -> runOnUiThread(() -> {
                            if (!isFinishing()) {
                                progress.setMessage(status);
                            }
                        })
                );
                runOnUiThread(() -> {
                    if (isFinishing()) return;
                    progress.dismiss();
                    new AlertDialog.Builder(this)
                            .setTitle("Paket kuruldu")
                            .setMessage(result)
                            .setPositiveButton("Başlat", (dialog, which) -> startEmbeddedCore())
                            .show();
                });
            } catch (Exception error) {
                runOnUiThread(() -> {
                    if (isFinishing()) return;
                    progress.dismiss();
                    new AlertDialog.Builder(this)
                            .setTitle("Kurulum tamamlanamadı")
                            .setMessage(safeError(error))
                            .setPositiveButton("Kapat", null)
                            .show();
                });
            }
        });
    }

    private interface AvnInstallTask {
        String install(NativeAvnInstaller.StatusListener listener) throws Exception;
    }

    private void requestDefaultAssistantRole() {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q) {
            RoleManager roleManager = getSystemService(RoleManager.class);
            if (roleManager == null
                    || !roleManager.isRoleAvailable(RoleManager.ROLE_ASSISTANT)) {
                android.widget.Toast.makeText(this,
                        "Bu Android sürümü asistan uygulama rolünü sunmuyor.",
                        android.widget.Toast.LENGTH_LONG).show();
                return;
            }
            if (roleManager.isRoleHeld(RoleManager.ROLE_ASSISTANT)) {
                if (heyAvenEnablePending) {
                    continueHeyAvenEnable();
                }
                return;
            }
            startActivityForResult(
                    roleManager.createRequestRoleIntent(RoleManager.ROLE_ASSISTANT),
                    ASSISTANT_ROLE_REQUEST
            );
            return;
        }
        try {
            startActivity(new Intent(Settings.ACTION_VOICE_INPUT_SETTINGS));
        } catch (Exception error) {
            android.widget.Toast.makeText(this,
                    "Asistan seçici açılamadı: " + safeError(error),
                    android.widget.Toast.LENGTH_LONG).show();
        }
    }

    private boolean isDefaultAssistant() {
        if (Build.VERSION.SDK_INT < Build.VERSION_CODES.Q) {
            return false;
        }
        RoleManager roleManager = getSystemService(RoleManager.class);
        return roleManager != null
                && roleManager.isRoleAvailable(RoleManager.ROLE_ASSISTANT)
                && roleManager.isRoleHeld(RoleManager.ROLE_ASSISTANT);
    }

    private String assistantRoleStatus() {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q) {
            RoleManager roleManager = getSystemService(RoleManager.class);
            if (roleManager != null && roleManager.isRoleAvailable(RoleManager.ROLE_ASSISTANT)
                    && roleManager.isRoleHeld(RoleManager.ROLE_ASSISTANT)) {
                return "Aven varsayılan asistan olarak seçili.";
            }
        }
        return "Aven Android asistan seçicisinde kullanılabilir.";
    }

    @Override
    protected void onActivityResult(int requestCode, int resultCode, Intent data) {
        super.onActivityResult(requestCode, resultCode, data);
        if (requestCode == AVN_FILE_REQUEST) {
            if (resultCode == RESULT_OK && data != null && data.getData() != null) {
                installAvnFile(data.getData());
            }
            return;
        }
        if (requestCode != ASSISTANT_ROLE_REQUEST) {
            return;
        }
        boolean selected = isDefaultAssistant();
        coreSettingsPreferences.edit().putBoolean(PREF_HEY_AVEN_ENABLED, false).apply();
        setHeyAvenSwitchChecked(false);
        if (selected && heyAvenEnablePending) {
            continueHeyAvenEnable();
        } else if (!selected) {
            heyAvenEnablePending = false;
        }
        updateHeyAvenStatus();
        if (!selected) {
            android.widget.Toast.makeText(this,
                    "Hey Aven için Aven'i varsayılan asistan olarak seçmelisin.",
                    android.widget.Toast.LENGTH_LONG).show();
        }
    }

    private void installAvnFile(Uri source) {
        runAvnInstall(".avn dosyası doğrulanıyor...", listener ->
                NativeAvnInstaller.installFromUri(getApplicationContext(), source, listener));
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
        final String url = CORE_URL;
        EditText activeNameInput = activeTabIndex == 2 ? nameInput : connectionNameInput;
        String rawDeviceName = activeNameInput == null
                ? ""
                : activeNameInput.getText().toString().trim();
        if (rawDeviceName.length() == 0) {
            rawDeviceName = phoneIdentityName();
        }
        final String name = LinkClient.normalizeName(rawDeviceName);
        coreSettingsPreferences.edit().putString(PREF_DEVICE_NAME, rawDeviceName).apply();
        setConnectionState("BAĞLANIYOR", primary, primaryContainer);
        statusText.setText("Aven Core deneniyor...");
        executor.execute(() -> {
            try {
                LinkClient client = new LinkClient(url, "");
                JSONObject health = client.health();
                String remoteAssistantName = health.optString("assistant_name", "Aven");
                runOnUiThread(() -> {
                    coreAutoRecoveryAttempted = false;
                    boolean serviceStarted = activityVisible
                            && !isFinishing()
                            && !isDestroyed()
                            && LinkService.start(MainActivity.this, url, "", name);
                    assistantName = remoteAssistantName;
                    if (hasRemoteUserName(health)) {
                        applyUserName(health);
                    }
                    applyMode(health);
                    setConnectionState("BAĞLI", primary, primaryContainer);
                    String connectionStatus = "Bağlandı: "
                            + health.optString("name", "Aven Core") + " · " + modeLabel;
                    if (!serviceStarted) {
                        connectionStatus += "\nArka plan cihaz bağlantısı başlatılamadı. "
                                + "Aven'i açıkken yeniden bağlan.";
                    }
                    statusText.setText(connectionStatus);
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
                    if (coreControlStatusText != null) {
                        coreControlStatusText.setText(connectionError(error));
                    }
                    if (!coreAutoRecoveryAttempted && !embeddedCoreStarting) {
                        coreAutoRecoveryAttempted = true;
                        statusText.setText(
                                "Aven Core bağlantısı koptu; uygulama içindeki Core yeniden deneniyor."
                        );
                        if (toolsStatusText != null) {
                            setToolsStatus(false, "Aven Core yeniden başlatılıyor.");
                        }
                        startEmbeddedCore();
                    } else {
                        statusText.setText(connectionError(error));
                        if (toolsStatusText != null) {
                            setToolsStatus(false,
                                    "Aven Core yeniden bağlanamadı. Bağlan düğmesine dokunup tekrar dene.");
                        }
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
        String localNetOpsReply = handleLocalNetOpsCommand(text);
        if (localNetOpsReply != null) {
            if (chatSuggestionsContainer != null) chatSuggestionsContainer.setVisibility(View.GONE);
            appendChatBubble(userName, text, true);
            messageInput.setText("");
            appendChatBubble(assistantName, localNetOpsReply, false);
            if (messageStatusText != null) messageStatusText.setText("NetOps cihaz durumunu okudu.");
            if (speakReply) {
                setVoiceCaption("Altyazı: " + localNetOpsReply);
                speakResponse(localNetOpsReply);
            }
            return;
        }
        String localMusicReply = handleLocalMusicCommand(text);
        if (localMusicReply != null) {
            if (chatSuggestionsContainer != null) {
                chatSuggestionsContainer.setVisibility(View.GONE);
            }
            appendChatBubble(userName, text, true);
            messageInput.setText("");
            appendChatBubble(assistantName, localMusicReply, false);
            if (messageStatusText != null) {
                messageStatusText.setText("Aven cihazdaki müziği kontrol etti.");
            }
            if (speakReply) {
                setVoiceCaption("Altyazı: " + localMusicReply);
                speakResponse(localMusicReply);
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

    private String handleLocalMusicCommand(String input) {
        String command = normalizeMusicText(input);
        boolean list = command.contains("muzik listesi") || command.contains("sarki listesi")
                || command.equals("muzikleri listele") || command.equals("sarkilari listele")
                || command.equals("sarki cal") || command.equals("muzik cal")
                || command.equals("sarkilari goster");
        boolean pause = command.equals("duraklat") || command.contains("muzigi duraklat")
                || command.contains("muzik duraklat") || command.contains("sarkiyi duraklat");
        boolean resume = command.equals("devam") || command.equals("devam et")
                || command.contains("muzigi devam ettir") || command.contains("muzik devam et");
        boolean stop = command.contains("muzigi durdur") || command.contains("muzik durdur")
                || command.contains("sarkiyi durdur");
        boolean next = command.equals("sonraki") || command.contains("sonraki sarki")
                || command.contains("sonraki parca");
        boolean previous = command.equals("onceki") || command.contains("onceki sarki")
                || command.contains("onceki parca");
        boolean nowPlaying = command.equals("ne caliyor") || command.equals("calan sarki")
                || command.equals("hangi sarki caliyor");
        boolean playByName = command.startsWith("sarki cal ") || command.startsWith("muzik cal ")
                || command.startsWith("cal ") || command.matches("[0-9]+\\.? sarkiyi cal")
                || command.matches("[0-9]+\\.? sarki cal");
        if (!(list || pause || resume || stop || next || previous || nowPlaying || playByName)) {
            return null;
        }
        if (!media.hasPermission()) {
            requestAudioPermission();
            return "Telefondaki şarkı listesine erişmem için ses izni gerekiyor. İzni verince komutu tekrar yaz.";
        }
        if (list) {
            List<MediaLibrary.Track> tracks = media.tracks();
            if (tracks.isEmpty()) {
                return "Telefonda okunabilir müzik bulamadım.";
            }
            StringBuilder reply = new StringBuilder("Telefondaki şarkılar:\n");
            for (int index = 0; index < tracks.size() && index < 12; index++) {
                MediaLibrary.Track track = tracks.get(index);
                reply.append(index + 1).append(". ").append(track.title);
                if (track.artist != null && !track.artist.trim().isEmpty()
                        && !"<unknown>".equalsIgnoreCase(track.artist)) {
                    reply.append(" — ").append(track.artist);
                }
                reply.append('\n');
            }
            reply.append("Çalmak için ‘1. şarkıyı çal’ ya da şarkı adını yaz.");
            return reply.toString();
        }
        if (pause) {
            return media.pause() ? "Müziği duraklattım." : "Şu an duraklatılabilecek bir şarkı çalmıyor.";
        }
        if (resume) {
            return media.resume() ? "Müziğe devam ediyorum." : "Devam ettirecek bir şarkı yok. Önce bir şarkı seç.";
        }
        if (stop) {
            return media.stop() ? "Müziği durdurdum." : "Şu an çalan bir şarkı yok.";
        }
        if (next || previous) {
            boolean changed = next ? media.next() : media.previous();
            if (!changed) {
                return "Sırada geçilecek başka şarkı yok.";
            }
            try {
                JSONObject current = media.snapshot();
                return "Şimdi çalıyor: " + current.optString("title", "Bilinmeyen şarkı")
                        + " — " + current.optString("artist", "Bilinmeyen sanatçı");
            } catch (Exception ignored) {
                return "Şarkıyı değiştirdim.";
            }
        }
        if (nowPlaying) {
            try {
                JSONObject current = media.snapshot();
                if (!current.has("title")) {
                    return "Şu an Aven üzerinden başlatılmış bir şarkı çalmıyor.";
                }
                return "Şimdi çalıyor: " + current.optString("title") + " — "
                        + current.optString("artist", "Bilinmeyen sanatçı") + ". Durum: "
                        + current.optString("state", "bilinmiyor") + ".";
            } catch (Exception ignored) {
                return "Çalma durumu okunamadı.";
            }
        }
        String query = command;
        if (query.startsWith("sarki cal ")) {
            query = query.substring("sarki cal ".length()).trim();
        } else if (query.startsWith("muzik cal ")) {
            query = query.substring("muzik cal ".length()).trim();
        } else if (query.startsWith("cal ")) {
            query = query.substring("cal ".length()).trim();
        } else if (query.matches("[0-9]+\\.? sarkiyi cal")) {
            query = query.replaceAll("^([0-9]+).*", "$1");
        } else if (query.matches("[0-9]+\\.? sarki cal")) {
            query = query.replaceAll("^([0-9]+).*", "$1");
        }
        return media.playMatching(query)
                ? "Çalıyorum: " + media.currentTitle() + "."
                : "Bu adla telefonda bir şarkı bulamadım. ‘Müzik listesi’ yazarak seçenekleri görebilirsin.";
    }

    private String normalizeMusicText(String input) {
        return input.toLowerCase(new Locale("tr", "TR")).trim()
                .replace('ı', 'i').replace('ş', 's').replace('ğ', 'g')
                .replace('ü', 'u').replace('ö', 'o').replace('ç', 'c');
    }

    private void updateShizukuStatus() {
        String status;
        try {
            if (!Shizuku.pingBinder()) {
                status = "Shizuku çalışmıyor. Shizuku uygulamasını başlat, sonra yeniden denetle.";
            } else if (Shizuku.checkSelfPermission() != PackageManager.PERMISSION_GRANTED) {
                status = "Shizuku bulundu; Aven için kullanıcı izni bekleniyor.";
            } else {
                status = "Shizuku bağlı ve Aven yetkili. Servis UID: "
                        + Shizuku.getUid() + ". Yetkiyi Shizuku uygulamasından istediğin zaman kaldırabilirsin.";
            }
        } catch (RuntimeException error) {
            status = "Shizuku yanıt vermedi. Servisi yeniden başlatıp tekrar dene.";
        }
        if (shizukuTabStatusText != null) shizukuTabStatusText.setText(status);
    }

    private void updateUptimeDisplay() {
        if (appUptimeText == null) {
            return;
        }
        long elapsedSeconds = Math.max(0L,
                (SystemClock.elapsedRealtime() - PROCESS_STARTED_AT) / 1_000L);
        long hours = elapsedSeconds / 3_600L;
        long minutes = (elapsedSeconds % 3_600L) / 60L;
        long seconds = elapsedSeconds % 60L;
        String value = hours > 0
                ? String.format(Locale.ROOT, "%d sa %02d dk", hours, minutes)
                : minutes > 0
                ? String.format(Locale.ROOT, "%d dk %02d sn", minutes, seconds)
                : String.format(Locale.ROOT, "%d sn", seconds);
        appUptimeText.setText(value);
    }

    private String platformDescription() {
        return "Android " + Build.VERSION.RELEASE + " · API " + Build.VERSION.SDK_INT;
    }

    private void saveDeviceName() {
        if (nameInput == null) {
            return;
        }
        String deviceName = nameInput.getText().toString().trim();
        if (deviceName.isEmpty()) {
            nameInput.setError("Cihaz adı boş bırakılamaz.");
            return;
        }
        if (deviceName.length() > 80) {
            nameInput.setError("Cihaz adı 80 karakteri geçemez.");
            return;
        }
        coreSettingsPreferences.edit().putString(PREF_DEVICE_NAME, deviceName).apply();
        if (connectionNameInput != null) {
            connectionNameInput.setText(deviceName);
        }
        nameInput.setError(null);
        android.widget.Toast.makeText(this, "Cihaz adı kaydedildi.",
                android.widget.Toast.LENGTH_SHORT).show();
    }

    private void requestShizukuAccess() {
        try {
            if (!Shizuku.pingBinder()) {
                Intent launch = getPackageManager().getLaunchIntentForPackage(
                        "moe.shizuku.privileged.api"
                );
                if (launch != null) {
                    startActivity(launch);
                } else {
                    if (shizukuTabStatusText != null) shizukuTabStatusText.setText(
                            "Önce Shizuku uygulamasını kur. Android 11+ cihazlarda kablosuz hata ayıklamayla başlatabilirsin."
                    );
                }
                return;
            }
            if (Shizuku.checkSelfPermission() == PackageManager.PERMISSION_GRANTED) {
                updateShizukuStatus();
            } else {
                Shizuku.requestPermission(SHIZUKU_PERMISSION_REQUEST);
            }
        } catch (RuntimeException error) {
            if (shizukuTabStatusText != null) {
                shizukuTabStatusText.setText("Shizuku izni istenemedi. Servis durumunu denetle.");
            }
        }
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

    private LinkClient clientFromFields() {
        return coreClient();
    }

    private LinkClient coreClient() {
        return new LinkClient(CORE_URL, "");
    }

    private String connectionError(Exception error) {
        String detail = error.getMessage();
        if (detail == null || detail.trim().length() == 0) {
            detail = error.getClass().getSimpleName();
        }
        return "Aven Core'a bağlanılamadı. Uygulama içi Core başlatılıyor mu?\n"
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
        try {
            deviceName = Settings.Global.getString(
                    getContentResolver(), Settings.Global.DEVICE_NAME
            );
        } catch (RuntimeException ignored) {
            // Some vendor builds restrict direct access to the global device name.
        }
        return DeviceNameResolver.resolve(deviceName, Build.MODEL);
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
            coreControlStatusText.setText("Aven Core henüz hazır değil.");
            startEmbeddedCore();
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

    private void startEmbeddedCore() {
        if (embeddedCoreStarting || executor == null || executor.isShutdown()) {
            return;
        }
        embeddedCoreStarting = true;
        if (statusText != null) {
            statusText.setText("Aven Core uygulama içinde başlatılıyor...");
        }
        if (coreControlStatusText != null) {
            coreControlStatusText.setText("Aven Core yerel Python motoru başlatılıyor...");
        }
        executor.execute(() -> {
            try {
                Path coreRoot = getFilesDir().toPath().resolve("aven-core/current");
                if (!Files.isRegularFile(coreRoot.resolve(".aven-version"))) {
                    NativeAvnInstaller.installBundledAsset(
                            getApplicationContext(), null
                    );
                }
                Path home = getFilesDir().toPath().resolve("aven-home");
                String result = AvenCoreRuntime.start(
                        getApplicationContext(), coreRoot, home
                );
                runOnUiThread(() -> {
                    embeddedCoreStarting = false;
                    if (isFinishing() || statusText == null) return;
                    if (statusText != null) {
                        statusText.setText(result + " · Uygulama içi Core hazır.");
                    }
                    if (coreControlStatusText != null) {
                        coreControlStatusText.setText("Aven Core bu cihazda çalışıyor.");
                    }
                    connect();
                });
            } catch (Exception error) {
                runOnUiThread(() -> {
                    embeddedCoreStarting = false;
                    String message = "Aven Core uygulama içinde başlatılamadı: "
                            + safeError(error);
                    if (statusText != null) statusText.setText(message);
                    if (coreControlStatusText != null) {
                        coreControlStatusText.setText(message);
                    }
                    if (toolsStatusText != null) setToolsStatus(false, message);
                });
            }
        });
    }

    private void updateCoreFromGithub() {
        if (coreControlStatusText != null) {
            coreControlStatusText.setText("GitHub'dan Aven Core paketi indiriliyor...");
        }
        executor.execute(() -> {
            try {
                AvenCoreRuntime.stop(getApplicationContext());
                String result = NativeAvnInstaller.downloadLatestOrBundled(
                        getApplicationContext(),
                        AvnPackageSource.DEFAULT_INSTALL_URL,
                        message -> runOnUiThread(() -> {
                            if (coreControlStatusText != null) {
                                coreControlStatusText.setText(message);
                            }
                        })
                );
                runOnUiThread(() -> {
                    if (coreControlStatusText != null) {
                        coreControlStatusText.setText(result + "\nCore yeniden başlatılıyor...");
                    }
                    startEmbeddedCore();
                });
            } catch (Exception error) {
                runOnUiThread(() -> {
                    if (coreControlStatusText != null) {
                        coreControlStatusText.setText(
                                "Core güncellenemedi: " + safeError(error)
                        );
                    }
                    startEmbeddedCore();
                });
            }
        });
    }

    private void downloadGithubApk() {
        enqueueGithubDownload(
                GITHUB_APK_URL,
                "Aven-update",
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
                                        + "\nCore'u uygulama içindeki .avn kurulumuyla başlatabilirsin."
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
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O
                && !getPackageManager().canRequestPackageInstalls()) {
            packageDownloadStatusText.setText(
                    "Ayarlar'da Aven için bilinmeyen uygulama kurulumuna izin ver, "
                            + "sonra GitHub güncellemesini yeniden başlat."
            );
            try {
                startActivity(new Intent(
                        Settings.ACTION_MANAGE_UNKNOWN_APP_SOURCES,
                        Uri.parse("package:" + getPackageName())
                ));
            } catch (Exception error) {
                packageDownloadStatusText.setText(
                        "Android ayarlarından Aven'in uygulama kurma iznini aç."
                );
            }
            return;
        }
        Intent install = new Intent(Intent.ACTION_INSTALL_PACKAGE);
        install.setData(uri);
        install.putExtra(Intent.EXTRA_RETURN_RESULT, true);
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
        if (coreControlStatusText != null) {
            coreControlStatusText.setText("Aven uygulama içi Core yeniden başlatılıyor...");
        }
        executor.execute(() -> {
            try {
                AvenCoreRuntime.stop(getApplicationContext());
                String result = AvenCoreRuntime.start(
                        getApplicationContext(),
                        getFilesDir().toPath().resolve("aven-core/current"),
                        getFilesDir().toPath().resolve("aven-home")
                );
                runOnUiThread(() -> {
                    if (coreControlStatusText != null) {
                        coreControlStatusText.setText(result);
                    }
                    connect();
                });
            } catch (Exception error) {
                runOnUiThread(() -> {
                    if (coreControlStatusText != null) {
                        coreControlStatusText.setText(
                                "Core yeniden başlatılamadı: " + safeError(error)
                        );
                    }
                });
            }
        });
    }

    private void enterRebuildMode() {
        LinkClient client = coreClient();
        if (client == null) {
            showRebuildStatus("Aven Core henüz hazır değil.");
            startEmbeddedCore();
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

    private void playQuickChatSound() {
        if (quickChatPlayer != null) {
            quickChatPlayer.release();
            quickChatPlayer = null;
        }
        quickChatPlayer = MediaPlayer.create(this, R.raw.quick_chat_open);
        if (quickChatPlayer == null) {
            return;
        }
        quickChatPlayer.setOnCompletionListener(player -> {
            player.release();
            if (quickChatPlayer == player) {
                quickChatPlayer = null;
            }
        });
        quickChatPlayer.setOnErrorListener((player, what, extra) -> {
            player.release();
            if (quickChatPlayer == player) {
                quickChatPlayer = null;
            }
            return true;
        });
        quickChatPlayer.start();
    }

    private void playNetOpsOpenSound() {
        if (quickChatPlayer != null) {
            quickChatPlayer.release();
            quickChatPlayer = null;
        }
        quickChatPlayer = MediaPlayer.create(this, R.raw.netops_open);
        if (quickChatPlayer == null) return;
        quickChatPlayer.setOnCompletionListener(player -> {
            player.release();
            if (quickChatPlayer == player) quickChatPlayer = null;
        });
        quickChatPlayer.setOnErrorListener((player, what, extra) -> {
            player.release();
            if (quickChatPlayer == player) quickChatPlayer = null;
            return true;
        });
        quickChatPlayer.start();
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
        if (requestCode == AUDIO_PERMISSION_REQUEST) {
            if (grantResults.length == 0 || grantResults[0] != PackageManager.PERMISSION_GRANTED) {
                appendChatBubble(assistantName, "Müzik kontrolü için ses izni verilmedi.", false);
            }
            if (netOpsMusicText != null) {
                updateNowPlaying();
                View localTracks = deviceDashboard == null ? null
                        : ((ViewGroup) deviceDashboard).findViewWithTag("netops_local_tracks");
                if (localTracks instanceof LinearLayout) populateLocalTracks((LinearLayout) localTracks);
            }
            return;
        }
        if (requestCode == VOICE_PERMISSION_REQUEST) {
            if (grantResults.length > 0
                    && grantResults[0] == PackageManager.PERMISSION_GRANTED) {
                startVoiceInput();
            } else {
                setVoiceCaption("Altyazı kullanılamıyor: mikrofon izni verilmedi.");
            }
            return;
        }
        if (requestCode == HEY_AVEN_MIC_PERMISSION_REQUEST) {
            if (grantResults.length > 0
                    && grantResults[0] == PackageManager.PERMISSION_GRANTED) {
                continueHeyAvenEnable();
            } else {
                heyAvenEnablePending = false;
                setHeyAvenDisabled("Hey Aven için mikrofon izni gerekli.");
            }
            return;
        }
        if (requestCode == HEY_AVEN_NOTIFICATION_PERMISSION_REQUEST) {
            if (grantResults.length > 0
                    && grantResults[0] == PackageManager.PERMISSION_GRANTED) {
                continueHeyAvenEnable();
            } else {
                heyAvenEnablePending = false;
                setHeyAvenDisabled("Dinlemeyi görünür tutmak için bildirim izni gerekli.");
            }
            return;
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
        Shizuku.removeRequestPermissionResultListener(shizukuPermissionListener);
        if (shizukuServiceArgs != null && shizukuServiceConnection != null) {
            try {
                Shizuku.unbindUserService(shizukuServiceArgs, shizukuServiceConnection, true);
            } catch (RuntimeException ignored) {
                // The Shizuku service may already have stopped.
            }
        }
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
        if (quickChatPlayer != null) {
            quickChatPlayer.release();
            quickChatPlayer = null;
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
