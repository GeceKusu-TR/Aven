def test_aven_exposes_current_version():
    import aven

    assert aven.__version__ == "7.0.0"


def test_runtime_and_development_requirements_are_separate():
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    runtime = (root / "requirements.txt").read_text(encoding="utf-8")
    development = (root / "requirements-dev.txt").read_text(encoding="utf-8")

    assert "requests" in runtime
    assert "beautifulsoup4" in runtime
    assert "pytest" not in runtime
    assert "pytest" in development


def test_termux_distribution_files_are_present():
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]

    assert (root / ".gitignore").exists()
    assert (root / "install.sh").exists()
    assert (root / "quick_install.sh").exists()
    assert (root / "aven_launcher.sh").exists()
    assert (root / "termux_setup.sh").exists()
    assert (root / "termux_update.sh").exists()
    assert "install.sh" in (root / "termux_setup.sh").read_text(
        encoding="utf-8"
    )


def test_aven_link_project_and_clone_guide_are_present():
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    android_project = root / "android" / "aven-link"

    assert (android_project / "gradlew").exists()
    assert (android_project / "gradlew.bat").exists()
    assert (android_project / "app" / "src" / "main" / "AndroidManifest.xml").exists()
    assert (root / "AVEN_LINK.md").exists()
    assert (root / "scripts" / "build_aven_link.ps1").exists()
    assert (root / "scripts" / "build_recovery_bundle.py").exists()
    assert (root / "aven" / "recovery.py").exists()
    assert (root / "scripts" / "build_aven_link.sh").exists()
    assert (root / ".github" / "workflows" / "aven-link.yml").exists()

    gitignore = (root / ".gitignore").read_text(encoding="utf-8")
    assert "android/**/build/" in gitignore
    assert "android/**/local.properties" in gitignore


def test_aven_link_branding_asset_and_splash_are_present():
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    android_root = root / "android" / "aven-link" / "app" / "src" / "main"
    activity = (
        android_root / "java" / "tr" / "netoapps" / "avenlink" / "MainActivity.java"
    ).read_text(encoding="utf-8")

    assert (android_root / "res" / "drawable" / "aven_link_logo.png").exists()
    assert "buildSplashView" in activity
    assert "aven_link_logo" in activity
    assert "Ayarlar / Aven kurulum ipucu" in activity


def test_aven_link_uses_bottom_tabs_for_tools_chat_and_settings():
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    activity = (
        root
        / "android"
        / "aven-link"
        / "app"
        / "src"
        / "main"
        / "java"
        / "tr"
        / "netoapps"
        / "avenlink"
        / "MainActivity.java"
    ).read_text(encoding="utf-8")

    assert "Cihaz araçları" in activity
    assert "Sohbet" in activity
    assert "Ayarlar" in activity
    assert "buildTabBar" in activity
    assert "showTab" in activity


def test_aven_link_uses_material_you_components_instead_of_hand_drawn_controls():
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    activity = (
        root
        / "android"
        / "aven-link"
        / "app"
        / "src"
        / "main"
        / "java"
        / "tr"
        / "netoapps"
        / "avenlink"
        / "MainActivity.java"
    ).read_text(encoding="utf-8")
    build_gradle = (root / "android" / "aven-link" / "app" / "build.gradle").read_text(
        encoding="utf-8"
    )
    themes = (
        root
        / "android"
        / "aven-link"
        / "app"
        / "src"
        / "main"
        / "res"
        / "values"
        / "themes.xml"
    ).read_text(encoding="utf-8")

    assert "com.google.android.material:material" in build_gradle
    assert "Theme.Material3" in themes
    assert "DynamicColors" in activity
    assert "MaterialButton" in activity
    assert "MaterialCardView" in activity


def test_aven_link_separates_navigation_labels_and_core_status_content():
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    activity = (
        root
        / "android"
        / "aven-link"
        / "app"
        / "src"
        / "main"
        / "java"
        / "tr"
        / "netoapps"
        / "avenlink"
        / "MainActivity.java"
    ).read_text(encoding="utf-8")

    assert "navigationItem" in activity
    assert "Cihaz köprüsü" in activity
    assert "coreCard.addView(coreContent, fullWidthParams())" in activity
    assert "MaterialButton" in activity
    assert "TextInputLayout" in activity


def test_aven_link_service_supports_tokenless_local_core():
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    service = (
        root
        / "android"
        / "aven-link"
        / "app"
        / "src"
        / "main"
        / "java"
        / "tr"
        / "netoapps"
        / "avenlink"
        / "LinkService.java"
    ).read_text(encoding="utf-8")

    assert "url == null || url.trim().length() == 0" in service
    assert "token == null || token.trim().length() == 0" not in service


