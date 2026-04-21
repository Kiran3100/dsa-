#  Dynamic Pricing Engine (AI + Rule-Based Pricing System)

---

## Overview

The **Dynamic Pricing Engine** is a system designed to optimize product pricing using a combination of:

* Rule-based logic
* Machine Learning (AI models)
* Hybrid decisioning
* Experimentation (MLflow)
* Champion–Challenger evaluation

The system dynamically adjusts prices based on demand, inventory, competitor pricing, and business constraints to maximize revenue.

---

## High-Level Architecture

```
Data Ingestion → Feature Engineering → Pricing Engine → Simulation → MLflow Tracking → API Layer
```
 ![Image](/framework/dsai-f2//services/dynamic_pricing_engine/document/image/dynamic_price_app_arch.png)

---

##  Project Modules

```
src/
│
├── ingestion/              # Data loading (GA4, SKU, orders)
├── features/               # Feature engineering pipeline
├── engine/                 # Rule, AI, Hybrid, Champion-Challenger logic
├── services/               # Pricing & Training services
├── simulation/             # Revenue simulators
├── ml/                     # Model training & inference
├── config/                 # Config management system
├── api/                    # FastAPI endpoints
├── output/                 # Save data logic
└── utils/                  # Metadata, helpers
```

---

# End-to-End Flow

---

## Data Ingestion Layer

### Sources:

* GA4 purchase data
* SKU master data
* Competitor pricing
* Inventory data

### Key Logic:

* Standardize columns
* Normalize schema (`sku_id`, `quantity`)
* Clean missing values

```python
load_orders() → returns [sku_id, quantity]
```

---

## Feature Engineering

### Features Created:

| Feature             | Description                |
| ------------------- | -------------------------- |
| demand_qty          | Aggregated order quantity  |
| demand_bucket       | Low / Medium / High demand |
| inventory_bucket    | Stock levels               |
| competitor_bucket   | Price positioning          |
| price_diff_pct      | Competitive gap            |
| elasticity features | Used for ML                |

---

## Pricing Engine

---

### Rule-Based Engine

Business-driven pricing:

```
IF demand ↑ AND inventory ↓ → increase price
IF competitor ↓ → reduce price
```

---

### AI Engine

Models:

* Linear Regression
* XGBoost
* Random Forest (with hyperparameter tuning)

Output:

```
ai_optimal_price
```

---

### Hybrid Engine

Combines:

* Rule logic
* AI prediction
* Alert override

```
IF alert_flag = True → RULE_OVERRIDE
ELSE → AI_OPTIMIZED
```

---

### Champion–Challenger

* Champion → Production model
* Challenger → New model

Evaluates:

```
Revenue comparison → winner selection
```

---

## Revenue Simulation

---

### Types of Simulation:

| Simulation             | Purpose           |
| ---------------------- | ----------------- |
| Current vs New         | Impact of pricing |
| AI vs Rule             | Model comparison  |
| Current vs AI          | Business gain     |
| Champion vs Challenger | Model evaluation  |

---

### Formula:

```
Revenue = Price × Demand
```

---

## Configuration Management (Advanced)

---

### Features:

* YAML-based config
* Dynamic reload (no restart)
* File watcher
* Versioned config (DB)
* Feature flags

---

### Example:

```yaml
pricing:
  tolerance: 0.05

feature_flags:
  enable_ai: true
  enable_rule: true

mlflow:
  tracking_uri: http://mlflow:5000
```

---

## Experiment Tracking (MLflow)

---

### Tracked:

* Parameters
* Metrics (R2, MAE)
* Dataset version
* Features used
* Model artifacts

---

### Example:

```
Experiment: dynamic_pricing_models
Run: xgboost_v2.0
```

---

## Model Registry

---

### Naming Convention:

```
dynamic_pricing_<model_name>
```

Example:

```
dynamic_pricing_xgboost
```

---

### Stages:

* Staging
* Production
* Archived

---

### APIs:

* `/model-stages`
* `/model-latest`
* `/promote-model`
* `/rollback-model`

---

## API Layer (FastAPI)

---

### Core APIs:

| Endpoint            | Description      |
| ------------------- | ---------------- |
| /run-rule           | Rule pricing     |
| /run-ai             | AI pricing       |
| /run-hybrid         | Hybrid pricing   |
| /revenue-comparison | All summaries    |
| /train-model        | Train model      |
| /build-golden-data  | Dataset creation |

---

### Response Example:

```json
{
  "revenue_summary": {
    "current": 49441,
    "new": 49173,
    "change": -267,
    "pct": -0.54
  },
  "ai_vs_rule_summary": {
    "lift": -1877,
    "pct": -3.82
  }
}
```

---

## Golden Dataset

---

### Purpose:

* Training-ready dataset
* Consistent features
* Version control

### Optimization:

* Created once
* Reused across training

---

## Model Training Pipeline

---

### Steps:

1. Load golden dataset
2. Select features
3. Train model
4. Evaluate metrics
5. Log to MLflow
6. Register model
7. Save locally (fallback)

---

## Model Deployment

---

### Strategy:

* MLflow Registry (Primary)
* Local model fallback
* Cached inference

```python
load_model() → registry → fallback → local
```

---

## Docker Deployment

---

### Services:

* pricing_app
* mlflow_server

---

### Key Fix:

```
MLFLOW_TRACKING_URI = http://mlflow:5000
```

---

## Observability & Logging

---

* Run metadata (run_id, version)
* Decision reasons
* Pricing strategy tagging
* Experiment dashboards

---

## Key Design Decisions

---

### ✔ Separation of Concerns

* Engine vs Simulation vs API

### ✔ Config-Driven System

* No hardcoding

### ✔ Extensible Model Factory

* Plug-and-play models

### ✔ Production Safety

* Feature flags
* Fallback mechanisms

---

## Future Enhancements

---

### 🔹 Phase 2

* Hyperparameter tuning (Optuna)
* Model explainability (SHAP)
* Real-time inference API
* Batch scheduling

---

### 🔹 Phase 3

* A/B testing framework
* Drift detection
* Auto-retraining pipelines
* Feedback loop

---

### 🔹 Phase 4

* MLflow + PostgreSQL backend
* S3 / MinIO artifact store
* Kubernetes deployment
* Multi-tenant pricing engine

---

## 📈 Business Impact

---

* Revenue optimization
* Automated pricing decisions
* Faster experimentation
* Scalable AI adoption

---

## Summary

This system provides a **complete production-grade dynamic pricing platform** with:

* Intelligent pricing strategies
* Full ML lifecycle management
* Real-time decisioning
* Scalable architecture

---

## Author Notes

This project is built with a strong focus on:

* Production readiness
* Modularity
* Observability
* Scalability