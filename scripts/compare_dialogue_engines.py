"""Compare the legacy local dialogue path with Aven 9.0 Fast RiveScript."""

from __future__ import annotations

import argparse
import json
from math import ceil
from pathlib import Path
import statistics
import sys
from time import perf_counter, perf_counter_ns

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from aven.dialogue import DialogueEngine
from aven.profile import PersonalResponseEngine, UserProfile
from aven.session import SessionState
from aven.sources import normalize_text
from aven.corpus import IntentClassifier, load_corpus


CASES = (
    {"prompt": "Merhaba!", "expected_any": ["merhaba"]},
    {"prompt": "Selam", "expected_any": ["selam"]},
    {"prompt": "Günaydın", "expected_any": ["günaydın"]},
    {"prompt": "İyi akşamlar", "expected_any": ["iyi akşamlar"]},
    {"prompt": "Nasılsın?", "expected_any": ["iyiyim"]},
    {"prompt": "Teşekkürler", "expected_any": ["rica", "ne demek"]},
    {"prompt": "Sağ ol", "expected_any": ["rica"]},
    {"prompt": "Evet", "expected_any": ["tamam"]},
    {
        "prompt": "Tamam",
        "topic": "Ankara",
        "expected_any": ["ankara"],
    },
    {"prompt": "Görüşürüz", "expected_any": ["görüşürüz"]},
    {"prompt": "Sen kimsin?", "expected_any": ["aven"]},
    {"prompt": "Adın ne?", "expected_any": ["aven"]},
    {
        "prompt": "Ne yapabiliyorsun?",
        "expected_any": ["yardım", "araştır", "yardımcı olabilirim"],
    },
    {
        "prompt": "Sohbet edelim",
        "topic": "Termux kurulumu",
        "expected_any": ["termux"],
    },
    {
        "prompt": "Ses gelmiyor",
        "expected_any": ["ses", "mikrofon", "konuşma"],
    },
    {
        "prompt": "Canım sıkkın",
        "expected_any": ["üzgün", "zor", "yanındayım"],
    },
    {
        "prompt": "Bana kısa bir cümle de",
        "expected_any": ["kısa bir cümle"],
    },
    {
        "prompt": "Türkiye'nin başkenti neresi?",
        "expects_reply": False,
        "expected_any": [],
    },
)


class _NoRiveScript:
    @staticmethod
    def reply(*_args, **_kwargs):
        return None


def _legacy_engine(personal: PersonalResponseEngine) -> DialogueEngine:
    engine = DialogueEngine.__new__(DialogueEngine)
    engine.personal = personal
    engine.classifier = IntentClassifier(load_corpus())
    engine.fast_engine = _NoRiveScript()
    return engine


def _percentile(values: list[float], percentile: float) -> float:
    ordered = sorted(values)
    return ordered[max(0, ceil(percentile * len(ordered)) - 1)]


def _run_engine(
    label: str,
    engine: DialogueEngine,
    *,
    rounds: int,
) -> dict:
    durations_ms: list[float] = []
    results: list[dict] = []
    fast_rule_hits = 0
    fast_reply = engine.fast_engine.reply

    if label == "Aven 9.0 Fast / RiveScript":
        def tracked_reply(*args, **kwargs):
            nonlocal fast_rule_hits
            answer = fast_reply(*args, **kwargs)
            fast_rule_hits += answer is not None
            return answer

        engine.fast_engine.reply = tracked_reply

    for case in CASES:
        outputs: list[str | None] = []
        case_durations_ms: list[float] = []
        passed = True
        for _ in range(rounds):
            session = SessionState()
            session.last_topic = case.get("topic")
            start = perf_counter_ns()
            answer = engine.reply(case["prompt"], session)
            elapsed_ms = (perf_counter_ns() - start) / 1_000_000
            durations_ms.append(elapsed_ms)
            case_durations_ms.append(elapsed_ms)
            outputs.append(answer)

            expects_reply = case.get("expects_reply", True)
            if expects_reply != (answer is not None):
                passed = False
            if answer is not None and case["expected_any"]:
                normalized = normalize_text(answer)
                if not any(normalize_text(token) in normalized for token in case["expected_any"]):
                    passed = False

        results.append(
            {
                "prompt": case["prompt"],
                "expected_any": case["expected_any"],
                "pass": passed,
                "reply": outputs[0],
                "latency_ms": {
                    "median": round(statistics.median(case_durations_ms), 3),
                    "p95": round(_percentile(case_durations_ms, 0.95), 3),
                    "max": round(max(case_durations_ms), 3),
                },
            }
        )

    local_cases = sum(item["reply"] is not None for item in results)
    return {
        "engine": label,
        "rounds_per_case": rounds,
        "cases": len(CASES),
        "local_reply_cases": local_cases,
        "local_reply_rate_percent": round(local_cases / len(CASES) * 100, 1),
        "keyword_cases_passed": sum(item["pass"] for item in results),
        "keyword_pass_rate_percent": round(
            sum(item["pass"] for item in results) / len(results) * 100, 1
        ),
        "rivescript_rule_hits": fast_rule_hits,
        "rivescript_rule_hit_rate_percent": round(
            fast_rule_hits / (len(CASES) * rounds) * 100, 1
        ),
        "latency_ms": {
            "mean": round(statistics.fmean(durations_ms), 3),
            "median": round(statistics.median(durations_ms), 3),
            "p95": round(_percentile(durations_ms, 0.95), 3),
        },
        "details": results,
    }


