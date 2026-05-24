import os
import threading
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed

from src.sunat_client import create_session, build_headers, get_total_pages, get_page_comprobantes, download_xml, SessionExpiredError
from src.logger import safe_print, save_result_to_csv
from src.config import MAX_HILOS

def process_page(page_num: int, auth_data: dict, start_date: str, end_date: str, status_code: str, download_dir: str, stop_event: threading.Event, base_url: str = None) -> dict:
    """
    Worker function to process a single page of results, extract the XML identifiers,
    and download the respective ZIP files. Checks the stop_event before making requests.
    """
    thread_name = threading.current_thread().name
    safe_print(f"[{thread_name}] Processing page {page_num}...")

    session = create_session()
    headers = build_headers(auth_data["auth_header"], auth_data["cookie_header"])

    results = {
        "page": page_num,
        "downloaded_xmls": 0,
        "errors": 0
    }

    if stop_event.is_set():
        return results

    try:
        # Fetch the list of receipts for the current page
        comprobantes = get_page_comprobantes(session, headers, page_num, start_date, end_date, status_code, base_url=base_url)
        safe_print(f"[{thread_name}] Found {len(comprobantes)} records on page {page_num}")

        for item_index, comprobante in enumerate(comprobantes, start=1):
            if stop_event.is_set():
                break

            xml_id = ""
            zip_name = ""

            try:
                # Construct the unique identifier for the XML file
                xml_id = f"{comprobante['datosEmisor']['numRuc']}-{comprobante['codCpe']}-{comprobante['numSerie']}-{comprobante['numCpe']}"
                zip_name = f"{xml_id}.zip"

                folder = os.path.join(download_dir, f"page_{page_num}")
                os.makedirs(folder, exist_ok=True)
                zip_path = os.path.join(folder, zip_name)

                # Skip download if the file already exists locally
                if os.path.exists(zip_path):
                    save_result_to_csv(download_dir, {
                        "execution_date": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                        "start_date": start_date,
                        "end_date": end_date,
                        "status_code": status_code,
                        "page": page_num,
                        "page_item": item_index,
                        "xml_id": xml_id,
                        "zip_name": zip_name,
                        "status": "ALREADY_EXISTS",
                        "message": "File already existed, skipping download",
                    })
                    continue

                # Download the XML ZIP content
                zip_content = download_xml(session, headers, xml_id, base_url=base_url)
                with open(zip_path, "wb") as f:
                    f.write(zip_content)

                results["downloaded_xmls"] += 1
                
                # Log success
                save_result_to_csv(download_dir, {
                    "execution_date": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    "start_date": start_date,
                    "end_date": end_date,
                    "status_code": status_code,
                    "page": page_num,
                    "page_item": item_index,
                    "xml_id": xml_id,
                    "zip_name": zip_name,
                    "status": "DOWNLOADED",
                    "message": "",
                })

            except Exception as e:
                # Log individual file error
                results["errors"] += 1
                save_result_to_csv(download_dir, {
                    "execution_date": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    "start_date": start_date,
                    "end_date": end_date,
                    "status_code": status_code,
                    "page": page_num,
                    "page_item": item_index,
                    "xml_id": xml_id,
                    "zip_name": zip_name,
                    "status": "ERROR",
                    "message": str(e),
                })

    except SessionExpiredError:
        stop_event.set()
        safe_print(f"\n[CRITICAL] Session Expired on page {page_num}! Stopping process...")
        save_result_to_csv(download_dir, {
            "execution_date": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "start_date": start_date,
            "end_date": end_date,
            "status_code": status_code,
            "page": page_num,
            "page_item": "-",
            "xml_id": "-",
            "zip_name": "-",
            "status": "SESSION_EXPIRED",
            "message": "Session expired (401). Process stopped. Resume from this page.",
        })
        raise

    except Exception as e:
        # Log page-level error
        safe_print(f"[{thread_name}] Critical error processing page {page_num}: {e}")
        results["errors"] += 1

    return results


def download_all(auth_data: dict, start_date: str, end_date: str, status_code: str, download_dir: str, start_page: int = 1, on_page_complete: callable = None, base_url: str = None, max_threads: int = MAX_HILOS):
    """
    Orchestrates the multi-threaded download process for all available pages.
    """

    os.makedirs(download_dir, exist_ok=True)

    session = create_session()
    headers = build_headers(auth_data["auth_header"], auth_data["cookie_header"])
    
    # First, detect how many total pages we need to iterate over
    total_pages = get_total_pages(session, headers, start_date, end_date, status_code, base_url=base_url)

    if total_pages <= 0:
        print("No records found for the given criteria.")
        return

    # Ensure start page is valid
    start_page = max(1, int(start_page))
    pages_to_process = list(range(start_page, total_pages + 1))

    max_threads = max(1, int(max_threads))
    print(f"\nStarting multi-threaded download using {max_threads} threads.")
    print(f"Processing pages {start_page} to {total_pages}...")

    # Event flag to signal all threads to stop if a 401 is encountered
    stop_event = threading.Event()

    # Spawn thread pool for concurrent page downloads
    with ThreadPoolExecutor(max_workers=max_threads) as executor:
        futures = {
            executor.submit(
                process_page, 
                p, 
                auth_data, 
                start_date, 
                end_date, 
                status_code, 
                download_dir,
                stop_event,
                base_url
            ): p
            for p in pages_to_process
        }

        # Wait for all threads to complete
        completed = 0
        for future in as_completed(futures):
            try:
                future.result()
            except SessionExpiredError:
                pass  # Already handled inside the thread
            except Exception as e:
                print(f"Thread execution error: {e}")
            finally:
                completed += 1
                if on_page_complete:
                    on_page_complete(completed, len(pages_to_process))

    if stop_event.is_set():
        print("\n\033[91m===============================================================")
        print("[X] THE SESSION EXPIRED BEFORE FINISHING ALL PAGES [X]")
        print("To continue without losing progress, go to your .env file and")
        print("update SUNAT_START_PAGE with the page where it stopped.")
        print("===============================================================\033[0m\n")
