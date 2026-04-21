import pandas as pd
import numpy as np
from sklearn.linear_model import LinearRegression
from sklearn.metrics import r2_score, mean_absolute_error

class PriceElasticityModel:

    def __init__(self):
        self.models = {}
        self.metrics = {}

    # =========================================
    # PREPARE TRAINING DATA
    # =========================================
    def prepare_data(self, master_df, orders_df):

        orders_df.columns = orders_df.columns.str.lower()

        demand = (
            orders_df.groupby("sku_id")["quantity"]
            .sum()
            .reset_index()
        )
        demand.columns = ["sku_id", "demand_qty"]

        df = master_df.merge(demand, on="sku_id", how="left")
        df["demand_qty"] = df["demand_qty"].fillna(0)

        # remove zero demand rows
        df = df[df["demand_qty"] > 0]

        return df[[
            "sku_id",
            "current_price",
            "demand_qty",
            "competitor_price",
            "inventory_bucket"
        ]]
    
    # =========================================
    # TRAIN MODEL PER SKU
    # =========================================
#    def train(self, df):

#         for sku, g in df.groupby("sku_id"):

#             if len(g) < 2:
#                 continue

#             X = g[["current_price"]].values
#             y = g["demand_qty"].values

#             model = LinearRegression()
#             model.fit(X, y)
 
#             self.models[sku] = model

#         print(f"Elasticity models trained for {len(self.models)} SKUs")

    # def train(self, df):
    #     for sku, g in df.groupby("sku_id"):

    #         base_price = g["current_price"].iloc[0]
    #         base_demand = g["demand_qty"].iloc[0]

    #         if base_demand <= 0:
    #             continue

    #         prices = []
    #         demands = []

    #         # simulate price elasticity
    #         for p in np.linspace(base_price*0.7, base_price*1.3, 10):

    #             # assume demand drops when price rises
    #             elasticity_factor = (base_price / p)

    #             simulated_demand = base_demand * elasticity_factor
    #             simulated_demand = max(simulated_demand, 0)

    #             prices.append(p)
    #             demands.append(simulated_demand)

    #         X = np.array(prices).reshape(-1,1)
    #         y = np.array(demands)

    #         model = LinearRegression()
    #         model.fit(X, y)

    #         self.models[sku] = model

    #     print(f"Elasticity models trained for {len(self.models)} SKUs")

    def train(self, df):
        for sku, g in df.groupby("sku_id"):

            base_price = g["current_price"].iloc[0]
            base_demand = g["demand_qty"].iloc[0]

            if base_demand <= 0:
                continue

            prices = []
            demands = []

            # create synthetic elasticity training
            for p in np.linspace(base_price*0.7, base_price*1.3, 12):

                elasticity_factor = (base_price / p)
                demand_sim = base_demand * elasticity_factor
                demand_sim = max(demand_sim, 0)

                prices.append(p)
                demands.append(demand_sim)

            X = np.array(prices).reshape(-1,1)
            y = np.array(demands)

            from sklearn.linear_model import LinearRegression
            model = LinearRegression()
            model.fit(X, y)

            preds = model.predict(X)

            # ===============================
            # METRICS
            # ===============================
            r2 = r2_score(y, preds)
            mae = mean_absolute_error(y, preds)
            mape = np.mean(np.abs((y - preds) / (y+1))) * 100

            self.models[sku] = model

            self.metrics[sku] = {
                "r2": round(r2,4),
                "mae": round(mae,2),
                "mape": round(mape,2)
            }

        print(f"Elasticity models trained for {len(self.models)} SKUs")

    # =========================================
    # FIND OPTIMAL PRICE
    # =========================================
    def predict_optimal_price(self, row):

        sku = row["sku_id"]
        current_price = row["current_price"]

        if sku not in self.models:
            return current_price

        model = self.models[sku]

        best_price = current_price
        best_revenue = 0

        # simulate price range
        for p in np.linspace(current_price*0.7, current_price*1.3, 20):

            demand_pred = model.predict([[p]])[0]
            demand_pred = max(demand_pred, 0)

            revenue = p * demand_pred

            if revenue > best_revenue:
                best_revenue = revenue
                best_price = p

        return round(best_price, 2)
    
    def get_metrics(self, sku):
        if sku not in self.metrics:
            return None, None, None

        m = self.metrics[sku]
        return m["r2"], m["mae"], m["mape"]