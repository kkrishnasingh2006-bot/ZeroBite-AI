
import numpy as np
from sklearn.linear_model import LinearRegression

food_data = {
    "Tomatoes": [10, 12, 11, 15, 14, 17, 18],
    "Potatoes": [20, 22, 21, 24, 25, 27, 28],
    "Milk": [5, 6, 5, 7, 8, 7, 9],
    "Rice": [15, 16, 18, 17, 20, 21, 22],
    "Bread": [8, 9, 10, 9, 12, 13, 14],
    "Apples": [6, 8, 7, 9, 10, 11, 12]
}

food_units = {
    "Tomatoes": "kg",
    "Potatoes": "kg",
    "Milk": "litres",
    "Rice": "kg",
    "Bread": "packets",
    "Apples": "kg"
}

def predict_demand(food_name, days):

    demand = food_data[food_name]

    X = np.arange(1, len(demand) + 1).reshape(-1, 1)
    y = np.array(demand)

    model = LinearRegression()
    model.fit(X, y)

    future_days = np.arange(
        len(demand) + 1,
        len(demand) + days + 1
    ).reshape(-1, 1)

    predictions = model.predict(future_days)

    return [
        round(max(0, float(value)), 2)
        for value in predictions
    ]