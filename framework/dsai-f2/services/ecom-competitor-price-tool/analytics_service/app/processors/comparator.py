from analytics_service.app.utils.logger import get_logger

logger = get_logger("comparator")

def compare_prices(df):
    logger.info("Running price comparison logic")

    results = []

    grouped = df.groupby("sku_id")

    for sku_id, group in grouped:
        my_price = group["my_price"].iloc[0]
        sku_name = group["display_name"].iloc[0]
        comp_prices = group["competitor_price"].tolist()
        platforms = group["platform"].tolist()

        lower_platforms = []
        same_count = 0

        # -------------------------------
        # ⭐ calculate min competitor price
        # -------------------------------
        min_comp_price = None
        if comp_prices:
            min_comp_price = min(comp_prices)

        # ⭐ price difference
        price_diff = None
        if min_comp_price is not None:
            price_diff = round(my_price - min_comp_price, 2)

        for p, price in zip(platforms, comp_prices):
            if price < my_price:
                lower_platforms.append((p, price))
            if price == my_price:
                same_count += 1

        if all(price == my_price for price in comp_prices):
            code = 1
            details = "All same price"

        elif all(price > my_price for price in comp_prices):
            code = 2
            details = f"My price lowest vs {list(zip(platforms, comp_prices))}"

        elif len(lower_platforms) == 1:
            code = 3
            details = f"Higher than one platform {lower_platforms}"

        elif len(lower_platforms) >= 2:
            code = 4
            details = f"Higher than multiple {lower_platforms}"

        else:
            code = 0
            details = "No category"

        results.append({
            "sku_id": sku_id,
            "sku_name": sku_name,
            "my_price": my_price,
            "category_code": code,
            "details": str(details),
            "min_comp_price": min_comp_price,
            "price_diff": price_diff
        })

    return results