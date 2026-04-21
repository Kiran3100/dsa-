import mlflow

def compare_champion_challenger(df):
    
    champion_rev = df["champion_revenue"].sum()
    challenger_rev = df["challenger_revenue"].sum()

    lift = challenger_rev - champion_rev

    pct = 0
    if champion_rev > 0:
        pct = (lift / champion_rev) * 100

    return {
        "champion_revenue": champion_rev,
        "challenger_revenue": challenger_rev,
        "revenue_lift": lift,
        "lift_pct": pct
    }