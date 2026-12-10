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
        ["termux-tts-speak", "-l", "tr-TR", "Merhaba Deniz"],
    ]


def test_audio_reports_missing_termux_api_instead_of_faking_playback(tmp_path):
    track = tmp_path / "demo.mp3"
    track.write_bytes(b"audio")
    tools = AudioTools(which=lambda _name: False)

    response = tools.action(f"çal {track}")

    assert "Termux:API" in response
    assert "kurulu değil" in response