def test_aven_link_uses_obsidian_status_pill_and_icon_actions():
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    activity_path = (
        root
        / "android"
        / "aven-link"
        / "app"
        / "src"
        / "main"
        / "java"
        / "tr"
        / "netoapps"
        / "avenlink"
        / "MainActivity.java"
    )
    activity = activity_path.read_text(encoding="utf-8")
    night_colors = (
        root
        / "android"
        / "aven-link"
        / "app"
        / "src"
        / "main"
        / "res"
        / "values-night"
        / "colors.xml"
    ).read_text(encoding="utf-8")
    drawables = root / "android" / "aven-link" / "app" / "src" / "main" / "res" / "drawable"

    assert "#0A0D0C" in night_colors
    assert "#141917" in night_colors
    assert "statusPill" in activity
    assert "ObjectAnimator" in activity
    assert "setIconResource" in activity
    assert "setSingleLine(true)" in activity
    assert (drawables / "ic_device_link.xml").exists()
    assert (drawables / "ic_music_note.xml").exists()
    assert (drawables / "ic_chat_bubble.xml").exists()
    assert (drawables / "ic_chevron_right.xml").exists()


def test_aven_link_integrates_the_reference_screen_structure():
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    activity = (
        root
        / "android"
        / "aven-link"
        / "app"
        / "src"
        / "main"
        / "java"
        / "tr"
        / "netoapps"
        / "avenlink"
        / "MainActivity.java"
    ).read_text(encoding="utf-8")

    assert "buildDeviceDashboard" in activity
    assert "buildReferenceSettings" in activity
    assert "buildMusicPanel" in activity
    assert "Aven Core" in activity
    assert "Pil" in activity
    assert "Bellek" in activity
    assert "Ağ" in activity
    assert "Sıradaki" in activity
    assert "Mesaj yaz" in activity
    assert "Arka planda bağlantı" in activity
    assert "Bildirimler" in activity
    assert 'CORE_VERSION = "7.0.0"' in activity


def test_aven_link_exposes_real_core_memory_training_and_restart_controls():
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    activity = (
        root
        / "android"
        / "aven-link"
        / "app"
        / "src"
        / "main"
        / "java"
        / "tr"
        / "netoapps"
        / "avenlink"
        / "MainActivity.java"
    ).read_text(encoding="utf-8")
    client = (
        root
        / "android"
        / "aven-link"
        / "app"
        / "src"
        / "main"
        / "java"
        / "tr"
        / "netoapps"
        / "avenlink"
        / "LinkClient.java"
    ).read_text(encoding="utf-8")

    assert "Aven hafızası ve eğitim" in activity
    assert "startCoreTraining" in activity
    assert "restartCore" in activity
    assert "pollCoreRestart" in activity
    assert "startCoreInTermux" in activity
    assert "GitHub'dan güncelle" in activity
    assert "public JSONObject control()" in client
    assert "public JSONObject restartCore()" in client
    assert "public JSONObject updateCore()" in client


def test_aven_link_requests_termux_run_command_permission_before_dispatch():
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    activity = (
        root
        / "android"
        / "aven-link"
        / "app"
        / "src"
        / "main"
        / "java"
        / "tr"
        / "netoapps"
        / "avenlink"
        / "MainActivity.java"
    ).read_text(encoding="utf-8")

    assert "TERMUX_RUN_COMMAND_PERMISSION" in activity
    assert '"com.termux.permission.RUN_COMMAND"' in activity
    assert "checkSelfPermission(TERMUX_RUN_COMMAND_PERMISSION)" in activity
    assert "requestPermissions" in activity
    assert "TERMUX_COMMAND_PERMISSION_REQUEST" in activity
    assert "onRequestPermissionsResult" in activity


def test_aven_link_supports_sequential_volume_button_rebuild_gesture():
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    activity = (
        root
        / "android"
        / "aven-link"
        / "app"
        / "src"
        / "main"
        / "java"
        / "tr"
        / "netoapps"
        / "avenlink"
        / "MainActivity.java"
    ).read_text(encoding="utf-8")

    assert "REBUILD_GESTURE_WINDOW_MS" in activity
    assert "registerRebuildGesture" in activity
    assert "dispatchKeyEvent" in activity
    assert "KEYCODE_VOLUME_UP" in activity
    assert "KEYCODE_VOLUME_DOWN" in activity


def test_aven_link_persists_core_settings_when_core_is_offline():
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    activity = (
        root
        / "android"
        / "aven-link"
        / "app"
        / "src"
        / "main"
        / "java"
        / "tr"
        / "netoapps"
        / "avenlink"
        / "MainActivity.java"
    ).read_text(encoding="utf-8")

    assert "SharedPreferences" in activity
    assert "CORE_SETTINGS_PREFERENCES" in activity
    assert '"aven_link_settings"' in activity
    assert "restoreLocalCoreSettings" in activity
    assert "persistLocalCoreSettings" in activity
    assert "Ayarlar cihazda kaydedildi" in activity


