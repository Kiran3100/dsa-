class ConsoleReporter:

    def report(self, results):
        print("\n===== RAG EVAL REPORT =====")

        for section, metrics in results.items():
            print(f"\n[{section.upper()}]")
            for k, v in metrics.items():
                print(f"{k}: {v}")
