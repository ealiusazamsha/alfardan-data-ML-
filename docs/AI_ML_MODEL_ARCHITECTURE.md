# Local AI and ML — model architecture and training specification

**Status:** approved local-first design; implementation and evaluation pending. This is not a claim of trained models or a deployed application. No mandatory external LLM API. All demonstration data is fictional.

## 1. Architecture at a glance

```mermaid
flowchart TD
 A[ERP CRM PMS or synthetic sources] --> B[Bronze raw data]
 B --> C[Validation and quarantine]
 C --> D[Silver canonical data]
 D --> E[Gold KPIs and analytical marts]
 D --> F[Point-in-time features and labels]
 F --> G[Chronological train validation test]
 G --> H[Train and evaluate predictive models]
 H --> I[Local MLflow registry]
 I --> J[Local inference service]
 D --> K[Approved document corpus]
 K --> L[Local embedding model]
 L --> M[PostgreSQL pgvector index]
 Q[Executive question] --> N[Local LLM intent routing]
 N --> O[Authorized typed SQL and ML tools]
 E --> O
 J --> O
 N --> P[Access-filtered retrieval]
 M --> P
 O --> R[Local LLM grounded response]
 P --> R
 R --> S[Dashboard and assistant with evidence]
 S --> T[Audit and monitoring]
 T -.-> H
```

PostgreSQL stores authoritative approved data; source systems remain authoritative for operational transactions. The LLM explains results, never invents financial metrics. Direct SQL tools are allowlisted, parameterized and read-only. Business-unit authorization applies before retrieval or tool execution.

## 2. Model catalog

| ID | Task | Initial candidates | Inputs / target | Evaluation |
|---|---|---|---|---|
| ML-01 | Revenue forecast | Seasonal naive, ETS, gradient boosted lag features | Historical revenue, calendar, available-at-cutoff features / future daily or monthly revenue | Rolling-origin MAE, WAPE where denominator is nonzero, interval coverage |
| ML-02 | Demand forecast | Seasonal naive, gradient boosting | SKU/site demand, calendar, promotions known at forecast time / future units | MAE, WAPE, bias by SKU/site |
| ML-03 | Anomaly detection | Robust seasonal residuals, Isolation Forest | Transactions, inventory and KPI residuals / anomaly score | Precision, recall, false alerts per period against injected and reviewed anomalies |
| ML-04 | Customer churn | Logistic regression, gradient boosting | Recency, frequency, spend and service history / no repeat within defined future window | PR-AUC, calibration, recall at review capacity |
| ML-05 | Risk prediction | Logistic regression or calibrated tree classifier | Historical risk indicators / observed adverse event within fixed horizon | PR-AUC, calibration, subgroup errors |
| AI-01 | Conversational assistant | Local instruction-tuned open-weight LLM (candidate to benchmark) | Question, authorized tool results, retrieved passages / grounded response | Numeric accuracy, evidence validity, refusal and access isolation, latency |
| AI-02 | Semantic retrieval | Local multilingual embedding model; lexical baseline | Approved document chunks / relevant passages | Recall@k, MRR, access-isolation tests |
| AI-03 | Optional adaptation | LoRA or QLoRA on selected local base LLM | Curated instruction/answer/tool-call pairs | Compare against frozen base + RAG on untouched evaluation set |

Candidate implementations: scikit-learn, statsmodels, PyTorch/PEFT, sentence-transformers, llama.cpp or Ollama for local inference, MLflow for local experiment tracking. Exact model checkpoint, license, hardware budget and versions require selection and benchmarking. English and Arabic retrieval and answers should be tested separately.

## 3. Predictive model training lifecycle

```mermaid
flowchart LR
 A[Versioned data snapshot] --> B[Labels and point-in-time features]
 B --> C[Time ordered split]
 C --> D[Fit preprocessing on train only]
 D --> E[Baseline and candidate training]
 E --> F[Validation and tuning]
 F --> G[Untouched test]
 G --> H{Acceptance gate}
 H -->|Pass| I[Register approved artifact]
 H -->|Fail| J[Revise features or data]
 J --> B
 I --> K[Local deployment]
 K --> L[Monitor drift and outcomes]
 L -.-> A
```

