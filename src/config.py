import os
from dotenv import load_dotenv

# Load environment variables from the .env file
load_dotenv()

# SUNAT API Configuration
LOGIN_URL = os.getenv("SUNAT_LOGIN_URL", "https://e-menu.sunat.gob.pe/cl-ti-itmenu/MenuInternet.htm")
BASE_URL = os.getenv("SUNAT_BASE_URL", "https://api-cpe.sunat.gob.pe/v1/contribuyente/controlcpe")

# Application Default Constants
NUM_REG_PAG = "100"  # Number of records per page
VERIFY_SSL = True    # SSL Verification for HTTP requests
MAX_HILOS = int(os.getenv("SUNAT_MAX_HILOS", "5"))   # Maximum number of concurrent threads

def get_credentials() -> tuple:
    """
    Retrieves the SUNAT credentials from environment variables.
    """
    
    ruc = os.getenv("SUNAT_RUC", "")
    user = os.getenv("SUNAT_USER", "")
    password = os.getenv("SUNAT_PASSWORD", "")
    
    return ruc, user, password

def get_execution_params() -> tuple:
    """
    Retrieves the default execution parameters from environment variables.
    """
    start_date = os.getenv("SUNAT_START_DATE", "")
    end_date = os.getenv("SUNAT_END_DATE", "")
    status = os.getenv("SUNAT_STATUS", "04")
    output_dir = os.getenv("SUNAT_OUTPUT_DIR", "downloads_sunat")
    start_page = int(os.getenv("SUNAT_START_PAGE", "1"))
    
    return start_date, end_date, status, output_dir, start_page
