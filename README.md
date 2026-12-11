# SpendPulse – Personal Health & Expense Data Warehouse

An end-to-end ETL data pipeline and interactive analytics dashboard that unifies multi-format health logs (JSON) and UPI expense records (CSV) to uncover cross-domain behavioral patterns while enforcing strict data-quality rules.

## Architecture
1. **Multi-Source Ingestion (`run_pipeline.py`)**: Extracts heterogeneous expense (`CSV`) and sleep (`JSON`) event logs.
2. **Validation & Quarantine Engine**: Enforces boundary rules, deduplicates records via unique event IDs, and routes malformed rows into a `quarantine_logs` audit table instead of crashing the pipeline.
3. **Relational Warehouse (`SQLite`)**: Stores normalized tables with `PRIMARY KEY` constraints for idempotent reloads.
4. **Interactive Analytics (`app.py`)**: A two-tab Streamlit dashboard surfacing sleep-vs-spending correlations and real-time pipeline health metrics.

## How to Run Locally
```bash
pip install -r requirements.txt
python run_pipeline.py
python -m streamlit run app.py