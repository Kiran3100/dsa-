from sklearn.linear_model import LinearRegression
from sklearn.ensemble import RandomForestRegressor
from xgboost import XGBRegressor
import mlflow
from mlflow.tracking import MlflowClient
from config.config_service import get_active_config

class ModelFactory:

    @staticmethod
    def create(model_name):

        if model_name == "linear":
            return LinearRegression()

        elif model_name == "rf":
            return RandomForestRegressor(
                n_estimators=200,
                max_depth=6,
                random_state=42
            )
        elif model_name == "xgboost":
            return XGBRegressor(
                n_estimators=300,
                learning_rate=0.05,
                max_depth=5,
                subsample=0.8,
                colsample_bytree=0.8,
                random_state=42
            )

        else:
            raise ValueError(f"Unsupported model type: {model_name}")
        
def load_production_model():
    config = get_active_config()

    model_name = config["mlflow"]["registry_model_name"]
    model_uri = f"models:/{model_name}/Production"
    model = mlflow.pyfunc.load_model(model_uri)

    return model

def load_champion_challenger_models(model_name="xgboost"):
    client = MlflowClient()
    registered_model_name = f"dynamic_pricing_{model_name}"
    try:

        champion_uri = f"models:/{registered_model_name}/Production"
        challenger_uri = f"models:/{registered_model_name}/Staging"

        champion = mlflow.pyfunc.load_model(champion_uri)
        challenger = mlflow.pyfunc.load_model(challenger_uri)

        return champion, challenger

    except Exception as e:

        print("Champion/Challenger models not available")
        print(str(e))

        return None, None