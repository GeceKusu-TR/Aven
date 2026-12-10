package tr.netoapps.avenlink;

import android.Manifest;
import android.app.Activity;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.os.Build;
import android.os.Bundle;
import android.view.View;
import android.widget.Button;
import android.widget.EditText;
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

    private EditText urlInput;
    private EditText nameInput;
    private EditText messageInput;
    private TextView statusText;
    private ExecutorService executor;
    private MediaLibrary media;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        executor = Executors.newSingleThreadExecutor();
        media = new MediaLibrary(this);
        setContentView(buildView());
    }

    private View buildView() {
        ScrollView scroll = new ScrollView(this);
        LinearLayout root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        int padding = dp(18);
        root.setPadding(padding, padding, padding, padding);

        TextView title = new TextView(this);
        title.setText("Aven Link");
        title.setTextSize(28);
        root.addView(title);

        TextView subtitle = new TextView(this);
        subtitle.setText("Termux ile yerel bağlantı için önce: aven serve");
        root.addView(subtitle);

        Button setup = button("Ayarlar / Aven kurulum ipucu");
        TextView setupHint = new TextView(this);
        setupHint.setText(
                "Termux'ta önce Aven'i kur:\n"
                        + "1) Termux'u aç.\n"
                        + "2) pkg update -y && pkg install -y curl\n"
                        + "3) curl -fsSL https://raw.githubusercontent.com/GeceKusu-TR/Aven/main/quick_install.sh | bash\n"
                        + "4) Kurulum bitince aven serve yaz.\n"
                        + "5) Bu ekranda http://127.0.0.1:8765 ile bağlan."
        );
        setupHint.setVisibility(View.GONE);
        setupHint.setPadding(0, dp(8), 0, dp(8));
        root.addView(setup);
        root.addView(setupHint);

        urlInput = field("Aven Core adresi", "http://127.0.0.1:8765");
        nameInput = field("Cihaz adı", "Aven Telefon");
        root.addView(urlInput);
        root.addView(nameInput);

        LinearLayout connectionButtons = new LinearLayout(this);
        Button connect = button("Termux / Core'a bağlan");
        Button disconnect = button("Bağlantıyı kes");
        connectionButtons.addView(connect, weightParams());
        connectionButtons.addView(disconnect, weightParams());
        root.addView(connectionButtons);

        statusText = new TextView(this);
        statusText.setText("Bağlantı kapalı.");
        statusText.setPadding(0, dp(12), 0, dp(12));
        root.addView(statusText);

        Button music = button("Müzikleri listele");
        root.addView(music);

        messageInput = field("Aven'e mesaj", "Merhaba Aven");
        root.addView(messageInput);
        Button send = button("Mesaj gönder");
        root.addView(send);

        connect.setOnClickListener(view -> connect());
        setup.setOnClickListener(view -> setupHint.setVisibility(
                setupHint.getVisibility() == View.VISIBLE ? View.GONE : View.VISIBLE
        ));
        disconnect.setOnClickListener(view -> {
            LinkService.stop(this);
            statusText.setText("Bağlantı kapatıldı.");
        });
        music.setOnClickListener(view -> listMusic());
        send.setOnClickListener(view -> sendMessage());
        return scrollAndFill(scroll, root);
    }

    private void connect() {
        requestNotificationPermission();
        final String url = urlInput.getText().toString().trim();
        final String name = LinkClient.normalizeName(nameInput.getText().toString());
        if (url.length() == 0) {
            statusText.setText("Termux adresi gerekli: http://127.0.0.1:8765");
            return;
        }
        statusText.setText("Aven Core deneniyor...");
        executor.execute(() -> {
            try {
                LinkClient client = new LinkClient(url, "");
                JSONObject health = client.health();
                LinkService.start(this, url, "", name);
                runOnUiThread(() -> statusText.setText(
                        "Bağlandı: " + health.optString("name", "Aven Core")
                ));
            } catch (Exception error) {
                runOnUiThread(() -> statusText.setText(
                        "Bağlantı kurulamadı: " + error.getMessage()
                ));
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
                runOnUiThread(() -> statusText.setText("Mesaj gönderilemedi: " + error.getMessage()));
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
            statusText.setText("Termux adresi gerekli: http://127.0.0.1:8765");
            return null;
        }
        return new LinkClient(url, "");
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

    private EditText field(String hint, String value) {
        EditText field = new EditText(this);
        field.setHint(hint);
        field.setText(value);
        field.setSingleLine(true);
        field.setPadding(0, dp(8), 0, dp(8));
        return field;
    }

    private Button button(String label) {
        Button button = new Button(this);
        button.setText(label);
        return button;
    }

    private LinearLayout.LayoutParams weightParams() {
        return new LinearLayout.LayoutParams(0, LinearLayout.LayoutParams.WRAP_CONTENT, 1f);
    }

    private View scrollAndFill(ScrollView scroll, LinearLayout root) {
        scroll.addView(root, new ScrollView.LayoutParams(
                ScrollView.LayoutParams.MATCH_PARENT,
                ScrollView.LayoutParams.WRAP_CONTENT
        ));
        return scroll;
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
