from src.config import get_credentials, get_execution_params
from src.auth import capture_sunat_auth
from src.downloader import download_all

def main():
    """
    Main Entry Point. Coordinates the authentication via Playwright, and starts the multithreaded download process.
    """
    # Get parameters from .env
    start_date, end_date, status, output_dir, start_page = get_execution_params()
    if not start_date or not end_date:
        print("Error: SUNAT_START_DATE and SUNAT_END_DATE are required in the .env file.")
        return

    # Get credentials from .env
    ruc, user, password = get_credentials()
    if not all([ruc, user, password]):
        print("Error: Missing credentials. Please ensure SUNAT_RUC, SUNAT_USER, and SUNAT_PASSWORD are set in the .env file.")
        return

    print("--- SUNAT Downloader Started ---")
    print(f"Date Range: {start_date} to {end_date}")
    print(f"Status Code: {status}")
    print(f"Output Directory: {output_dir}")

    # Step 1: Authentication and Session Capture
    try:
        print("\nStep 1: Authenticating and capturing session via browser...")
        auth_data = capture_sunat_auth(ruc, user, password)
    except Exception as e:
        print(f"\nAuthentication failed: {e}")
        return

    # Step 2: Download Orchestration
    try:
        print("\nStep 2: Starting massive downloads...")
        download_all(
            auth_data=auth_data,
            start_date=start_date,
            end_date=end_date,
            status_code=status,
            download_dir=output_dir,
            start_page=start_page
        )
        print("\n--- Download process finished successfully ---")
        
    except Exception as e:
        print(f"\nDownload process encountered a critical error: {e}")


if __name__ == "__main__":
    main()
