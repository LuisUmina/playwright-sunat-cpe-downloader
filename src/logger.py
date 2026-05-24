import os
import csv
import threading
from datetime import datetime

# Locks for thread-safe operations
print_lock = threading.Lock()
csv_lock = threading.Lock()

def safe_print(*args, **kwargs):
    """
    Thread-safe print function to prevent console output overlapping when running multiple threads.
    """
    with print_lock:
        print(*args, **kwargs)

def save_result_to_csv(download_dir: str, row_data: dict):
    """
    Saves a download result to the CSV report in a thread-safe manner.
    """
    os.makedirs(download_dir, exist_ok=True)
    csv_path = os.path.join(download_dir, "download_report.csv")
    
    fieldnames = [
        "execution_date",
        "start_date",
        "end_date",
        "status_code",
        "page",
        "page_item",
        "xml_id",
        "zip_name",
        "status",
        "message",
    ]
    
    with csv_lock:
        file_exists = os.path.exists(csv_path)
        with open(csv_path, "a", newline="", encoding="utf-8-sig") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            if not file_exists:
                writer.writeheader()
            writer.writerow(row_data)
