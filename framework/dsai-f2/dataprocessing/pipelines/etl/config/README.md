# ⚙️ Framework Configuration Guide

This framework uses a hierarchical YAML-based configuration system. Follow the sections below to configure the environment, define data sources, and create ETL jobs.

---

## 🌍 1. Global Configuration (`config/base_config.yaml`)
The `base_config.yaml` acts as the **DNA** of the framework. it contains default settings that apply to all jobs unless overridden.

* **When to modify:** Only when adding global features or changing default framework behavior (e.g., default logging levels, common Spark shuffle partitions).
* **Key Components:** Default app name, global storage paths, and core framework constants.

---

## 🏗️ 2. Environment Overrides (`config/environments/`)
Contains environment-specific settings (Dev, QA, Prod). These files override the `base_config.yaml`.

* **When to create/modify:** When moving to a new infrastructure (e.g., switching from Local to Ozone/Yarn).
* **How to create:**
    1.  Copy `base_env.yaml` from the `base/` folder.
    2.  Define the `spark.master` (local, yarn, or kubernetes).
    3.  Set the `storage.base_path` specific to that environment.

---

## 🔌 3. Data Sources (`config/sources/`)
Defines **How** to connect to the data. It is decoupled from the job logic.

* **Categories:** `jdbc/` (Databases), `filesystem/` (S3/FTP/Local), and `streaming/` (Kafka).
* **When to create:** When a new database, bucket, or Kafka cluster needs to be accessed.
* **How to create:** 1.  Go to `config/sources/base/` and copy the relevant template (JDBC, Filesystem, or Kafka).
    2.  Update connection details (URL, Driver, Protocol).
    3.  Save the file in the respective category folder (e.g., `config/sources/jdbc/mysql_erp.yaml`).

---

## 🎯 4. Job Definitions (`config/jobs/`)
The Job file is the **Entry Point**. It ties a **Source** to a **Pipeline Pattern**.

* **When to create:** For every new dataset ingestion or transformation task.
* **How to create:**
    1.  Identify the layer (**Bronze** for ingestion, **Silver** for transformation).
    2.  Copy a template from `config/jobs/base/`.
    3.  **Map the Source:** Set `source.config_name` to match your file in `config/sources/`.
    4.  **Map the Pipeline:** Select one of the **6 Master Patterns** (e.g., `structured_silver_pipeline`).
    5.  **Set Target:** Define the destination table name and write mode (`append`/`overwrite`).

---

## 🔄 Configuration Merging Logic (The Flow)

When you run a job, the framework merges configurations in the following priority:
1.  **Level 1 (Base):** Loads `base_config.yaml`.
2.  **Level 2 (Environment):** Overwrites Base with `dev.yaml` or `prod.yaml`.
3.  **Level 3 (Job):** Overwrites previous levels with specific `job.yaml` parameters.



---

## 🚀 Quick Start: Creating a New Use Case
To onboard a new dataset (e.g., "Customer Data" from MySQL to Silver):
1.  **Source:** Create `config/sources/jdbc/cust_db.yaml`.
2.  **Job:** Create `config/jobs/customer_silver_job.yaml`.
3.  **Execute:** ```bash
    python main.py --env dev --job customer_silver_job
    ```