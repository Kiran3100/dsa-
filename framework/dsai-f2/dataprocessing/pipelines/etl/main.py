import argparse
import yaml
import os
import sys
import importlib
from typing import Dict, Any

# Add src to python path to allow imports from jobs
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

def load_config(env: str) -> Dict[str, Any]:
    base_config_path = os.path.join(os.path.dirname(__file__), 'config','jobs', 'base_config.yaml')
    env_config_path = os.path.join(os.path.dirname(__file__), 'config', 'environments', f'{env}.yaml')

    if not os.path.exists(base_config_path):
        raise FileNotFoundError(f"Base config not found at {base_config_path}")
    
    with open(base_config_path, 'r') as f:
        config = yaml.safe_load(f) or {}

    if os.path.exists(env_config_path):
        with open(env_config_path, 'r') as f:
            env_config = yaml.safe_load(f) or {}
            # Simple recursive merge could be better, but generic update for now
            # For a proper production system, use a library like deepmerge
            update_recursive(config, env_config)
    else:
        print(f"Warning: Environment config for '{env}' not found at {env_config_path}")

    # Add environment info to config
    config['environment'] = env
    
    return config

def update_recursive(d: Dict, u: Dict) -> Dict:
    for k, v in u.items():
        if isinstance(v, dict):
            d[k] = update_recursive(d.get(k, {}), v)
        else:
            d[k] = v
    return d

def main():
    parser = argparse.ArgumentParser(description="ETL Pipeline Runner")
    parser.add_argument('--job', required=True, help="Name of the job module to run (e.g., order_bronze_job)")
    parser.add_argument('--env', required=True, help="Environment (dev, qa, prod)")
    
    args = parser.parse_args()
    
    # Load Configuration
    try:
        config = load_config(args.env)
        print(f"Loaded configuration for environment: {args.env}")
    except Exception as e:
        print(f"Error loading configuration: {e}")
        sys.exit(1)

    # Dynamic Job Loading
    try:
        # Assuming jobs are in src.jobs.<job_name>
        module_name = f"jobs.{args.job}"
        module = importlib.import_module(module_name)
        
        # Convention: Job class name is PascalCase version of snake_case job name
        class_name = "".join(x.title() for x in args.job.split('_'))
        
        if not hasattr(module, class_name):
             raise AttributeError(f"Module '{module_name}' does not have class '{class_name}'")
        
        JobClass = getattr(module, class_name)
        job_instance = JobClass(config)
        
        print(f"Executing Job: {class_name}")
        job_instance.run()
        
    except ImportError as e:
        print(f"Error importing job '{args.job}': {e}")
        sys.exit(1)
    except Exception as e:
        print(f"Error executing job '{args.job}': {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
