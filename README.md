# Generic Database Chatbot

A production‑ready, generic Database Chatbot powered by Streamlit and local LLMs (via Ollama). This chatbot allows users to query any relational database (SQLite, PostgreSQL, MySQL, SQL Server, etc.) using natural language. It translates natural language questions into secure SELECT statements, executes them, and formats the output into clean, human‑readable answers.

---

## 🏗️ Project Architecture & Files

The project has been refactored into a modular, production-ready layout:

- **`app.py`**: The Streamlit user interface and application controller. It manages chat history, expands short-form queries, calls the SQL agent, executes queries using the database connector, and displays human-friendly answers.
- **`db_interface.py`**: The database abstraction layer. It implements a generic `SQLAlchemyConnector` that can connect to any relational database using a standard SQLAlchemy connection string. It automatically handles database introspection (tables, columns, data types) and foreign key relationships.
- **`sql_agent.py`**: The core LLM interface using Ollama (`qwen2.5:7b`). It contains the prompts and functions for database classification (checking if a query can be answered using the database), SQL generation, SQL cleaning/validation (preventing non-SELECT statements and injections), and SQL self-correction.
- **`northwind.db`**: A sample SQLite database containing standard tables (Customers, Orders, Employees, Products, etc.) used as the default fallback for local testing.
- **`Dockerfile`**: Defines the Docker container environment, packaging all dependencies and exposing the Streamlit service on port `8501`.
- **`requirements.txt`**: Declares the Python packages required for the project, including database drivers like `psycopg2-binary` (PostgreSQL) and `pymysql` (MySQL).
- **`tests/`**: Contains automated tests:
  - `test_db_interface.py`: Unit tests verifying table extraction, data fetching, and foreign key relationships.
  - `test_sql_agent.py`: Unit tests validating SQL cleaning, security filtering, and correct keyword generation.

---

## 💻 Ryzen 7 & RTX 3050 Laptop Optimization

Running local models smoothly on hardware like an **AMD Ryzen 7 CPU** and an **NVIDIA RTX 3050 GPU (4GB VRAM)** requires understanding how Ollama allocates resources:

1. **GPU Acceleration**: A 7B parameter model like `qwen2.5:7b` requires approximately 4.7 GB of VRAM. While the RTX 3050 has 4GB of physical VRAM, Ollama handles this gracefully by performing **partial offloading** (running most layers on the GPU and the remaining layers on the Ryzen 7 CPU).
2. **Setup for GPU**:
   - Install the official **NVIDIA Drivers** and **CUDA Toolkit** on Windows.
   - Run the native Windows installation of **Ollama**. It will automatically detect the RTX 3050 and use CUDA acceleration, yielding fast generation speeds (~20-30 tokens/second).
3. **Running inside Docker**:
   - If running the chatbot within Docker, ensure you install the [NVIDIA Container Toolkit](https://docs.nvidia.com/datacenter/cloud-native/container-toolkit/latest/install-guide.html).
   - Run the container with GPU access enabled:
     ```bash
     docker run --gpus all -p 8501:8501 database-chatbot
     ```

---

## 🐳 Why do we have a Dockerfile?

The `Dockerfile` is provided for the following reasons:
1. **Consistency**: It ensures the application runs exactly the same way on any machine (development, staging, or production) by wrapping Python, package dependencies, and settings in a single container.
2. **Simplified Deployment**: It allows you to deploy the chatbot to cloud platforms (AWS ECS, Google Cloud Run, Azure Container Instances) or orchestration platforms (Kubernetes) with a single command.
3. **Isolate Dependencies**: It keeps the host system clean of additional database drivers, specific Python runtimes, and other dependencies.

---

## ⚙️ How to Run the Project

### Local Installation

1. **Start Ollama** and pull the required model:
   ```bash
   ollama pull qwen2.5:7b
   ```

2. **Configure virtual environment & dependencies**:
   ```bash
   python -m venv venv
   # On Windows:
   venv\Scripts\activate
   # On macOS/Linux:
   source venv/bin/activate

   pip install -r requirements.txt
   ```

3. **Database Configuration** (Optional):
   By default, the chatbot connects to the local `northwind.db`. To connect to a different database, set the `DATABASE_URL` environment variable:
   ```bash
   # Example for PostgreSQL:
   set DATABASE_URL=postgresql://user:password@localhost:5432/dbname
   # Example for MySQL:
   set DATABASE_URL=mysql+pymysql://user:password@localhost:3306/dbname
   ```

4. **Launch Streamlit**:
   ```bash
   streamlit run app.py
   ```

### Running with Docker

1. **Build the container**:
   ```bash
   docker build -t database-chatbot .
   ```

2. **Run the container**:
   ```bash
   docker run -p 8501:8501 -e DATABASE_URL="sqlite:///app/northwind.db" database-chatbot
   ```

---

## 🧪 Running Automated Tests

Verify that connection management and query generation work by running:
```bash
pytest
```
All tests will run using a secure, temporary SQLite memory database.

---

## 🛡️ Key Features for Production Readiness

### 1. SQL Self-Correction Loop
If the generated SQL query encounters a database error (e.g. spelling error or incorrect column join), the system catches the error, passes the failed SQL and error message back to the LLM, and asks for a correction. It retries up to 2 times, ensuring smooth execution without user-facing crashes.

### 2. Strict Security Filter
The system inspects generated SQL string inputs for forbidden commands (`DELETE`, `UPDATE`, `DROP`, `ALTER`, etc.) before execution, guaranteeing that the database remains read-only.

### 3. Short-Form query expansion
Queries containing 3 or fewer words (e.g. `"customers count"`) are automatically expanded into descriptive questions for the SQL agent to prevent hallucinated statements.
