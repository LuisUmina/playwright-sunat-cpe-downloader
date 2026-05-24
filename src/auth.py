from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeoutError, Page
from src.config import LOGIN_URL

def create_browser(playwright):
    """
    Initializes and returns the Playwright browser and context.
    """
    browser = playwright.chromium.launch(
        channel="chrome",
        headless=False,
        args=["--start-maximized"]
    )
    context = browser.new_context(no_viewport=True)
    page = context.new_page()
    
    # Timeout settings
    page.set_default_timeout(60000) # 60 seconds
    
    return browser, context, page

def login(page: Page, ruc: str, user: str, password: str, login_url: str = LOGIN_URL):
    """
    Navigates to the SUNAT portal and performs the login.
    """

    print("Navigating to SUNAT portal...")
    page.goto(login_url)

    # Input: RUC
    page.locator("xpath=/html/body/div[2]/div/div/div/div[2]/div/form/div[3]/input").fill(ruc)

    # Input: USER
    page.locator("xpath=/html/body/div[2]/div/div/div/div[2]/div/form/div[4]/input").fill(user)

    # Input: PASSWORD
    page.locator("xpath=/html/body/div[2]/div/div/div/div[2]/div/form/div[5]/input").fill(password)

    # Button
    page.locator("xpath=/html/body/div[2]/div/div/div/div[2]/div/form/div[10]/button").click()
    

def navigate_to_section(page: Page):
    """
    Navigates through the SUNAT menus to reach the 'Gestión General' section.
    """
    
    # 1. Click on Personas
    page.locator("xpath=/html/body/div[5]/div[2]/div[1]/div/div[1]").click()

    # 2. Click on Plataforma de Confirmacion del RHE y de la FE - Level 1
    page.locator("xpath=/html/body/div[5]/div[2]/div[2]/div/div[2]/div/div/ul/li[contains(normalize-space(.), 'Plataforma de Confirmación del RHE y de la FE')]").first.click()

    # 3. Click on Plataforma - Level 2
    page.locator("xpath=/html/body/div[5]/div[2]/div[2]/div/div[2]/div/div/ul/li[contains(normalize-space(.), 'Plataforma de Confirmación del RHE y de la FE')]/li[contains(normalize-space(.), 'Plataforma de Confirmación del RHE y de la FE')]").click()

    # 4. Click on Gestion Factoring - Level 3
    page.locator("xpath=/html/body/div[5]/div[2]/div[2]/div/div[2]/div/div/ul/li/li/li[contains(normalize-space(.), 'Gestión Factoring')]").click()

    # 5. Click on Gestion General - Level 4
    page.locator("xpath=/html/body/div[5]/div[2]/div[2]/div/div[2]/div/div/ul/li/li/li/li[contains(normalize-space(.), 'Gestión General')]").click()

    # 6. Wait for page title
    page.locator("xpath=/html/body/div[4]/div/div[1]/ul/li[1]").wait_for(state="visible", timeout=60000)


def wait_for_spinner(page: Page):
    """
    Switches to the iframe and waits for the spinner.
    """

    xpath_iframe = "/html/body/div[4]/div/div[2]/iframe"
    iframe_element = page.locator(f"xpath={xpath_iframe}").element_handle()
    frame = iframe_element.content_frame()

    if frame is None:
        raise Exception("Error switching to the required iframe.")

    xpath_spinner = "/html/body/control-cpe-root/control-cpe-tablero-general/ngx-spinner/div/div[2]/p"
    try:
        frame.locator(f"xpath={xpath_spinner}").wait_for(state="visible", timeout=60000)
        print("Spinner visible, waiting ...")
        frame.locator(f"xpath={xpath_spinner}").wait_for(state="hidden", timeout=240000)
        print("Spinner hidden.")

    except PlaywrightTimeoutError:
        print("Spinner timeout reached (timeout=240000), proceeding anyway...")
        pass

def capture_sunat_auth(ruc: str, user: str, password: str, login_url: str = LOGIN_URL) -> dict:
    """
    Main orchestrator function. Sets up the browser, injects the interceptor,
    navigates the UI, and returns the captured authentication tokens.
    """

    captured_auth = {"value": None}
    
    with sync_playwright() as p:
        browser, context, page = create_browser(p)

        def capture_auth_listener(request):
            """Event listener to capture the Authorization header."""

            auth = request.headers.get("authorization")
            if auth and "api-cpe.sunat.gob.pe" in request.url:
                captured_auth["value"] = auth

        # Attach the request interceptor
        page.on("request", capture_auth_listener)

        try:
            # 1. Login
            login(page, ruc, user, password, login_url)
            
            # 2. Navigate Menus
            navigate_to_section(page)
            
            # 3. Wait for data to trigger the interceptor
            wait_for_spinner(page)

            # 4. Extract Cookies and Auth Header
            cookies = context.cookies()
            cookie_header = "; ".join([f"{c['name']}={c['value']}" for c in cookies])
            auth_header = captured_auth["value"]

            if not auth_header:
                raise Exception("Could not capture Authorization header. The network request was not intercepted.")

            print("Session successfully captured.")
            
            return {
                "auth_header": auth_header,
                "cookie_header": cookie_header
            }

        finally:
            # Close browser safely
            context.close()
            browser.close()
