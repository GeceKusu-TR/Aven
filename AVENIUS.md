# Avenius

Avenius is a local semantic retrieval engine, not a chat/text-generation model.
It uses a fine-tuned E5 encoder to find a curated answer and abstains when the
cosine similarity is below the configured threshold.

## Training and export

Create `data.json` as a list of records. `negative` may be an empty string:

```json
[
  {"query":"Türkiye'nin başkenti neresi?","positive":"Türkiye'nin başkenti Ankara'dır.","negative":"Türkiye'nin başkenti İzmir'dir."},
  {"query":"Ankara hangi ülkenin başkenti?","positive":"Ankara, Türkiye'nin başkentidir.","negative":""}
]
```

One-command Windows setup (creates a venv, installs training dependencies,
converts the repository's existing 10,001-entry Turkish QA corpus if `data.json`
does not exist, then trains and exports):

```powershell
powershell -ExecutionPolicy Bypass -File .\setup_avenius.ps1
```

Existing `data.json` is never overwritten by the setup script. To run each step
manually, from the repository root:

```powershell
python -m venv .venv-avenius
.\.venv-avenius\Scripts\Activate.ps1
python -m pip install -r requirements-avenius-training.txt
python scripts/train_avenius.py --data data.json
```

The default outputs are `avenium-base/` and `avenium-onnx/`. Training uses the
multilingual E5-small base, a 256 token limit, learning rate `2e-5`, 10% warmup,
and three epochs. Rows with negatives use TripletLoss; rows without negatives
use MultipleNegativesRankingLoss. ONNX dynamic INT8 uses the ARM64 quantization
configuration. The pipeline runs a CPU inference smoke test before reporting
success.

The model's Transformer `config.json` is intentionally not renamed: its
`model_type` and architecture identifiers are required for compatible loading.
The product name `avenius` is stored in `avenius_model.json` instead.

## Runtime

Install only runtime requirements on the device:

```sh
python -m pip install -r requirements-avenius-runtime.txt
```

`AveniusEngine` synchronizes
the JSON source into SQLite during construction; unchanged texts are not
re-embedded. The local model directory must contain `avenium_quantized.onnx`
and `tokenizer.json`.

```python
from pathlib import Path
from aven.avenius import AveniusEngine

engine = AveniusEngine(
    model_dir=Path("avenium-onnx"),
    knowledge_path=Path("knowledge_base.json"),
    database_path=Path("avenius_vectors.db"),
    threshold=0.75,
)
result = engine.search("Ankara hangi ülkenin başkenti?")
print(result.answer, result.score)
```

Each knowledge record has `id`, `text`, and `answer`. A text hash change causes
only that embedding to be refreshed; answer-only edits update SQLite without
inference, and removed IDs are deleted. Database synchronization is local and
does not contact a server.

## Scope and limitations

E5 is a pretrained neural embedding model, so this is not strictly an
AI-free system. It is not a generative language model: it cannot compose
arbitrary responses. It only returns curated answers from the local knowledge
base. A score threshold is a retrieval guard, not proof that an answer is true.
Review the base model license and benchmark Turkish retrieval quality before
redistributing fine-tuned weights.
