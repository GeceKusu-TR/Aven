#!/usr/bin/env python3
"""Fine-tune E5 for retrieval, export feature extraction to ONNX, and quantize."""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from aven.avenius import (
    EMBEDDING_DIMENSION,
    MAX_SEQUENCE_LENGTH,
    MODEL_NAME,
    with_e5_prefix,
)


def load_training_rows(path: Path) -> list[dict[str, str]]:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise ValueError(f"Eğitim verisi okunamadı: {path}") from error
    if not isinstance(payload, list) or not payload:
        raise ValueError("data.json boş olmayan bir kayıt listesi olmalı.")
    rows = []
    for index, raw in enumerate(payload):
        if not isinstance(raw, dict):
            raise ValueError(f"Kayıt {index + 1} nesne olmalı.")
        query = str(raw.get("query", "")).strip()
        positive = str(raw.get("positive", "")).strip()
        negative = str(raw.get("negative", "")).strip()
        if not query or not positive:
            raise ValueError(f"Kayıt {index + 1}: query ve positive zorunlu.")
        rows.append({"query": with_e5_prefix(query, "query"),
                     "positive": with_e5_prefix(positive, "passage"),
                     "negative": with_e5_prefix(negative, "passage") if negative else ""})
    return rows


def train_model(data_path: Path, output_path: Path, base_model: str,
                epochs: int = 3) -> None:
    try:
        from sentence_transformers import InputExample, SentenceTransformer
        from sentence_transformers.sentence_transformer.losses import (
            MultipleNegativesRankingLoss,
            TripletLoss,
        )
        from torch.utils.data import DataLoader
    except ImportError as error:
        raise RuntimeError(
            "Eğitim için requirements-avenius-training.txt kurulmalı."
        ) from error

    rows = load_training_rows(data_path)
    model = SentenceTransformer(base_model)
    model.max_seq_length = MAX_SEQUENCE_LENGTH
    objectives = []
    batch_size = 16
    triplets = [row for row in rows if row["negative"]]
    pairs = [row for row in rows if not row["negative"]]
    if triplets:
        samples = [InputExample(texts=[row["query"], row["positive"], row["negative"]])
                   for row in triplets]
        objectives.append((DataLoader(samples, shuffle=True, batch_size=batch_size),
                           TripletLoss(model=model)))
    if pairs:
        samples = [InputExample(texts=[row["query"], row["positive"]]) for row in pairs]
        objectives.append((DataLoader(samples, shuffle=True, batch_size=batch_size),
                           MultipleNegativesRankingLoss(model=model)))
    warmup_steps = max(1, math.ceil(
        sum(len(loader) for loader, _ in objectives) * epochs * 0.1
    ))
    output_path.mkdir(parents=True, exist_ok=True)
    model.fit(
        train_objectives=objectives,
        epochs=epochs,
        warmup_steps=warmup_steps,
        optimizer_params={"lr": 2e-5},
        output_path=str(output_path),
        show_progress_bar=True,
        use_amp=False,
    )
    _write_model_metadata(output_path, base_model, len(rows), epochs)


