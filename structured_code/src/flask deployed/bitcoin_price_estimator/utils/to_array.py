## Return X and y from the merged dataframe

import pandas as pd
import numpy as np

def data_to_array(df):
    target_column = ['Close']
    feature_columns = [col for col in df.columns if col not in target_column]
    X = []
    y = []
    for i in range(len(df)):
        features = df[feature_columns]
        target = df[target_column]
        X = features.to_numpy()
        y = target.to_numpy()
    return np.array(X), np.array(y).reshape(-1, 1)