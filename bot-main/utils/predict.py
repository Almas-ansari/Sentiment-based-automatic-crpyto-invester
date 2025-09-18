# Function to give out final predictions, takes model and numpy arrays as inputs, return a pandas dataframe
from sklearn.preprocessing import MinMaxScaler
import pandas as pd




def predict(model,X,y):
    
    X_scaler = MinMaxScaler()
    y_scaler = MinMaxScaler()
    
    X_scaler.fit(X)
    y_scaler.fit(y)
    
    X = X_scaler.transform(X)
    y = y_scaler.transform(y)
    
    X.reshape((X.shape[0], X.shape[1], 1))
    
    predicted = model.predict(X)
    
    predicted_prices = y_scaler.inverse_transform(predicted)
    real_prices = y_scaler.inverse_transform(y.reshape(-1, 1))

    return predicted_prices
    
    #stocks = pd.DataFrame({
    #    "Real": real_prices.ravel(),
    #    "Predicted": predicted_prices.ravel()
    #}, index = final_data.index[-len(real_prices): ]) 
    #
    #return stocks