import pandas as pd
cyc = pd.read_csv("data/derived/cycles.csv")
print(cyc[(cyc.dataset == "DS01") & (cyc.unit == 3)].filter(like="_res").describe().T.round(3))

engine = pd.read_csv("data/derived/engines.csv")
print("\n")
print(engine.describe().T.round(3))