def _write_model_metadata(model_path: Path, base_model: str,
                          record_count: int, epochs: int) -> None:
    metadata = {
        "product_name": MODEL_NAME,
        "base_model": base_model,
        "embedding_dimension": EMBEDDING_DIMENSION,
        "max_sequence_length": MAX_SEQUENCE_LENGTH,
        "training_records": record_count,
        "epochs": epochs,
        "license_note": "Check the base model license before distributing weights.",
    }
    (model_path / "avenius_model.json").write_text(
        json.dumps(metadata, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )


def export_and_quantize(model_path: Path, output_path: Path) -> Path:
    try:
        from optimum.onnxruntime import AutoQuantizationConfig, ORTQuantizer
    except ImportError as error:
        raise RuntimeError(
            "ONNX dışa aktarımı için requirements-avenius-training.txt kurulmalı."
        ) from error

    output_path.mkdir(parents=True, exist_ok=True)
    cli = shutil.which("optimum-cli")
    if cli is None:
        raise RuntimeError("optimum-cli bulunamadı; eğitim bağımlılıklarını aynı ortamda kur.")
    command = [cli, "export", "onnx", "--model", str(model_path),
               "--task", "feature-extraction", "--opset", "17", str(output_path)]
    subprocess.run(command, check=True)

    tokenizer_files = (
        "tokenizer.json", "tokenizer_config.json", "special_tokens_map.json",
        "vocab.txt", "sentencepiece.bpe.model", "added_tokens.json",
    )
    for filename in tokenizer_files:
        source = model_path / filename
        if source.is_file():
            shutil.copy2(source, output_path / filename)
    metadata = model_path / "avenius_model.json"
    if metadata.is_file():
        shutil.copy2(metadata, output_path / metadata.name)
    if not (output_path / "tokenizer.json").is_file():
        raise FileNotFoundError("ONNX paketine tokenizer.json aktarılmadı.")
    float_model = output_path / "model.onnx"
    if not float_model.is_file():
        candidates = sorted(output_path.glob("*.onnx"))
        if len(candidates) != 1:
            raise FileNotFoundError("Export edilen ONNX model dosyası belirsiz veya yok.")
        float_model = candidates[0]

    quantizer = ORTQuantizer.from_pretrained(output_path, file_name=float_model.name)
    quantization = AutoQuantizationConfig.arm64(is_static=False, per_channel=False)
    with tempfile.TemporaryDirectory(prefix="avenius-quant-") as temporary_dir:
        temporary = Path(temporary_dir)
        quantizer.quantize(save_dir=temporary, quantization_config=quantization)
        quantized_candidates = sorted(temporary.glob("*.onnx"))
        if len(quantized_candidates) != 1:
            raise RuntimeError("INT8 quantization tek bir ONNX dosyası üretmedi.")
        destination = output_path / "avenium_quantized.onnx"
        shutil.copy2(quantized_candidates[0], destination)
    _validate_onnx_bundle(destination, output_path)
    return destination


def _validate_onnx_bundle(model_path: Path, bundle_path: Path) -> None:
    try:
        import numpy as np
        import onnxruntime as ort
        from tokenizers import Tokenizer
    except ImportError as error:
        raise RuntimeError("Export doğrulaması için onnxruntime, numpy, tokenizers gerekli.") from error
    session = ort.InferenceSession(str(model_path), providers=["CPUExecutionProvider"])
    tokenizer = Tokenizer.from_file(str(bundle_path / "tokenizer.json"))
    tokenizer.enable_truncation(max_length=MAX_SEQUENCE_LENGTH)
    tokenizer.enable_padding(length=MAX_SEQUENCE_LENGTH)
    encoded = tokenizer.encode("query: Avenius ONNX doğrulaması")
    feeds = {
        "input_ids": np.asarray([encoded.ids], dtype=np.int64),
        "attention_mask": np.asarray([encoded.attention_mask], dtype=np.int64),
    }
    names = {item.name for item in session.get_inputs()}
    if "token_type_ids" in names:
        feeds["token_type_ids"] = np.asarray([encoded.type_ids], dtype=np.int64)
    outputs = session.run(None, feeds)
    if not outputs or outputs[0].shape != (1, MAX_SEQUENCE_LENGTH, EMBEDDING_DIMENSION):
        raise RuntimeError("ONNX smoke test beklenen [1, 256, 384] çıktısını vermedi.")


def main() -> int:
    parser = argparse.ArgumentParser(description="Avenius E5 fine-tune + ONNX INT8 pipeline")
    parser.add_argument("--data", type=Path, default=Path("data.json"))
    parser.add_argument("--base-model", default="intfloat/multilingual-e5-small")
    parser.add_argument("--model-dir", type=Path, default=Path("avenium-base"))
    parser.add_argument("--onnx-dir", type=Path, default=Path("avenium-onnx"))
    parser.add_argument("--epochs", type=int, default=3)
    args = parser.parse_args()
    if args.epochs < 1:
        parser.error("--epochs en az 1 olmalı.")
    try:
        train_model(args.data, args.model_dir, args.base_model, args.epochs)
        result = export_and_quantize(args.model_dir, args.onnx_dir)
    except (RuntimeError, ValueError, FileNotFoundError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"Avenius pipeline hatası: {error}\n")
    print(f"Avenius modeli hazır: {result}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
