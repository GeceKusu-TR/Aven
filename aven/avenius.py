"""Small, local semantic retrieval engine for Avenius.

This module is intentionally not a text generator. It embeds the user's query,
retrieves a curated answer from SQLite, and abstains when similarity is low.
"""

from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import sqlite3
from contextlib import contextmanager
from typing import Callable, Iterator

import numpy as np


MODEL_NAME = "avenius"
EMBEDDING_DIMENSION = 384
MAX_SEQUENCE_LENGTH = 256
DEFAULT_THRESHOLD = 0.75
FALLBACK_ANSWER = "Bu konuda kesin bir bilgim yok."


def with_e5_prefix(text: str, role: str) -> str:
    """Add exactly one E5 role prefix, preserving an existing correct prefix."""
    clean = " ".join(str(text or "").split())
    if not clean:
        raise ValueError("E5 metni boş olamaz.")
    prefix = f"{role}: "
    if role not in {"query", "passage"}:
        raise ValueError("E5 rolü query veya passage olmalı.")
    if clean[: len(prefix)].casefold() == prefix.casefold():
        return prefix + clean[len(prefix) :].lstrip()
    return prefix + clean


@dataclass(frozen=True)
class SearchResult:
    answer: str
    score: float
    record_id: str | None
    text: str | None


def mean_pool_and_normalize(last_hidden_state: np.ndarray,
                            attention_mask: np.ndarray) -> np.ndarray:
    """Mask-aware mean pooling and L2 normalization for [batch, tokens, 384]."""
    hidden = np.asarray(last_hidden_state, dtype=np.float32)
    mask = np.asarray(attention_mask, dtype=np.float32)
    if hidden.ndim != 3 or mask.ndim != 2:
        raise ValueError("ONNX çıktısı [batch, tokens, dim], maske [batch, tokens] olmalı.")
    if hidden.shape[:2] != mask.shape or hidden.shape[2] != EMBEDDING_DIMENSION:
        raise ValueError("ONNX tensör boyutları E5-small (384) ile uyuşmuyor.")
    weights = mask[..., None]
    pooled = (hidden * weights).sum(axis=1) / np.maximum(weights.sum(axis=1), 1e-9)
    norms = np.linalg.norm(pooled, axis=1, keepdims=True)
    return (pooled / np.maximum(norms, 1e-12)).astype(np.float32)


