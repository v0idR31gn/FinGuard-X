# FinGuard X

**AI-powered financial intelligence and fraud detection — Working Prototype**

FinGuard X is a fintech working prototype that demonstrates multi-gateway payment monitoring, machine learning-based fraud detection and financial analytics through a unified dashboard.

## Features

- Financial dashboard with database-driven transaction statistics.
- Simulated Razorpay, Cashfree and PayU payment gateways.
- Transaction management, filtering and CSV export.
- Fraud risk scoring using Random Forest and anomaly detection using Isolation Forest.
- Explainable risk analysis using feature sensitivity.
- Gateway recommendations based on historical success rates.
- Simulated settlement reconciliation and mismatch detection.
- Full and partial simulated refunds.
- Moving-average revenue forecasting.
- Financial assistant with predefined analytics questions.
- Interactive payment simulation lab.
- Business account registration, login and user-scoped records.
- Activity audit trail and ML evaluation metrics.
- Responsive dashboard with dark and light themes.

## Technology Stack

| Component        | Technology            |
|------------------|-----------------------|
| Frontend         | HTML, CSS, JavaScript |
| Backend          | Python                |
| Database         | SQLite                |
| Machine Learning | scikit-learn, NumPy   |
| Testing          | unittest              |

## Installation

Run the following commands from the downloaded or cloned project directory. Python 3.11 or 3.12 is recommended.

### Linux

``` bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python app.py
```

### Windows (PowerShell)

``` powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python app.py
```

Open <http://127.0.0.1:8000> and register a business account to explore the dashboard with automatically generated sample transactions.

## Testing

``` bash
python -m unittest -v
```

## Prototype Scope

This project is intended for educational and demonstration purposes. Payments, refunds and settlement statements are simulated, and the ML models use synthetic data. The financial assistant uses predefined queries rather than an LLM. No real funds, merchant credentials or external AI API keys are required.
