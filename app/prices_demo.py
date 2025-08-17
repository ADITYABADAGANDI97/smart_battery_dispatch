prices = [40, 60, 130, 80, 30]   # example electricity prices
LOW = 50
HIGH = 120
capacity = 100   # total battery capacity in kWh
soc = 50         # current energy in the battery (state of charge)

for p in prices:
    if p <= LOW and soc < capacity:
        soc += 10
        action = "charge"
    elif p >= HIGH and soc > 0:
        soc -= 10
        action = "discharge"
    else:
        action = "hold"
    print(f"price={p} → action={action}, soc={soc}")
