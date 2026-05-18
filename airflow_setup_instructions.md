# Automating the Scraping Pipeline with Airflow (Docker)

I have prepared your workspace for full automation. Please follow these exact steps to connect your local Airflow Docker setup to this project.

## 1. Map your Workspace in Airflow's `docker-compose.yaml`

Open your Airflow `docker-compose.yaml` file (wherever it is installed on your PC). You need to mount this exact Windows folder into the Airflow container so the scripts and `data_lake` can be accessed.

Find the `volumes:` section under your main airflow services (often under `x-airflow-common`) and add the absolute path to this project:

```yaml
volumes:
  - ./dags:/opt/airflow/dags
  - ./logs:/opt/airflow/logs
  - ./plugins:/opt/airflow/plugins
  # ADD THIS LINE:
  - "C:/Users/jalal/OneDrive/Desktop/ingestion 4 - Copy:/opt/airflow/project"
```

## 2. Install Required Python Packages in Airflow

Airflow needs `selenium`, `beautifulsoup4`, and `pandas` installed inside the container. 
In the same `docker-compose.yaml`, look for the `environment:` variables section and add the pip requirements variable:

```yaml
environment:
  # ... other airflow variables ...
  _PIP_ADDITIONAL_REQUIREMENTS: "selenium webdriver-manager beautifulsoup4 pandas requests lxml"
```

## 3. Add a Standalone Chrome Container for Selenium

Because the official Airflow Docker image runs a headless Linux without Google Chrome, Selenium scripts will instantly crash. The standard best practice is to add a separate Chrome container to your `docker-compose.yaml` and connect to it.

Add this new service to your `services:` list in `docker-compose.yaml`:

```yaml
services:
  # ... (your existing airflow services like airflow-webserver, postgres, etc.) ...

  selenium-chrome:
    image: selenium/standalone-chrome:latest
    container_name: selenium-chrome
    ports:
      - "4444:4444"
    shm_size: '2g'
```

## 4. Copy the DAG

I have created an Airflow DAG in your project folder at: 
`C:\Users\jalal\OneDrive\Desktop\ingestion 4 - Copy\dags\job_scraper_dag.py`

**You must copy `job_scraper_dag.py` into your Airflow's actual `dags/` folder** (the one mapping to `/opt/airflow/dags`).

---

### How it all works together automatically:
1. I modified your `scrap_final_filtered.py` so that it automatically detects if it's running inside Airflow.
2. The DAG (`job_scraper_dag.py`) automatically passes an environment variable `SELENIUM_REMOTE_URL`.
3. When `scrap_final_filtered.py` sees this variable, it connects directly to the `selenium-chrome` container we added in step 3. 
4. The Bronze layer runs. When finished, the DAG immediately kicks off the Silver layer (`silver_layer.py`).

### Final Step
Once you update your `docker-compose.yaml` and copy the DAG file over, restart your Airflow environment:
```bash
docker-compose down
docker-compose up -d
```
The `job_scraping_pipeline` DAG will now appear in your Airflow UI ready to be turned on!
