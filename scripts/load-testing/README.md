# Load testing

A [Locust](https://locust.io) script that simulates users hitting the API.
Run it against a local or staging backend, never against production.

```bash
cd scripts/load-testing
pip install -r requirements.txt
locust -f load_test.py --host=http://localhost:8000
```

Then open http://localhost:8089 to start a run.