Generate reproducible synthetic history with a fixed seed, seasonal patterns, demand variation, missing values, duplicates and labeled injected anomalies. Keep raw input, ground truth and predictions separate. Use sufficient history for the target horizon (e.g. 24–36 months for monthly seasonality), not just six months. For churn, define observation and outcome windows and exclude censored records. Use chronological splits and fit imputers/scalers only on training data; group related records where needed to prevent leakage. Do not use future outcomes as features. Compare with simple baselines; retain the best validated approach, not necessarily the most complex one.

Track dataset hash, generator version, feature definition, split dates, code commit, random seed, model version, metrics, environment and approval. Store model artifacts locally. Do not promote on synthetic accuracy alone.

## 4. Local RAG and conversation

```mermaid
sequenceDiagram
 participant U as User
 participant A as FastAPI
 participant P as Authorization
 participant L as Local LLM
 participant T as Typed analytics tools
 participant V as Local retrieval
 participant D as PostgreSQL
 U->>A: Question
 A->>P: Verify identity and business-unit scope
 P-->>A: Allowed scope
 A->>L: Route question
 L-->>A: Structured tool request
 A->>T: Validate allowlisted parameters and scope
 T->>D: Parameterized read-only query
 D-->>T: Verified metrics
 A->>V: Retrieve permitted passages if needed
 V->>D: Filtered lexical/vector search
 D-->>V: Evidence
 A->>L: Verified results and evidence
 L-->>A: Grounded response
 A-->>U: Answer, period, units, citations
```

RAG updates knowledge without retraining. Structured questions use typed analytics first; documents use hybrid search and optional local reranking. Treat retrieved text as untrusted data. Fail closed on missing authorization; abstain when evidence is insufficient. Validate numeric output against tool results and cite dataset/version or document/chunk identifiers. Store conversation history locally with retention and access policies. No unrestricted agent SQL or external API fallback.

## 5. Fine-tuning workflow

```mermaid
flowchart TD
 A[Approved instruction and tool examples] --> B[Deduplicate and remove sensitive content]
 B --> C[Group split by scenario and source]
 C --> D[Base LLM benchmark with RAG]
 C --> E[Local LoRA or QLoRA training]
 E --> F[Evaluate adapter with RAG]
 D --> G{Improvement without regressions}
 F --> G
 G -->|Pass| H[Register base and adapter versions]
 G -->|Fail| I[Retain baseline]
 H --> J[Local serving and rollback]
```

Fine-tuning targets domain terminology, response formats and reliable tool selection, not memorization of financial records. Keep knowledge in the database. Use independent held-out examples, including bilingual prompts, prompt injection, unauthorized requests, missing evidence and numerical consistency. Review checkpoint licenses and hardware constraints before training. No training of a foundation LLM from scratch is planned.

## 6. Proposed repository modules

- `data_engineering/`: source adapters, synthetic generator, validation, Bronze/Silver/Gold and manifests.
- `machine_learning/`: features, training, evaluation, prediction and registered artifact metadata.
- `artificial_intelligence/`: local inference adapter, embeddings, retrieval, typed tools, evaluation and optional fine-tuning.
- `database/`: canonical schema migrations, pgvector configuration, lineage and access policies.
- `backend/`: FastAPI interfaces and authorization; `frontend/`: dashboards and conversation UI.
- `tests/`: deterministic golden data, leakage checks, API and access controls, grounding and deployment smoke tests.

## 7. Acceptance and deployment gates

1. Offline runtime test with outbound network disabled after dependencies and model weights are installed.
2. Reproducible ingestion and KPI reconciliation with quarantined invalid records.
3. Predictive metrics compared against baselines on chronological held-out data; business owners set acceptance thresholds before final testing.
4. Grounded assistant numeric checks, evidence citation, authorization isolation and safe abstention.
5. Benchmark CPU/GPU RAM, latency and throughput; document model licenses, artifact hashes, rollback and recovery.
6. Validate on representative real data only in an approved private environment before production deployment.

Local PostgreSQL and private filesystem/object storage are the default. Self-hosted Supabase is optional; hosted Supabase is not required. No third-party LLM API keys are required in the target architecture. Local inference still consumes compute resources and initial dependency/model downloads may require internet access.

## 8. Status and dependencies

Architecture is documented. No predictive training, LLM serving, embedding index, fine-tuning, full database migration or 40-screen implementation has been verified in this repository yet. Prior synthetic prototype results do not establish that its code is committed here. Next: recover original source assets and implement/test the deterministic data pipeline, then train ML-01 against a seasonal baseline.
