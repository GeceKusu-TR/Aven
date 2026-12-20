package tr.netoapps.avenlink;

import android.content.ComponentName;
import android.content.Context;
import android.media.MediaMetadata;
import android.media.session.MediaController;
import android.media.session.MediaSessionManager;
import android.media.session.PlaybackState;
import android.provider.Settings;
import android.text.TextUtils;
import android.graphics.Bitmap;

import java.util.List;

final class NowPlayingBridge {
    static final class TrackState {
        final String title;
        final String artist;
        final String app;
        final boolean playing;
        final Bitmap artwork;
        final MediaController controller;

        TrackState(String title, String artist, String app, boolean playing,
                   Bitmap artwork, MediaController controller) {
            this.title = title;
            this.artist = artist;
            this.app = app;
            this.playing = playing;
            this.artwork = artwork;
            this.controller = controller;
        }
    }

    private NowPlayingBridge() {}

    static boolean hasAccess(Context context) {
        String enabled = Settings.Secure.getString(
                context.getContentResolver(), "enabled_notification_listeners");
        return enabled != null && enabled.contains(context.getPackageName());
    }

    static TrackState current(Context context) {
        if (!hasAccess(context)) return null;
        MediaSessionManager manager = (MediaSessionManager)
                context.getSystemService(Context.MEDIA_SESSION_SERVICE);
        if (manager == null) return null;
        try {
            List<MediaController> sessions = manager.getActiveSessions(
                    new ComponentName(context, MediaSessionNotificationListener.class));
            MediaController selected = null;
            for (MediaController session : sessions) {
                PlaybackState state = session.getPlaybackState();
                if (state != null && state.getState() == PlaybackState.STATE_PLAYING) {
                    selected = session;
                    break;
                }
                if (selected == null && session.getMetadata() != null) selected = session;
            }
            if (selected == null) return null;
            MediaMetadata metadata = selected.getMetadata();
            if (metadata == null) return null;
            String title = metadata.getString(MediaMetadata.METADATA_KEY_TITLE);
            String artist = metadata.getString(MediaMetadata.METADATA_KEY_ARTIST);
            if (TextUtils.isEmpty(title)) return null;
            PlaybackState state = selected.getPlaybackState();
            Bitmap artwork = metadata.getBitmap(MediaMetadata.METADATA_KEY_ART);
            if (artwork == null) artwork = metadata.getBitmap(MediaMetadata.METADATA_KEY_ALBUM_ART);
            return new TrackState(title, TextUtils.isEmpty(artist) ? "Bilinmeyen sanatçı" : artist,
                    selected.getPackageName(), state != null
                    && state.getState() == PlaybackState.STATE_PLAYING, artwork, selected);
        } catch (SecurityException ignored) {
            return null;
        }
    }
}
