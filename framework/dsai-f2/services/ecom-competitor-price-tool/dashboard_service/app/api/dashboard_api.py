from fastapi import FastAPI
from dashboard_service.app.services.dashboard_queries import *

app = FastAPI(title="BI Dashboard API")


@app.get("/summary")
def summary():
    return get_summary()


@app.get("/overpriced")
def overpriced():
    return get_overpriced_skus().to_dict(orient="records")


@app.get("/cheapest")
def cheapest():
    return get_cheapest_skus().to_dict(orient="records")

@app.get("/sku-table")
def sku_table():
    return get_sku_table().to_dict(orient="records")


@app.get("/price-change")
def price_change():
    return get_price_changes().to_dict(orient="records")


@app.get("/trend/{sku_id}")
def trend(sku_id:str):
    my, comp = get_sku_trend(sku_id)
    return {
        "my": my.to_dict(orient="records"),
        "comp": comp.to_dict(orient="records")
    }

@app.get("/executive-summary")
def exec_summary():
    return get_executive_summary()

@app.get("/revenue-risk-competitor")
def revenue_risk_comp():
    return get_revenue_risk_by_competitor()


@app.get("/daily-price-war")
def daily_price_war():
    return get_daily_price_war()

@app.get("/related-sku/{sku_id}")
def related_sku(sku_id: str):
    return get_related_skus(sku_id)