def compare(rounds: int = 3) -> dict:
    personal = PersonalResponseEngine(UserProfile(name="Deniz"))

    start = perf_counter()
    old = _legacy_engine(personal)
    legacy_startup_ms = (perf_counter() - start) * 1000

    start = perf_counter()
    new = DialogueEngine(personal)
    rivescript_startup_ms = (perf_counter() - start) * 1000

    return {
        "title": "Aven dialogue engine comparison",
        "scope": "Local DialogueEngine replies only; network/device tools excluded.",
        "legacy_startup_ms": round(legacy_startup_ms, 3),
        "rivescript_startup_ms": round(rivescript_startup_ms, 3),
        "startup_delta_ms": round(rivescript_startup_ms - legacy_startup_ms, 3),
        "legacy": _run_engine("Aven 8.0 / legacy dialogue", old, rounds=rounds),
        "rivescript": _run_engine(
            "Aven 9.0 Fast / RiveScript", new, rounds=rounds
        ),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rounds", type=int, default=3)
    parser.add_argument(
        "--output",
        type=Path,
        default=ROOT / "reports" / "aven-9-fast-comparison.json",
    )
    args = parser.parse_args()
    if args.rounds < 1:
        parser.error("--rounds en az 1 olmalı")

    report = compare(args.rounds)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print("Motor                         Yerel yanıt  Anahtar testi  Medyan   P95")
    for result in (report["legacy"], report["rivescript"]):
        print(
            f"{result['engine']:<29} "
            f"{result['local_reply_rate_percent']:>5.1f}%      "
            f"{result['keyword_cases_passed']}/{result['cases']} "
            f"({result['keyword_pass_rate_percent']:.1f}%)   "
            f"{result['latency_ms']['median']:>6.3f}ms "
            f"{result['latency_ms']['p95']:>6.3f}ms"
        )
    print(
        "Başlatma: legacy "
        f"{report['legacy_startup_ms']:.2f}ms, RiveScript "
        f"{report['rivescript_startup_ms']:.2f}ms "
        f"(fark {report['startup_delta_ms']:+.2f}ms)"
    )
    print(f"RiveScript kuralları eşleşti: {report['rivescript']['rivescript_rule_hits']}")
    print(
        "RiveScript doğrudan kapsama: "
        f"{report['rivescript']['rivescript_rule_hit_rate_percent']:.1f}%"
    )
    print("Vaka bazında daha yavaş kalanlar (yeni motor P95 > eski motor P95):")
    legacy_cases = {
        item["prompt"]: item for item in report["legacy"]["details"]
    }
    slower = [
        item
        for item in report["rivescript"]["details"]
        if item["latency_ms"]["p95"]
        > legacy_cases[item["prompt"]]["latency_ms"]["p95"]
    ]
    for item in sorted(
        slower,
        key=lambda row: row["latency_ms"]["p95"]
        - legacy_cases[row["prompt"]]["latency_ms"]["p95"],
        reverse=True,
    ):
        old_p95 = legacy_cases[item["prompt"]]["latency_ms"]["p95"]
        delta = item["latency_ms"]["p95"] - old_p95
        print(
            f"- {item['prompt']}: eski {old_p95:.3f}ms, "
            f"yeni {item['latency_ms']['p95']:.3f}ms "
            f"(+{delta:.3f}ms)"
        )
    print(f"JSON raporu: {args.output.resolve()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
