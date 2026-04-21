# 🧠 DigitalSprint AI E-Commerce Competitor Price Intelligence Platform

**Enterprise-grade Price Monitoring, Analytics & Executive BI System**

---

# 📌 Overview

This system is a **production-grade E-commerce Competitor Price Intelligence Platform** designed to help businesses monitor, analyze, and act on competitor pricing data across multiple marketplaces.

It enables business teams, pricing analysts, and executives to:

* Track competitor prices across platforms
* Identify overpriced/underpriced SKUs
* Monitor price wars
* Analyze revenue risk & opportunity
* View real-time BI dashboards
* Prepare for auto-repricing & AI prediction

The platform follows **enterprise microservice architecture** and is built using **Python + FastAPI + MySQL + Streamlit + Docker**.

---

# 🏗️ System Architecture

```
                ┌────────────────────┐
                │   External Data    │
                │ (CSV / JSON / API) │
                └─────────┬──────────┘
                          │
                 ┌────────▼────────┐
                 │ Ingestion Layer │
                 │ FastAPI Service │
                 └────────┬────────┘
                          │
                     MySQL Database
                          │
        ┌─────────────────┼─────────────────┐
        │                 │                 │
┌───────▼──────┐ ┌────────▼────────┐ ┌──────▼────────┐
│ Analytics     │ │ Dashboard API   │ │ Streamlit BI  │
│ Engine        │ │ (FastAPI)       │ │ Frontend      │
└───────┬──────┘ └────────┬────────┘ └──────┬────────┘
        │                 │                 │
        └──── Executive Intelligence & Insights ────┘
```

---

# 🚀 Key Functional Modules

## 1️⃣ Ingestion System

FastAPI microservice responsible for loading raw data into DB.

### Data Sources

* Internal SKU master
* Internal pricing
* Competitor pricing JSON/API

### Features

✔ Duplicate prevention
✔ Update existing records
✔ Timestamp tracking
✔ Competitor price history tracking
✔ Scheduled or manual ingestion

### Tables populated

* sku_master
* internal_price
* competitor_price_raw

---

## 2️⃣ Analytics Engine

Core intelligence engine that compares internal vs competitor prices.

### What it does

* SKU matching
* Price comparison
* Category classification
* Revenue risk detection
* Price history tracking
* Duplicate SKU grouping

### Category Codes

| Code | Meaning                          |
| ---- | -------------------------------- |
| 1    | Same price                       |
| 2    | Cheapest                         |
| 3    | Higher than 1 competitor         |
| 4    | Higher than multiple competitors |

### Tables generated

* comparison_result
* ignored_sku_mapping
* price_history

---

## 3️⃣ BI Dashboard (Business View)

Built using **Streamlit**

### Shows

* SKU pricing intelligence table
* Price difference column
* Pagination
* Category filters
* Update price button (future logic)
* Charts & insights

### Charts included

* Category distribution bar chart
* Category % pie chart
* Price difference histogram
* Top overpriced SKUs
* Competitor dominance chart

---

## 4️⃣ SKU Trend Explorer

Allows business to track SKU price movement.

Features:

* Enter SKU ID
* View historical price trend
* Show related SKUs (duplicate mapping)
* Family-level price tracking

Example:

```
sku30003 → sku30005 | sku30007 | sku30009
```

---

## 5️⃣ Executive Dashboard (CEO View)

High-level decision insights.

### Revenue Risk Engine

Shows:

```
Which competitor is causing most revenue loss
```

Example:

```
Amazon → ₹45,000 loss risk
Flipkart → ₹28,000
```

### Opportunity Detection

* Cheapest SKUs (margin opportunity)
* Overpriced SKUs (sales risk)

---

## 6️⃣ Price War Tracker 🔥

Tracks competitor price drops daily.

Shows:

* Who dropped price today
* By how much
* Platform-wise price war
* Top aggressive competitors

---

# 🗄️ Database Schema

## sku_master

```
sku_id (PK)
display_name
created_at
updated_at
```

## internal_price

```
id
sku_id
list_price
created_at
updated_at
```

## competitor_price_raw

```
id
product_name
platform
price
stock
run_date
updated_at
(unique: product_name + platform + price)
```

## comparison_result

```
sku_id
sku_name
my_price
category_code
details
min_comp_price
price_diff
run_date
(unique: sku_name + my_price)
```

## ignored_sku_mapping

```
primary_sku_id
ignored_sku_id
(unique pair)
```

## price_history

```
sku_id
sku_name
price
category_code
timestamp
```

---

# ⚙️ Tech Stack

| Component    | Tech                            |
| ------------ | ------------------------------- |
| Backend APIs | FastAPI                         |
| Analytics    | Python + Pandas                 |
| Database     | MySQL (configurable PostgreSQL) |
| Dashboard UI | Streamlit                       |
| ORM          | SQLAlchemy                      |
| Container    | Docker                          |
| Charts       | Plotly                          |

---

# 🐳 Running with Docker

### Start MySQL + Adminer

```bash
docker compose up -d
```

Adminer:

```
http://localhost:8080
```

---

# 🧪 Local Environment Setup

### Create virtual env

```bash
python -m venv venv
venv\Scripts\activate
```

### Install dependencies

```bash
pip install -r requirements.txt
```

---

# 🗄️ Initialize DB

```bash
python -m shared.db.init_db
```

---

# 🚀 Run Services

## 1️⃣ Ingestion Service

```bash
uvicorn ingestion_service.app.api:app --port 8001 --reload
```

### Load SKU

```
POST http://localhost:8001/ingest/sku
```

### Load price

```
POST http://localhost:8001/ingest/price
```

### Load competitor

```
POST http://localhost:8001/ingest/competitor
```

---

## 2️⃣ Analytics Engine

```bash
uvicorn analytics_service.app.api:app --port 8002 --reload
```

Run analytics:

```
POST http://localhost:8002/analytics/run
```

Scheduled: every 24h (future cron)

---

## 3️⃣ Dashboard API

```bash
uvicorn dashboard_service.app.api.dashboard_api:app --port 8003 --reload
```

---

## 4️⃣ Streamlit BI Dashboard

```bash
streamlit run dashboard_service/app/ui/app.py
```

Open:

```
http://localhost:8501
```

---

# 📊 Available Dashboard Endpoints

| Endpoint                 | Purpose            |
| ------------------------ | ------------------ |
| /sku-table               | SKU pricing table  |
| /price-trend/{sku}       | SKU history        |
| /related-sku/{sku}       | Related SKUs       |
| /revenue-risk-competitor | Revenue loss       |
| /daily-price-war         | Price drop tracker |

---

# 🧠 Future Roadmap (Phase-B & C)

### Auto Repricing Engine

* AI price recommendation
* Margin protection
* Dynamic repricing

### Alert System

* Slack alerts
* Email alerts
* Price war notifications

### AI Prediction

* Competitor drop prediction
* Demand-based pricing
* Smart price suggestion

### SaaS Version

* Multi company
* Multi tenant
* Cloud deployment

---

# 🏁 Summary

This platform provides:
* Complete price intelligence
* Executive BI insights
* Revenue risk tracking
* Competitor monitoring
* Production-grade architecture

