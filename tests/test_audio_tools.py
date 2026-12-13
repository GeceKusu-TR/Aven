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


import subprocess
import pytest


def test_audio_track_scan_skips_inaccessible_paths_and_duplicate_files(monkeypatch, tmp_path):
    from pathlib import Path
    first = tmp_path / "one"
    second = tmp_path / "two"
    first.mkdir()
    second.mkdir()
    broken = tmp_path / "broken"
    broken.mkdir()
    shared = tmp_path / "shared.mp3"
    shared.write_bytes(b"x")
    original_rglob = Path.rglob
    original_is_file = Path.is_file
    def duplicate_rglob(self, pattern):
        if self in {first, second}:
            return iter([shared])
        if self == tmp_path / "broken":
            raise OSError("permission denied")
        return original_rglob(self, pattern)
    def sometimes_inaccessible(self):
        if self == shared:
            raise OSError("permission denied")
        return original_is_file(self)
    monkeypatch.setattr(Path, "rglob", duplicate_rglob)
    assert len(AudioTools(which=lambda _: False, music_roots=[first, second])._tracks()) == 1
    monkeypatch.setattr(Path, "is_file", sometimes_inaccessible)
    assert AudioTools(which=lambda _: False, music_roots=[first])._tracks() == []
    assert AudioTools(which=lambda _: False, music_roots=[tmp_path / "broken"])._tracks() == []


def test_audio_default_runner_passes_safe_subprocess_options(monkeypatch):
    import aven.audio_tools as audio

    captured = {}

    def fake_run(args, **kwargs):
        captured["args"] = args
        captured["kwargs"] = kwargs
        return CompletedProcess(args, 0, "", "")

    monkeypatch.setattr(audio.subprocess, "run", fake_run)
    audio._run_command(("cmd", "arg"))
    assert captured["args"] == ["cmd", "arg"]
    assert captured["kwargs"]["timeout"] == 8
    assert captured["kwargs"]["text"] is True
    assert captured["kwargs"]["capture_output"] is True
    audio._run_command(("cmd",), timeout=2)
    assert captured["kwargs"]["timeout"] == 2


def test_audio_track_roots_are_deduplicated_and_tracks_are_filtered_sorted_and_bounded(tmp_path):
    music = tmp_path / "Music"
    music.mkdir()
    (music / "z.MP3").write_bytes(b"x")
    (music / "a.wav").write_bytes(b"x")
    (music / "ignore.txt").write_text("x", encoding="utf-8")
    tools = AudioTools(which=lambda _: False, music_roots=[music, str(music), music])
    assert len(tools._music_roots) == 1
    assert [p.name for p in tools._tracks()] == ["a.wav", "z.MP3"]
    assert "Müzik listesi boş" in AudioTools(which=lambda _: False, music_roots=[tmp_path / "missing"]).list_tracks()

    for i in range(55):
        (music / f"track-{i:02}.mp3").write_bytes(b"x")
    assert len(tools._tracks()) == 50


def test_audio_resolves_track_number_name_and_explicit_path(tmp_path):
    music = tmp_path / "Music"
    music.mkdir()
    track = music / "Demo.MP3"
    track.write_bytes(b"x")
    tools = AudioTools(which=lambda _: False, music_roots=[music])

    assert tools._resolve_track("1") == track
    assert tools._resolve_track("demo.mp3") == track
    assert tools._resolve_track(str(track)) == track
    assert isinstance(tools._resolve_track("0"), str)
    assert isinstance(tools._resolve_track("2"), str)


@pytest.mark.parametrize("error", [FileNotFoundError("missing"), OSError("io"), subprocess.TimeoutExpired("cmd", 1)])
def test_audio_command_runner_failures_are_reported_as_unavailable(error):
    tools = AudioTools(runner=lambda *_a, **_k: (_ for _ in ()).throw(error), which=lambda _: True)
    assert tools._run(["cmd"]) is None


def test_audio_command_finder_oserror_is_treated_as_missing():
    tools = AudioTools(which=lambda _: (_ for _ in ()).throw(OSError("no path")))
    assert not tools._has("termux-open")


def test_audio_media_state_uses_builtin_or_permission_fallbacks():
    assert AudioTools(which=lambda name: name == "termux-open")._media_player_state() == "varsayılan oynatıcı"
    assert AudioTools(which=lambda _: False)._media_player_state() == "eksik"

    no_open = AudioTools(
        runner=lambda args, **kwargs: CompletedProcess(args, 1, "", ""),
        which=lambda name: name == "termux-media-player",
    )
    assert no_open._media_player_state() == "yardımcı uygulama/izin eksik"

    ready = AudioTools(
        runner=lambda args, **kwargs: CompletedProcess(args, 0, "", ""),
        which=lambda name: name == "termux-media-player",
    )
    assert ready._media_player_state() == "hazır"


def test_audio_status_reports_each_capability_state():
    available = {"termux-media-player", "termux-volume", "termux-tts-speak", "termux-speech-to-text"}
    tools = AudioTools(
        runner=lambda args, **kwargs: CompletedProcess(args, 0, "", ""),
        which=lambda name: name in available,
    )
    report = tools.status()
    assert "Müzik oynatıcı: hazır" in report
    assert "Ses seviyesi: hazır" in report
    assert "Metin seslendirme: hazır" in report
    assert "Mikrofon: hazır" in report
    assert "Mikrofon: eksik" in AudioTools(which=lambda _: False).status()


def test_audio_play_reports_missing_file_invalid_number_and_empty_value(tmp_path):
    tools = AudioTools(which=lambda _: False, music_roots=[tmp_path])
    assert "Müzik listesi boş" in tools.play("")
    assert "numarası geçersiz" in tools.play("1")
    assert "bulunamadı" in tools.play(str(tmp_path / "absent.mp3"))


