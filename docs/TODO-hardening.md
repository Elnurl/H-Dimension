# SDA — yekun növbə

Operatorun gördüyü işlər əvvəl, mühəndislik sonra. Yeni funksiyanı `main.py`-a yazma. Sahə `app/`-də varsa, orada davam et.

---

## Fusion / Warning / 0/64 — necə olmalıdır

Ekranda üç ayrı rəqəm var. İndi onlar bir-birini izah etmir.

**Status** (Healthy / Warning / Critical) fusion balına görə qərarlaşır. Fusion 0–1 arasındadır: bütün modellərin «nə qədər qəribədir» ballarının birləşməsi. Threshold-u keçəndə Warning, 0.9-u keçəndə Critical.

**0/64** başqa şeydir. Pəncərədəki 64 sətirdən neçəsinin həmin model tərəfindən anomaliya kimi işarələndiyidir. Sıfır ola bilər, fusion yenə yüksək qala bilər: model sətiri kəsməyib, amma ümumi məsafə böyükdür.

**Olmalı olan:** status fusion-dan qalır. Bu düzgündür. Amma eyni sətirdə səbəb yazılıb olmalıdır.

- Warning, fusion 0.61, threshold 0.55, bayraq 0/64 → «Warning fusion-dandır. Heç bir sətir işarələnməyib.»
- Healthy, fusion 0.21, Isolation Forest 18/64 → «Healthy. 18 sətir işarələnib, ümumi bal threshold-u keçməyib.»

Bayraq sayı statusu avtomatik dəyişməsin. Status da 0/64-ü «heç nə yoxdur» kimi oxutmasın.

---

## A. Operatorun gördüyü işlər

- [x] **A1. Fusion mətni.** Health panelində və logda status, fusion, threshold və bayraq sayı eyni cümlədə olsun. Warning olanda «niyə» yazılsın.

- [x] **A2. Prosedurdan tab.** MOP-dan yaranan tabın başlığı prosedurun adı olsun, cümlə qırıntısı olmasın. Modellər həmin qovluğun sütunlarına görə seçilsin. Approve-dən sonra operatora bir cümlə: modelləri Train et, sonra Start monitoring.

- [ ] **A3. Model kataloqu.** 11 real alqoritm ayrıca. 33 alias ya gizlənsin, ya da «TimesFM (işləyən: Prophet)» qrupunda dursun. Agent aliası öz alqoritmi kimi tövsiyə etməsin.

- [ ] **A4. Mission mode data ilə getsin.** Generator və ya CSV-də `mission_mode` sütunu varsa, tab özü həmin rejimə keçsin. Kölgə gələndə əl ilə `eclipse` seçməyə ehtiyac olmasın. Drift referansı da həmin rejimə görə ayrılsın.

**Bitdi sayılır:** operator eyni tabda Warning-in səbəbini oxuyur; MOP-dan tabın adı düzgündür; kataloqda yalançı 33 model yoxdur; kölgə gələndə tab özü eclipse-ə keçir.

---

## C. AI evaluation (Phase 1 — ölçmək)

- [x] **C1. Golden cases + runner** — `data/evaluation/*.jsonl`, `py -3.10 scripts/run_eval.py`, `tests/unit/test_eval_runner.py`
- [ ] **C2. Agent tool-sequence cases** — sual → gözlənilən `propose_*` / tool adı (LLM olmadan mock host)
- [ ] **C3. Anomaly golden windows** — sim CSV pəncərəsi → gözlənilən Warning/Healthy
- [ ] **C4. CI** — `run_eval.py --suite intent` hər PR-də (RAG skip/optional)

**Bitdi sayılır:** intent/regression sübutu; RAG index olduqda retrieval yoxlanır.

---

## B. Mühəndislik (operator rolunu dəyişmir)

- [ ] **B1. Köhnə SMTP parolu.** Administration → Email → Save olanda `email_config.json`-dakı plaintext parol silinsin. Env və keyring qalsın. Fayl git-ə düşməsin.

- [ ] **B2. `main.py` çıxarışı.** Qalan data / analysis / health / admin mixin-lər `app/ui/` altına keçsin. Bir gecədə 2 min sətirə salma. Hər kəsimdən sonra unit test + bir monitor dövrəsi.

- [ ] **B3. Masaüstü `/v1`.** Desktop JWT `/v1` ilə danışsın. Sonra köhnə `/tabs` və `/agent/*` silinsin. Əvvəl 1–2 FastAPI testi: login + `/v1/ops/tabs`.

- [ ] **B4. Linux və paket.** `./run.sh` + `.venv` sənədləşdirilmiş smoke. Yalnız unit/agent API üçün qısa `Dockerfile` (PyQt yox). Ağır kitabxanalar (`tensorflow`, `prophet`) extras-a.

**Bitdi sayılır:** parol faylda qalmır; `main.py` yalnız pəncərə qabığıdır; desktop `/v1` istifadə edir; Linux-da run.sh ilə açılır.

---

## İndi etmə

- `main.py`-ı bir PR-də 16k-dan 2k-ya salmaq
- `keys/` qovluğunu silmək (`encryption_key.bin` user DB-ni açır)
- Personal PDF / CSV / `email_config.json` / `users.json` push

---

## Artıq edilib

- `keys/encryption_key.bin` git-də yoxdur
- README: loopback + egress yox
- SMTP oxuma sırası: env → keyring → köhnə fayl
- `run.sh`, `pyproject.toml`, CI unit
- Legacy route-larda `Deprecation` header
- Retrain spam: eyni tab üçün açıq siqnal təkrar yazılmır
- `eclipse` / `sun_factor` / `mission_mode` train və predict-dən çıxıb
- Login, user, tab JSON, tab dialog, theme, email, audit, plot, worker `app/`-ə çıxıb
