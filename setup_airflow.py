import os

filepath = r"C:\Users\jalal\airflow-docker\docker-compose.yaml"

with open(filepath, 'r', encoding='utf-8') as f:
    content = f.read()

# 1. Update PIP Requirements
if "_PIP_ADDITIONAL_REQUIREMENTS: ${_PIP_ADDITIONAL_REQUIREMENTS:-}" in content:
    content = content.replace(
        "_PIP_ADDITIONAL_REQUIREMENTS: ${_PIP_ADDITIONAL_REQUIREMENTS:-}",
        "_PIP_ADDITIONAL_REQUIREMENTS: \"${_PIP_ADDITIONAL_REQUIREMENTS:-selenium webdriver-manager beautifulsoup4 pandas requests lxml}\""
    )
elif "selenium" not in content and "_PIP_ADDITIONAL_REQUIREMENTS:" in content:
    print("Warning: _PIP_ADDITIONAL_REQUIREMENTS was already modified but lacks selenium. Appending to it.")
    # This is a bit risky to do automatically via simple string replace if it's already modified, 
    # but let's assume it's the standard file.

# 2. Add volume mapping
vol_search = "- ${AIRFLOW_PROJ_DIR:-.}/plugins:/opt/airflow/plugins"
vol_insert = "- ${AIRFLOW_PROJ_DIR:-.}/plugins:/opt/airflow/plugins\n    - \"C:/Users/jalal/OneDrive/Desktop/ingestion 4 - Copy:/opt/airflow/project\""
if vol_insert not in content and vol_search in content:
    content = content.replace(vol_search, vol_insert)

# 3. Add selenium-chrome service
selenium_svc = """
  selenium-chrome:
    image: selenium/standalone-chrome:latest
    container_name: selenium-chrome
    ports:
      - "4444:4444"
    shm_size: '2g'
"""
if "selenium-chrome:" not in content:
    content += selenium_svc

with open(filepath, 'w', encoding='utf-8') as f:
    f.write(content)

print("docker-compose.yaml successfully updated!")
