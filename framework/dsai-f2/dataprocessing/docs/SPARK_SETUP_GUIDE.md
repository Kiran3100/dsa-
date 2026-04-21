# Spark Infrastructure Setup Guide

To run the Spark infrastructure locally, follow these steps.

## Prerequisites
- Python 3.10+
- Java 8 or 11 (JAVA_HOME set)
- Git Bash or Command Prompt
- **Windows Users**: `winutils.exe` (Hadoop executable)
    1.  Create a directory `d:\www\dsai-fusion\framework\dsai-f2\dataprocessing\hadoop\bin`
    2.  Download `winutils.exe` (compatible with Hadoop 3.3.x) from [cdarlint/winutils](https://github.com/cdarlint/winutils/blob/master/hadoop-3.3.5/bin/winutils.exe)
    3.  Place `winutils.exe` inside `hadoop\bin` folder.
    4.  (The setup script automatically points HADOOP_HOME to this folder if missing)

## Setup

1.  **Navigate to the project directory:**
    ```bash
    cd d:\www\dsai-fusion\framework\dsai-f2\dataprocessing
    ```

2.  **Run the Setup Script (Windows):**
    ```cmd
    setup_env.bat
    ```
    This script will:
    - Create a virtual environment (`venv`)
    - Install dependencies from `requirements.txt`
    - Run the validation test

3.  **Manual Setup (If script fails):**
    ```cmd
    python -m venv venv
    venv\Scripts\activate
    pip install -r requirements.txt
    set PYTHONPATH=%cd%
    python libs\common\engine\tests\validate_spark_setup.py
    ```

## Validation Output
If successful, you should see:
```
✅ Spark Session Created: Version 3.5.0
✅ Delta Extensions Active
✅ Delta Catalog Configured
✅ Delta Lake Write/Read SUCCESS
🎉 ALL CHECKS PASSED: Spark Infrastructure is Production-Ready!
```
