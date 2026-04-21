# src/processors/common/ingestion/__init__.py
# -----------------------------------------------------------------------------
# Makes the ingestion/ folder a Python package so the auto-discovery engine
# (pkgutil / importlib walk in feature_registry.py) can import and scan it.
#
# Without this file the folder is invisible to Python's module system and
# silver_reader_stage / golden_writer_stage will never be registered,
# producing:  ProcessorRegistrationError: No processor registered with name
#
# Every subfolder under src/processors/common/ must have __init__.py:
#   assembly/    ✅ has __init__.py  → feature_assembler registered
#   categorical/ ✅ has __init__.py  → cardinality_check etc. registered
#   numerical/   ✅ has __init__.py  → binner, imputer etc. registered
#   sinks/       ✅ has __init__.py  → delta_offline_sink etc. registered
#   text_ts/     ✅ has __init__.py  → dt_extractor etc. registered
#   validation/  ✅ has __init__.py  → stats_validator etc. registered
#   ingestion/   ❌ WAS MISSING     → silver_reader_stage not found  ← FIXED HERE
# -----------------------------------------------------------------------------