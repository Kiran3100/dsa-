# Demand Signal POC (Per SKU)

## 📌 Objective

Build a **Demand Signal per SKU** by combining:

* 🧾 Orders (actual purchases)
* 👀 Views (interest)
* 🛒 Add-to-Cart (intent)

### 🎯 Final Output

| sku_id     | demand_score | demand_bucket |
| ---------- | ------------ | ------------- |
| xsku2525_2 | 1.0          | HIGH          |
| xsku1335   | 0.5          | MED           |

---

## 🏗️ Architecture Placement

### 🔹 Bronze Layer

Store raw data:

* Orders → Excel / CSV
* GA4 → JSON

---

### 🔹 Silver Layer

#### 1. Clean Stage

* Standardize column names
* Ensure schema consistency

| Raw Column | Standard Column |
| ---------- | --------------- |
| product_id | sku_id          |
| qty        | quantity        |

---

#### 2. Feature Engineering Stage (CORE LOGIC)

---

## ⚙️ Step-by-Step Implementation

### ✅ Step 1: Process Orders Data

#### Input

| sku_id     | quantity |
| ---------- | -------- |
| xsku2525_2 | 2        |
| xsku2525_2 | 1        |
| xsku1335   | 0        |

#### Logic

```python
sales = (
    orders.groupby("sku_id")["quantity"]
    .sum()
    .reset_index()
)
```

#### Output

| sku_id     | total_sales |
| ---------- | ----------- |
| xsku2525_2 | 3           |
| xsku1335   | 0           |

---

### ✅ Step 2: Process GA4 Events (JSON)

#### Input JSON Example

```json
{
  "event_name": "view_item",
  "items": [
    {"item_id": "xsku2525_2", "price": 60.57}
  ]
}
```

#### Logic

```python
views = []
carts = []

for e in ga4:
    for item in e["items"]:
        if e["event_name"] == "view_item":
            views.append(item["item_id"])
        if e["event_name"] == "add_to_cart":
            carts.append(item["item_id"])
```

#### Extracted Lists

**Views:**

```
[xsku2525_2, xsku2525_2, xsku1335]
```

**Add to Cart:**

```
[xsku2525_2, xsku1335]
```

---

### ✅ Step 3: Count Frequencies

```python
views_df = pd.Series(views).value_counts()
carts_df = pd.Series(carts).value_counts()
```

#### Views Count

| sku_id     | views |
| ---------- | ----- |
| xsku2525_2 | 2     |
| xsku1335   | 1     |

#### Add-to-Cart Count

| sku_id     | add_to_cart |
| ---------- | ----------- |
| xsku2525_2 | 1           |
| xsku1335   | 1           |

---

### ✅ Step 4: Merge All Signals

```python
demand = sales
    .merge(views_df, on="sku_id", how="left")
    .merge(carts_df, on="sku_id", how="left")
    .fillna(0)
```

#### Output

| sku_id     | total_sales | views | add_to_cart |
| ---------- | ----------- | ----- | ----------- |
| xsku2525_2 | 3           | 2     | 1           |
| xsku1335   | 0           | 1     | 1           |

---

### ✅ Step 5: Normalize Values

```python
for c in ["total_sales", "views", "add_to_cart"]:
    demand[c] = demand[c] / demand[c].max()
```

#### Output

| sku_id     | total_sales | views | add_to_cart |
| ---------- | ----------- | ----- | ----------- |
| xsku2525_2 | 1.0         | 1.0   | 1.0         |
| xsku1335   | 0.0         | 0.5   | 1.0         |

---

### ✅ Step 6: Compute Demand Score

```python
demand["score"] = (
    0.5 * demand["total_sales"] +
    0.3 * demand["add_to_cart"] +
    0.2 * demand["views"]
)
```

#### Output

| sku_id     | score |
| ---------- | ----- |
| xsku2525_2 | 1.0   |
| xsku1335   | 0.5   |

---

### ✅ Step 7: Create Demand Buckets

```python
def bucket(x):
    if x > 0.7:
        return "HIGH"
    elif x > 0.4:
        return "MED"
    else:
        return "LOW"


demand["demand_bucket"] = demand["score"].apply(bucket)
```

#### Final Output

| sku_id     | demand_score | demand_bucket |
| ---------- | ------------ | ------------- |
| xsku2525_2 | 1.0          | HIGH          |
| xsku1335   | 0.5          | MED           |

---

## 🏆 Gold Layer Usage

This dataset can be used for:

* 📊 BI Dashboards
* 💰 Pricing Optimization
* 📉 Demand Forecasting
* 📦 Inventory Planning

---

## 💡 Key Insight

This model combines:

| Signal      | Meaning    |
| ----------- | ---------- |
| Views       | Interest   |
| Add to Cart | Intent     |
| Sales       | Conversion |

👉 **Demand = Behavior + Sales**

---

## 🚀 Next Steps

* Automate pipeline using Spark
* Store intermediate outputs in Delta Lake
* Schedule daily batch jobs
* Add time-based trends (daily / weekly demand)
* Enhance scoring using ML models

---

## 🧠 Summary

This POC transforms raw behavioral + transactional data into a **business-ready demand signal** that can directly power decision-making systems.
