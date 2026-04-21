# 🧪 Local MySQL CDC Testing Guide

This guide walks you through setting up a complete local environment with MySQL, Kafka, Debezium, and the CDC Streamer.

## 📋 Prerequisites

- Docker and Docker Compose installed
- Python 3.10+ installed
- This repository cloned

## 🚀 Step 1: Start the Infrastructure

The `docker/docker-compose.yml` file sets up:
- **Kafka**: Event streaming platform
- **MySQL**: Source database (pre-configured with row-based binlog)
- **Debezium Connect**: CDC connector runtime
- **Kafka UI**: Web interface to view topics (http://localhost:8080)

Run the following command:

```bash
cd docker
docker-compose down -v  # Clean up previous state
docker-compose up -d
```

Wait for about 30-60 seconds for all services to start. You can check status with:
```bash
docker-compose ps
```

## 🔌 Step 2: Register the Debezium Connector

Once the `connect` service is up (port 8083), register the MySQL connector.

**Windows PowerShell:**
```powershell
Invoke-RestMethod -Uri "http://localhost:8083/connectors" -Method Post -Body (Get-Content debezium-mysql-config.json -Raw) -ContentType "application/json"
```

**Bash / Git Bash:**
```bash
curl -i -X POST -H "Accept:application/json" -H "Content-Type:application/json" http://localhost:8083/connectors -d @debezium-mysql-config.json
```

**Verify it's running:**
```bash
curl -H "Accept:application/json" http://localhost:8083/connectors/mysql-inventory-connector/status
```
You should see `"state": "RUNNING"` for both the connector and the task.

## 👀 Step 3: Verify Data in Kafka

Open your browser to [http://localhost:8080](http://localhost:8080).
Navigate to **Topics**. You should see:
- `mysql-server.inventory.customers`
- `mysql-server.inventory.orders`

Since `docker-compose` initialized the database with some data, these topics should already have messages (Snapshot Read events, `op="r"`).

## 🏃 Step 4: Run the CDC Streamer

Now, run the Python framework to consume these events.

1. Navigate to the root of the data processing project:
   ```bash
   cd ..
   # You should be in: framework/dsai-f2/dataprocessing
   ```

2. Activate your virtual environment (if you have one) or set PYTHONPATH:
   ```bash
   # Windows Command Prompt
   set PYTHONPATH=%cd%\libs\common
   
   # Bash
   export PYTHONPATH="$(pwd)/libs/common"
   ```

3. Run the example script:
   ```bash
   python examples/cdc_streaming_example.py
   ```

You should see output filtering rapidly in your console, showing the initial snapshot checks.

## ✍️ Step 5: Test Real-Time Changes

Keep the Python script running. Open a **new terminal** to make changes to the database.

1. Connect to the MySQL container:
   ```bash
   docker exec -it mysql mysql -u mysqluser -p
   # Password: mysqlpw
   ```

2. Switch to the database:
   ```sql
   USE inventory;
   ```

3. **INSERT** a new record:
   ```sql
   INSERT INTO customers (first_name, last_name, email) VALUES ('John', 'Doe', 'john.doe@test.com');
   ```
   👉 Watch your Python console. You should see a `CREATE` / `INSERT` event appear almost instantly.

4. **UPDATE** the record:
   ```sql
   UPDATE customers SET email = 'john.modified@test.com' WHERE first_name = 'John';
   ```
   👉 You should see an `UPDATE` event.

5. **DELETE** the record:
   ```sql
   DELETE FROM customers WHERE first_name = 'John';
   ```
   👉 You should see a `DELETE` event.

## 🧹 Cleanup

When you are done testing:

1. Stop the Python script (Ctrl+C).
2. Stop the Docker containers:
   ```bash
   cd docker
   docker-compose down -v
   ```
   (The `-v` flag removes the volumes, resetting the database/kafka state).

---

**Troubleshooting:**

- **"No module named..."**: Ensure `requirements.txt` is installed and `PYTHONPATH` is set correctly.
- **Connection Refused**: Ensure Docker containers are running (`docker ps`).
- **No Events**: Check if the Debezium connector failed (`curl .../status`).
