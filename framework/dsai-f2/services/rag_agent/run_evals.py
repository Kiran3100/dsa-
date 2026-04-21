from app.evals.eval_pipeline import EvalPipeline
from app.evals.reports.console_reporter import ConsoleReporter

pipeline = EvalPipeline()
results = pipeline.run()

ConsoleReporter().report(results)
