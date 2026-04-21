from engine.ai_engine import generate_ai_output

def run_ai_service(master_df,model_name="linear", model_version="v1.0",tolerance=0.05):
    """
    Executes AI-based pricing only.
    """
    master,metrics = generate_ai_output(master_df, model_name=model_name,   version=model_version, tolerance=tolerance)
    return master,metrics