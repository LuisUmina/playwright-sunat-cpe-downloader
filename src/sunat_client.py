import requests
import math
import urllib3
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from src.config import BASE_URL, NUM_REG_PAG, VERIFY_SSL

if not VERIFY_SSL:
    urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

class SessionExpiredError(Exception):
    """Raised when SUNAT API returns a 401 Unauthorized status."""
    pass

def handle_response(response: requests.Response):
    """
    Checks the HTTP response. Raises a specific error if 401, 
    otherwise falls back to requests' raise_for_status().
    """
    if response.status_code == 401:
        raise SessionExpiredError("Session expired (401 Unauthorized).")
    response.raise_for_status()


def create_session() -> requests.Session:
    """
    Creates a requests session configured with automatic retry logic 
    to handle intermittent network failures or SUNAT server overload.
    """

    session = requests.Session()
    
    retry_strategy = Retry(
        total=3,
        connect=3,
        read=3,
        backoff_factor=2,
        status_forcelist=[429, 500, 502, 503, 504],
        allowed_methods=["GET"],
    )
    
    adapter = HTTPAdapter(max_retries=retry_strategy)
    session.mount("https://", adapter)
    session.mount("http://", adapter)
    
    return session

def build_headers(auth_header: str, cookie_header: str) -> dict:
    """
    Builds the necessary headers for making authorized SUNAT API requests.
    """

    return {
        "Authorization": auth_header,
        "Cookie": cookie_header,
        "Accept": "application/json, text/plain, */*",
        "Origin": "https://e-factura.sunat.gob.pe",
        "Referer": "https://e-factura.sunat.gob.pe/",
        "User-Agent": "Mozilla/5.0",
        "Connection": "close",
    }

def get_total_pages(session: requests.Session, headers: dict, start_date: str, end_date: str, status_code: str, base_url: str = BASE_URL) -> int:
    """
    Queries the API to calculate the total number of pages available for the given criteria.
    """

    base_url = base_url or BASE_URL
    params = {
        "indFechaFiltro": "FE",
        "codCpe": "00",
        "fecInicio": start_date,
        "fecFin": end_date,
        "numPag": "1",
        "numRegPag": NUM_REG_PAG,
        "codEstado": status_code,
        "codTipoTransaccion": "",
        "codMoneda": "",
        "numSerie": "",
        "numCpe": "",
        "numRuc": "",
        "codTipoDocAdqui": "6",
        "numDocAdqui": "",
        "indContribuyente": "V",
        "vars": "",
    }

    url = f"{base_url}/comprobantes"
    print("Detecting total number of pages...")

    response = session.get(
        url,
        headers=headers,
        params=params,
        timeout=120,
        verify=VERIFY_SSL,
    )

    handle_response(response)
    data = response.json()

    total_records = int(data.get("cntTotalReg", 0))
    records_per_page = int(NUM_REG_PAG)
    
    # Calculate total pages using ceiling division
    total_pages = math.ceil(total_records / records_per_page)

    print(f"Total records found: {total_records}")
    print(f"Records per page: {records_per_page}")
    print(f"Total pages calculated: {total_pages}")

    return total_pages

def get_page_comprobantes(session: requests.Session, headers: dict, page_num: int, start_date: str, end_date: str, status_code: str, base_url: str = BASE_URL) -> list:
    """
    Queries the API and returns the list of comprobantes (receipts) for a specific page.
    """
    base_url = base_url or BASE_URL
    params = {
        "indFechaFiltro": "FE",
        "codCpe": "00",
        "fecInicio": start_date,
        "fecFin": end_date,
        "numPag": str(page_num),
        "numRegPag": NUM_REG_PAG,
        "codEstado": status_code,
        "codTipoDocAdqui": "6",
        "indContribuyente": "V",
    }
    
    url = f"{base_url}/comprobantes"
    response = session.get(url, headers=headers, params=params, timeout=120, verify=VERIFY_SSL)
    handle_response(response)
    
    data = response.json()
    return data.get("comprobantes", [])

def download_xml(session: requests.Session, headers: dict, xml_id: str, base_url: str = BASE_URL) -> bytes:
    """
    Downloads the XML ZIP binary content for a given XML identifier.
    """
    
    base_url = base_url or BASE_URL
    url_xml = f"{base_url}/consultaxml/{xml_id}"
    response = session.get(url_xml, headers=headers, timeout=120, verify=VERIFY_SSL)
    handle_response(response)
    
    return response.content
