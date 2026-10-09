import pandas as pd

data = pd.DataFrame({"price":[100,110,120,130], "sales":[500,470,430,390]})
data["revenue"] = data["price"] * data["sales"]

control_revenue = data["revenue"].mean()
treatment_revenue = data.loc[3, "revenue"]
causal_effect = treatment_revenue - control_revenue

print("Estimated Pricing Effect:", causal_effect)