def test_audio_play_reports_failure_when_api_and_both_fallbacks_fail(tmp_path):
    track = tmp_path / "track.mp3"
    track.write_bytes(b"x")

    def runner(args, **kwargs):
        return CompletedProcess(args, 1, "", "failed")

    tools = AudioTools(
        runner=runner,
        which=lambda name: name in {"termux-media-player", "termux-open", "am"},
    )
    assert "Müzik başlatılamadı" in tools.play(str(track))


def test_audio_builtin_player_uses_am_and_reports_failure_on_both_methods(tmp_path):
    track = tmp_path / "track.mp3"
    track.write_bytes(b"x")
    calls = []

    def runner(args, **kwargs):
        calls.append(list(args))
        return CompletedProcess(args, 0 if args[0] == "am" else 1, "", "")

    tools = AudioTools(runner=runner, which=lambda name: name in {"termux-open", "am"})
    assert "Varsayılan Android" in tools._open_with_builtin_player(track)
    assert calls[0][0] == "termux-open"
    assert calls[1][:4] == ["am", "start", "-a", "android.intent.action.VIEW"]

    failed = AudioTools(runner=lambda a, **k: CompletedProcess(a, 1, "", ""), which=lambda n: n in {"termux-open", "am"})
    assert failed._open_with_builtin_player(track) is None


def test_audio_player_actions_report_missing_failed_and_success_states():
    assert "Termux:API" in AudioTools(which=lambda _: False)._player_action("pause", "duraklatıldı")
    failing = AudioTools(runner=lambda a, **k: CompletedProcess(a, 1, "", ""), which=lambda _: True)
    assert "yapılamadı" in failing._player_action("pause", "duraklatıldı")
    success = AudioTools(runner=lambda a, **k: CompletedProcess(a, 0, "", ""), which=lambda _: True)
    assert success._player_action("pause", "duraklatıldı") == "Müzik duraklatıldı."


@pytest.mark.parametrize(("value", "expected"), [
    ("abc", "sayı olmalı"),
    ("-1", "0 ile 100 arasında"),
    ("101", "0 ile 100 arasında"),
])
def test_audio_volume_rejects_invalid_values(value, expected):
    assert expected in AudioTools().volume(value)


def test_audio_volume_reports_missing_command_and_execution_failure():
    assert "Termux:API" in AudioTools(which=lambda _: False).volume("50")
    failing = AudioTools(runner=lambda a, **k: CompletedProcess(a, 1, "", ""), which=lambda _: True)
    assert "değiştirilemedi" in failing.volume("50")


def test_audio_speak_requires_text_and_api_and_truncates_long_text():
    assert "metni yazmalısın" in AudioTools().speak(" ")
    assert "Termux:API" in AudioTools(which=lambda _: False).speak("Merhaba")
    captured = {}

    def runner(args, **kwargs):
        captured["args"] = args
        captured["timeout"] = kwargs["timeout"]
        return CompletedProcess(args, 0, "", "")

    text = "x" * 2200
    tools = AudioTools(runner=runner, which=lambda _: True)
    assert "seslendirildi" in tools.speak(text)
    assert len(captured["args"][-1]) == 2000
    assert captured["timeout"] == 20


def test_audio_speak_and_listen_report_engine_errors_and_empty_recognition():
    fail = AudioTools(runner=lambda a, **k: CompletedProcess(a, 1, "", ""), which=lambda _: True)
    assert "seslendirilemedi" in fail.speak("Merhaba")
    assert "dinleme" in fail.listen()

    empty = AudioTools(runner=lambda a, **k: CompletedProcess(a, 0, "  ", ""), which=lambda _: True)
    assert empty.listen() == "Ses algılanmadı."
    heard = AudioTools(runner=lambda a, **k: CompletedProcess(a, 0, "merhaba\n", ""), which=lambda _: True)
    assert heard.listen() == "Duyduğum: merhaba"
    assert "Termux:API" in AudioTools(which=lambda _: False).listen()


def test_audio_action_dispatches_info_aliases_and_unknown_commands():
    calls = []
    tools = AudioTools(
        runner=lambda args, **kwargs: (calls.append(list(args)) or CompletedProcess(args, 0, "playing", "")),
        which=lambda _: True,
        music_roots=[],
    )
    assert tools.action("info") == "playing"
    assert tools.action("bilgi") == "playing"
    assert calls == [["termux-media-player", "info"], ["termux-media-player", "info"]]
    assert "Müzik bilgisi alınamadı." == AudioTools(
        runner=lambda a, **k: CompletedProcess(a, 0, "", ""), which=lambda _: True
    ).action("bilgi")
    assert "Ses komutları" in tools.action("unknown")
    assert "Müzik bilgisi" in AudioTools(which=lambda _: False).action("info")
    assert "Aven ses durumu" in AudioTools(which=lambda _: False).action("status")
    assert "Termux:API" in AudioTools(which=lambda _: False).action("durdur")
    assert "Termux:API" in AudioTools(which=lambda _: False).action("dinle")


def test_audio_natural_action_handles_status_aliases_and_nonplay_music_verbs():
    tools = AudioTools(which=lambda _: False, music_roots=[])
    assert "Aven ses durumu" in tools.natural_action("")
    assert "Müzik listesi boş" in tools.natural_action("çalan şarkı ne")
    assert "Müzik listesi boş" in tools.natural_action("müziği liste")
    assert "Ses komutları" in tools.natural_action("rastgele bilinmeyen")
