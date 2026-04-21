def remove_duplicate_skus(master, sku_df):

    sku_df.columns = sku_df.columns.str.lower()

    temp = master.merge(
        sku_df[["sku_id","display_name"]],
        on="sku_id",
        how="left"
    )

    temp = temp.sort_values(
        by=["display_name","current_price","sku_id"]
    )

    temp = temp.drop_duplicates(
        subset=["display_name","current_price"],
        keep="first"
    )

    return temp