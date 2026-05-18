import re

filepath = r"C:\Users\jalal\airflow-docker\docker-compose.yaml"

with open(filepath, 'r', encoding='utf-8') as f:
    content = f.read()

# Remove the incorrectly appended selenium-chrome text from the end of the file
bad_block = """
  selenium-chrome:
    image: selenium/standalone-chrome:latest
    container_name: selenium-chrome
    ports:
      - "4444:4444"
    shm_size: '2g'
"""
content = content.replace(bad_block, "")

# Insert it properly under 'services:'
correct_block = """services:
  selenium-chrome:
    image: selenium/standalone-chrome:latest
    container_name: selenium-chrome
    ports:
      - "4444:4444"
    shm_size: '2g'
"""

if "selenium-chrome" not in content:
    content = content.replace("services:", correct_block, 1)

with open(filepath, 'w', encoding='utf-8') as f:
    f.write(content)

print("Fixed docker-compose.yaml")
