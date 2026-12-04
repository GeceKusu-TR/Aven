# Aven Hibrit Konuşma Katmanı Uygulama Planı

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Aven'in yerel kural tabanlı sohbeti ile kaynaklı internet araştırmasını, yanlış niyet seçmeden doğal bir akışta birleştirmek.

**Architecture:** Komutlar önce çalışır; ardından kural tabanlı niyet sınıflandırıcısı yalnızca güvenilir bir eşleşme varsa yerel konuşma cevabı üretir. Factual/current requests web araştırmasına gider; belirsiz veya desteklenmeyen yerel cümleler uydurulmaz ve açıklama istenir.

**Tech Stack:** Python 3.10+, mevcut `IntentClassifier`, JSON diyalog korpusu, `pytest`, mevcut ücretsiz web kaynakları.

**Spec:** Kullanıcının “Aven'in konuşmasını AI ile kural tabanlı sistem arası yap” isteği.

## Global Constraints

- Harici LLM, model, API anahtarı veya makine öğrenmesi modeli eklenmeyecek.
- Yerel konuşma yanıtları deterministik kurallar ve mevcut JSON korpusundan üretilecek.
- Bilgi isteyen cümleler kaynak gösteren internet araştırmasına yönlendirilecek.
- Kaynak yoksa Aven cevap uydurmayacak.
- Mevcut Termux/Windows CLI ve paket kurulum akışı bozulmayacak.

## Review Focus

- `bugün`, `ya`, `aven` gibi dolgu kelimeleri alakasız bir niyet seçmemeli; sınıflandırma regresyon testi.
- “Ne yapıyorsun?” ve “sohbet edelim” web aramasına düşmemeli; yerel diyalog testi.
- “Ankara nedir?” gibi bilgi istekleri web’e gitmeye devam etmeli; kaynaklı araştırma regresyon testi.
- İnternet kapalıyken cevap uydurulmamalı; mevcut hata davranışı korunmalı.
- Önceki araştırma konusu “peki fiyatı ne kadar?” gibi takip sorularına eklenmeye devam etmeli.

---

### Task 1: Güvenilir niyet sınıflandırması

**Files:**
- Modify: `aven/corpus.py`
- Test: `tests/test_corpus.py`

**Interfaces:**
- Consumes: `load_corpus()` tarafından dönen `CorpusExample` listesi.
- Produces: Mevcut `IntentClassifier.classify(text: str) -> str | None` imzasını korur.

- [ ] **Step 1: Write the failing tests**

  `test_filler_words_do_not_override_unknown_message` ile `bugün` gibi dolgu kelimeleri içeren alakasız cümlede `None` bekle; `test_casual_phrase_matches_exact_intent` ile “ne yapıyorsun aven” için `casual` bekle.

- [ ] **Step 2: Run the focused tests and verify they fail**

  Run: `\.venv\Scripts\python.exe -m pytest tests/test_corpus.py -q`
  Expected: Dolgu kelimeleri yüzünden yanlış intent seçimi görülür.

- [ ] **Step 3: Implement the minimal classifier fix**

  `corpus.py` içinde yalnızca sınıflandırma skorlamasında genel dolgu kelimelerini filtrele; pattern ve mesajın anlam taşıyan tokenlarını karşılaştır, tek ortak dolgu tokenıyla eşleşmeyi kabul etme.

- [ ] **Step 4: Run focused and full tests**

  Run: `\.venv\Scripts\python.exe -m pytest tests/test_corpus.py -q` ve sonra `\.venv\Scripts\python.exe -m pytest -q`.
  Expected: Yeni testler ve mevcut testlerin tamamı geçer.

- [ ] **Step 5: Commit**

  `git add aven/corpus.py tests/test_corpus.py && git commit -m "fix: make dialogue intent matching reliable"`

### Task 2: Yerel doğal sohbet yanıtları

**Files:**
- Modify: `aven/dialogue.py`
- Test: `tests/test_dialogue.py`

**Interfaces:**
- Consumes: Task 1'in güvenilir `IntentClassifier` sonucu, `SessionState` ve `PersonalResponseEngine`.
- Produces: Mevcut `DialogueEngine.reply(message, session) -> str | None` akışında `casual`, yorgunluk ve fikir/sohbet ifadeleri için yerel cevaplar.

- [ ] **Step 1: Write the failing tests**

  “ne yapıyorsun”, “sohbet edelim” ve “bir şey anlat” cümlelerinde cevap dönmesini ve `source.calls` listesinin boş kalmasını test et; “senin fikrin ne” cümlesinde uydurma görüş yerine konu istemesini test et.

- [ ] **Step 2: Run the focused tests and verify they fail**

  Run: `\.venv\Scripts\python.exe -m pytest tests/test_dialogue.py -q`
  Expected: Cümleler araştırma kaynağına gider veya `None` döner.

- [ ] **Step 3: Implement the minimal local dialogue rules**

  `DialogueEngine` içinde `casual` için kısa, varyasyonlu ve kullanıcı adını kullanan cevaplar ekle; fikir sorusunu konu netleştirmeye bağla; yerel konuşma niyetlerinde `None` döndürme.

- [ ] **Step 4: Run focused and full tests**

  Run: `\.venv\Scripts\python.exe -m pytest tests/test_dialogue.py -q` ve sonra `\.venv\Scripts\python.exe -m pytest -q`.
  Expected: Yerel sohbet testleri ve tüm mevcut testler geçer.

- [ ] **Step 5: Commit**

  `git add aven/dialogue.py tests/test_dialogue.py && git commit -m "feat: add natural local conversation responses"`

### Task 3: Paket ve çalışma doğrulaması

**Files:**
- Modify: `README.md` and `ANDROID.md` only if user-facing behavior needs documentation.

- [ ] **Step 1: Run syntax and behavior checks**

  Run: `\.venv\Scripts\python.exe -m compileall -q aven main.py scripts` and `\.venv\Scripts\python.exe -m pytest -q`.

- [ ] **Step 2: Exercise representative CLI inputs**

  Verify local examples (`ne yapıyorsun`, `sohbet edelim`) do not call the source and factual examples (`Ankara nedir?`) do call the source.

- [ ] **Step 3: Commit documentation only if changed**

  Do not change installer/package behavior for this dialogue-only improvement.

## Self-Review

- Covered the observed classifier bug, missing `casual` response branch, web fallback, source failure, and follow-up context.
- Preserved public method signatures and the existing package/Termux entry point.
- Kept scope limited to the conversation router instead of adding an external model or an unnecessary new runtime dependency.