class AveniusEngine:
    """Incremental SQLite-backed semantic retrieval over a local JSON source.

    ``encoder`` is an optional injection point for tests. On device, the class
    lazily loads tokenizer.json and an ONNX Runtime session without importing
    sentence-transformers.
    """

    def __init__(
        self,
        model_dir: Path,
        knowledge_path: Path,
        database_path: Path,
        *,
        threshold: float = DEFAULT_THRESHOLD,
        encoder: Callable[[str], np.ndarray] | None = None,
    ) -> None:
        self.model_dir = Path(model_dir)
        self.knowledge_path = Path(knowledge_path)
        self.database_path = Path(database_path)
        if not 0.0 <= threshold <= 1.0:
            raise ValueError("Benzerlik eşiği 0 ile 1 arasında olmalı.")
        self.threshold = float(threshold)
        self._encoder = encoder
        self._session = None
        self._tokenizer = None
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        self._initialize_database()
        self.sync()

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        connection = sqlite3.connect(self.database_path, timeout=10.0)
        try:
            connection.execute("PRAGMA busy_timeout = 10000")
            connection.execute("PRAGMA journal_mode = WAL")
            yield connection
            connection.commit()
        except BaseException:
            connection.rollback()
            raise
        finally:
            connection.close()

    def _initialize_database(self) -> None:
        with self._connect() as db:
            db.execute(
                """CREATE TABLE IF NOT EXISTS avenius_vectors (
                    id TEXT PRIMARY KEY,
                    text_hash TEXT NOT NULL,
                    text TEXT NOT NULL,
                    answer TEXT NOT NULL,
                    embedding_blob BLOB NOT NULL
                )"""
            )
            db.execute("CREATE INDEX IF NOT EXISTS avenius_text_hash_idx "
                       "ON avenius_vectors(text_hash)")

    def _load_source(self) -> list[dict[str, str]]:
        if not self.knowledge_path.exists():
            return []
        try:
            payload = json.loads(self.knowledge_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as error:
            raise ValueError(f"Bilgi tabanı JSON okunamadı: {self.knowledge_path}") from error
        if not isinstance(payload, list):
            raise ValueError("knowledge_base.json kök değeri liste olmalı.")
        rows: list[dict[str, str]] = []
        seen: set[str] = set()
        for index, raw in enumerate(payload):
            if not isinstance(raw, dict):
                raise ValueError(f"Bilgi kaydı {index + 1} nesne olmalı.")
            record_id = str(raw.get("id", "")).strip()
            text = " ".join(str(raw.get("text", "")).split())
            answer = " ".join(str(raw.get("answer", "")).split())
            if not record_id or not text or not answer:
                raise ValueError(f"Bilgi kaydı {index + 1}: id, text ve answer zorunlu.")
            if record_id in seen:
                raise ValueError(f"Tekrarlanan bilgi kaydı id'si: {record_id}")
            seen.add(record_id)
            rows.append({"id": record_id, "text": text, "answer": answer})
        return rows

    def sync(self) -> dict[str, int]:
        """Apply additions, text changes, answer-only changes, and deletions."""
        source = self._load_source()
        inserted = changed = answer_updates = removed = 0
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            existing = {
                row[0]: (row[1], row[2])
                for row in db.execute(
                    "SELECT id, text_hash, answer FROM avenius_vectors"
                )
            }
            live_ids = {row["id"] for row in source}
            stale_ids = set(existing) - live_ids
            if stale_ids:
                db.executemany("DELETE FROM avenius_vectors WHERE id = ?",
                               ((record_id,) for record_id in stale_ids))
                removed = len(stale_ids)

            for row in source:
                text_hash = hashlib.sha256(row["text"].encode("utf-8")).hexdigest()
                old = existing.get(row["id"])
                if old is not None and old[0] == text_hash:
                    if old[1] != row["answer"]:
                        db.execute("UPDATE avenius_vectors SET answer = ? WHERE id = ?",
                                   (row["answer"], row["id"]))
                        answer_updates += 1
                    continue
                vector = np.asarray(
                    self._embed(with_e5_prefix(row["text"], "passage")), dtype=np.float32
                ).reshape(-1)
                if vector.size != EMBEDDING_DIMENSION or not np.isfinite(vector).all():
                    raise ValueError(f"{row['id']} embedding 384 sonlu float32 değer olmalı.")
                norm = float(np.linalg.norm(vector))
                if norm <= 1e-12:
                    raise ValueError(f"{row['id']} embedding sıfır vektör olamaz.")
                vector = vector / norm
                blob = np.ascontiguousarray(vector, dtype="<f4").tobytes()
                db.execute(
                    """INSERT INTO avenius_vectors(id, text_hash, text, answer, embedding_blob)
                       VALUES(?, ?, ?, ?, ?)
                       ON CONFLICT(id) DO UPDATE SET text_hash=excluded.text_hash,
                           text=excluded.text, answer=excluded.answer,
                           embedding_blob=excluded.embedding_blob""",
                    (row["id"], text_hash, row["text"], row["answer"], blob),
                )
                if old is None:
                    inserted += 1
                else:
                    changed += 1
        return {"inserted": inserted, "changed": changed,
                "answer_updated": answer_updates, "removed": removed}

    def _load_onnx(self) -> None:
        if self._session is not None:
            return
        try:
            import onnxruntime as ort
            from tokenizers import Tokenizer
        except ImportError as error:
            raise RuntimeError(
                "Avenius çalışma zamanı için onnxruntime ve tokenizers kurulmalı."
            ) from error
        model_path = self.model_dir / "avenium_quantized.onnx"
        tokenizer_path = self.model_dir / "tokenizer.json"
        if not model_path.is_file() or not tokenizer_path.is_file():
            raise FileNotFoundError("Avenius ONNX modeli veya tokenizer.json bulunamadı.")
        options = ort.SessionOptions()
        options.intra_op_num_threads = 2
        options.inter_op_num_threads = 1
        options.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL
        self._session = ort.InferenceSession(
            str(model_path), sess_options=options, providers=["CPUExecutionProvider"]
        )
        self._tokenizer = Tokenizer.from_file(str(tokenizer_path))
        self._tokenizer.enable_truncation(max_length=MAX_SEQUENCE_LENGTH)
        self._tokenizer.enable_padding(length=MAX_SEQUENCE_LENGTH)

    def _embed(self, text: str) -> np.ndarray:
        if self._encoder is not None:
            return np.asarray(self._encoder(text), dtype=np.float32).reshape(-1)
        self._load_onnx()
        encoded = self._tokenizer.encode(text)
        inputs = {
            "input_ids": np.asarray([encoded.ids], dtype=np.int64),
            "attention_mask": np.asarray([encoded.attention_mask], dtype=np.int64),
        }
        input_names = {item.name for item in self._session.get_inputs()}
        if "token_type_ids" in input_names:
            inputs["token_type_ids"] = np.asarray([encoded.type_ids], dtype=np.int64)
        try:
            hidden = self._session.run(None, inputs)[0]
        except Exception as error:
            raise RuntimeError("Avenius ONNX çıkarımı başarısız oldu.") from error
        return mean_pool_and_normalize(
            hidden, inputs["attention_mask"]
        )[0]

    def search(self, query: str, *, limit: int = 1) -> SearchResult:
        if limit < 1:
            raise ValueError("Arama limiti en az 1 olmalı.")
        prefixed = with_e5_prefix(query, "query")
        query_vector = np.asarray(self._embed(prefixed), dtype=np.float32).reshape(-1)
        if query_vector.size != EMBEDDING_DIMENSION or not np.isfinite(query_vector).all():
            raise ValueError("Sorgu vektörü 384 sonlu float32 değer olmalı.")
        query_norm = float(np.linalg.norm(query_vector))
        if query_norm <= 1e-12:
            return SearchResult(FALLBACK_ANSWER, 0.0, None, None)
        query_vector /= query_norm

        best: tuple[float, str, str, str] | None = None
        with self._connect() as db:
            for record_id, text, answer, blob in db.execute(
                "SELECT id, text, answer, embedding_blob FROM avenius_vectors"
            ):
                vector = np.frombuffer(blob, dtype="<f4")
                if vector.size != EMBEDDING_DIMENSION:
                    continue
                score = float(np.dot(query_vector, vector))
                if best is None or score > best[0]:
                    best = (score, record_id, text, answer)
        if best is None or best[0] < self.threshold:
            return SearchResult(FALLBACK_ANSWER, best[0] if best else 0.0, None, None)
        score, record_id, text, answer = best
        return SearchResult(answer, score, record_id, text)
