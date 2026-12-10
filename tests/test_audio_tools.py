from subprocess import CompletedProcess

from aven.audio_tools import AudioTools


def test_audio_player_uses_termux_api_for_a_local_track(tmp_path):
    track = tmp_path / "demo.mp3"
    track.write_bytes(b"audio")
    calls = []

    def runner(args, **kwargs):
        calls.append(list(args))
        return CompletedProcess(args, 0, "", "")

    tools = AudioTools(
        runner=runner,
        which=lambda name: name == "termux-media-player",
    )

    response = tools.action(f"çal {track}")

    assert "başladı" in response.lower()
    assert calls == [["termux-media-player", "play", str(track)]]


def test_audio_controls_volume_and_turkish_speech_with_termux_api():
    calls = []

    def runner(args, **kwargs):
        calls.append(list(args))
        return CompletedProcess(args, 0, "", "")

    tools = AudioTools(
        runner=runner,
        which=lambda name: name in {"termux-volume", "termux-tts-speak"},
    )

    assert "%60" in tools.action("ses 60")
    assert "seslendirildi" in tools.action("söyle Merhaba Deniz").lower()
    assert calls == [
        ["termux-volume", "music", "60"],
        [
            "termux-tts-speak",
            "-l",
            "tr-TR",
            "-s",
            "MUSIC",
            "Merhaba Deniz",
        ],
    ]


def test_audio_short_music_commands_pause_and_resume():
    calls = []

    def runner(args, **kwargs):
        calls.append(list(args))
        return CompletedProcess(args, 0, "", "")

    tools = AudioTools(
        runner=runner,
        which=lambda name: name == "termux-media-player",
    )

    assert "duraklatıldı" in tools.action("dur")
    assert "devam etti" in tools.action("devam")
    assert calls == [
        ["termux-media-player", "pause"],
        ["termux-media-player", "play"],
    ]


def test_audio_status_reports_a_missing_termux_api_companion_app():
    def runner(args, **kwargs):
        return CompletedProcess(args, 1, "", "Termux:API app is missing")

    tools = AudioTools(
        runner=runner,
        which=lambda name: name == "termux-media-player",
    )

    report = tools.status()

    assert "yardımcı uygulama" in report.lower()


def test_audio_reports_missing_termux_api_instead_of_faking_playback(tmp_path):
    track = tmp_path / "demo.mp3"
    track.write_bytes(b"audio")
    tools = AudioTools(which=lambda _name: False)

    response = tools.action(f"çal {track}")

    assert "Termux:API" in response
    assert "yardımcı uygulaması" in response


def test_short_music_phrases_show_a_local_track_list(tmp_path):
    music_dir = tmp_path / "Music"
    music_dir.mkdir()
    (music_dir / "Bir Sarki.mp3").write_bytes(b"audio")
    (music_dir / "Ikinci Parca.ogg").write_bytes(b"audio")

    tools = AudioTools(which=lambda _name: False, music_roots=[music_dir])

    response = tools.natural_action("şarkı çal")

    assert "Müzik listesi" in response
    assert "1. Bir Sarki.mp3" in response
    assert "2. Ikinci Parca.ogg" in response
    assert "termux" not in response.casefold()


def test_selected_track_number_is_played_from_the_local_list(tmp_path):
    music_dir = tmp_path / "Music"
    music_dir.mkdir()
    first = music_dir / "Bir Sarki.mp3"
    second = music_dir / "Ikinci Parca.ogg"
    first.write_bytes(b"audio")
    second.write_bytes(b"audio")
    calls = []

    def runner(args, **kwargs):
        calls.append(list(args))
        return CompletedProcess(args, 0, "", "")

    tools = AudioTools(
        runner=runner,
        which=lambda name: name == "termux-media-player",
        music_roots=[music_dir],
    )

    response = tools.action("çal 2")

    assert "başladı" in response.lower()
    assert calls == [["termux-media-player", "play", str(second)]]


def test_track_opens_with_termux_builtin_player_without_termux_api(tmp_path):
    track = tmp_path / "Bir Sarki.mp3"
    track.write_bytes(b"audio")
    calls = []

    def runner(args, **kwargs):
        calls.append(list(args))
        return CompletedProcess(args, 0, "", "")

    tools = AudioTools(
        runner=runner,
        which=lambda name: name == "termux-open",
    )

    response = tools.action(f"çal {track}")

    assert "varsayılan" in response.lower()
    assert calls == [["termux-open", str(track)]]


def test_failed_termux_api_play_falls_back_to_builtin_player(tmp_path):
    track = tmp_path / "Bir Sarki.mp3"
    track.write_bytes(b"audio")
    calls = []

    def runner(args, **kwargs):
        calls.append(list(args))
        if list(args)[:2] == ["termux-media-player", "play"]:
            return CompletedProcess(args, 1, "", "Termux:API app is missing")
        return CompletedProcess(args, 0, "", "")

    tools = AudioTools(
        runner=runner,
        which=lambda name: name in {"termux-media-player", "termux-open"},
    )

    response = tools.action(f"çal {track}")

    assert "varsayılan" in response.lower()
    assert calls == [
        ["termux-media-player", "play", str(track)],
        ["termux-open", str(track)],
    ]