def test_aven_link_chat_has_a_real_conversation_surface_and_progress_copy():
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    activity = (
        root
        / "android"
        / "aven-link"
        / "app"
        / "src"
        / "main"
        / "java"
        / "tr"
        / "netoapps"
        / "avenlink"
        / "MainActivity.java"
    ).read_text(encoding="utf-8")

    assert "Temizle" in activity
    assert "Cihaz durumunu göster" in activity
    assert "Aven ne yapabilir?" in activity
    assert "Yazıyor..." in activity
    assert "startTypingAnimation" in activity
    assert "animateChatMessage" in activity
    assert "Mesaj gönderilemedi." in activity
    assert "scrollToChatBottom" in activity
    assert "setMaxLines(5)" in activity
    assert "Aven Core tokenı" in activity
    assert "PREF_CORE_TOKEN" in activity
    assert "kayıt işlendi." in activity
    assert "benzersiz" in activity
    assert "trainingTotal" in activity


def test_aven_link_uses_core_profile_name_for_chat_labels():
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    activity = (
        root
        / "android"
        / "aven-link"
        / "app"
        / "src"
        / "main"
        / "java"
        / "tr"
        / "netoapps"
        / "avenlink"
        / "MainActivity.java"
    ).read_text(encoding="utf-8")

    assert 'private String assistantName = "Aven";' in activity
    assert 'private String userName = "Sen";' in activity
    assert 'health.optString("assistant_name", "Aven")' in activity
    assert 'response.optString("assistant_name", assistantName)' in activity
    assert 'field("Kullanıcı adı", "Telefon adı", false)' in activity
    assert "connectionNameInput" in activity
    assert "hasRemoteUserName" in activity
    assert 'Settings.Global.DEVICE_NAME' in activity
    assert "saveUserName" in activity
    assert "phoneIdentityName" in activity
    assert "appendChatBubble(userName, text, true)" in activity
    assert 'appendChatBubble(assistantName, reply, false)' in activity


def test_aven_link_chat_does_not_restore_keyboard_when_switching_tabs():
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    activity = (
        root
        / "android"
        / "aven-link"
        / "app"
        / "src"
        / "main"
        / "java"
        / "tr"
        / "netoapps"
        / "avenlink"
        / "MainActivity.java"
    ).read_text(encoding="utf-8")

    assert "hideChatKeyboard" in activity
    assert "messageInput.clearFocus()" in activity
    assert "requestChatSurfaceFocus" in activity
    assert "setFocusableInTouchMode(false)" in activity
    assert "setShowSoftInputOnFocus(false)" in activity
    assert "SOFT_INPUT_ADJUST_RESIZE" in activity
    assert "setOnApplyWindowInsetsListener" in activity
    assert "WindowInsets.Type.ime()" in activity
    assert "bottomNavigation.getHeight()" in activity
    assert "Math.max(0, imeBottom - bottomNavigation.getHeight())" in activity
    assert "tabContent.setPadding(0, 0, 0, imeBottom)" in activity


def test_aven_link_voice_chat_has_native_speech_and_caption_flow():
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    activity = (
        root
        / "android"
        / "aven-link"
        / "app"
        / "src"
        / "main"
        / "java"
        / "tr"
        / "netoapps"
        / "avenlink"
        / "MainActivity.java"
    ).read_text(encoding="utf-8")
    manifest = (
        root
        / "android"
        / "aven-link"
        / "app"
        / "src"
        / "main"
        / "AndroidManifest.xml"
    ).read_text(encoding="utf-8")

    assert "SpeechRecognizer" in activity
    assert "RecognitionListener" in activity
    assert "TextToSpeech" in activity
    assert "startVoiceInput" in activity
    assert "speakResponse" in activity
    assert "EXTRA_PARTIAL_RESULTS" in activity
    assert "EXTRA_PREFER_OFFLINE" in activity
    assert "Manifest.permission.RECORD_AUDIO" in activity
    assert "sendMessage(true)" in activity
    assert "Altyazı" in activity
    assert "Duyduğum" in activity
    assert 'android.permission.RECORD_AUDIO' in manifest
    assert 'android:icon="@drawable/aven_link_logo"' in manifest
    assert 'android:roundIcon="@drawable/aven_link_logo"' in manifest


def test_aven_link_can_download_github_apk_and_core_package_without_termux():
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    activity = (
        root
        / "android"
        / "aven-link"
        / "app"
        / "src"
        / "main"
        / "java"
        / "tr"
        / "netoapps"
        / "avenlink"
        / "MainActivity.java"
    ).read_text(encoding="utf-8")
    manifest = (
        root
        / "android"
        / "aven-link"
        / "app"
        / "src"
        / "main"
        / "AndroidManifest.xml"
    ).read_text(encoding="utf-8")

    assert "DownloadManager" in activity
    assert "Aven Link APK'sını indir" in activity
    assert "Aven kaynak paketini indir" in activity
    assert "GeceKusu-TR/Aven/raw/main/downloads/Aven-Link-debug.apk" in activity
    assert "GeceKusu-TR/Aven/archive/refs/heads/main.zip" in activity
    assert "REQUEST_INSTALL_PACKAGES" not in manifest
    assert "WRITE_EXTERNAL_STORAGE" not in manifest
