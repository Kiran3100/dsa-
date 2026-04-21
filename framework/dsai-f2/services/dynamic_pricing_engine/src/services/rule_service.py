from engine.rule_engine import generate_rule_output

def run_rule_service(master_df):
    """
    Executes rule-based pricing only.
    """
    result = generate_rule_output(master_df)
    return result