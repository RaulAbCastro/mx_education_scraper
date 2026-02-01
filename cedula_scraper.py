"""
SEP Cédula Profesional Scraper

A web scraper for the Mexican professional license registry.
https://cedulaprofesional.sep.gob.mx/

Usage:
    from cedula_scraper import search_cedula

    results = search_cedula(
        nombre="ANDRES MANUEL",
        primer_apellido="LOPEZ",
        segundo_apellido="OBRADOR"  # optional
    )
"""

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException
import time
import os
from datetime import datetime
from typing import Optional, List, Dict, Any


class CedulaScraper:
    """Scraper for the SEP Cédula Profesional website."""

    URL = "https://cedulaprofesional.sep.gob.mx/"

    # Table columns as they appear in the results
    COLUMNS = [
        "num_cedula",
        "nombre",
        "primer_apellido",
        "segundo_apellido",
        "genero",
        "institucion",
        "profesion",
        "entidad_federativa",
        "anio_registro",
        "constancia"
    ]

    def __init__(self, headless: bool = True, screenshot_dir: Optional[str] = None):
        """
        Initialize the scraper.

        Args:
            headless: Run browser in headless mode (default True)
            screenshot_dir: Directory to save screenshots (default: current directory)
        """
        self.headless = headless
        self.screenshot_dir = screenshot_dir or os.getcwd()
        self.driver = None
        self.wait = None

    def _setup_driver(self):
        """Set up the Chrome/Chromium driver."""
        options = Options()
        options.add_argument('--ignore-certificate-errors')
        options.add_argument('--ignore-ssl-errors')
        if self.headless:
            options.add_argument('--headless=new')
        options.add_argument('--no-sandbox')
        options.add_argument('--disable-dev-shm-usage')
        options.add_argument('--window-size=1920,1080')
        options.add_argument('--user-agent=Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36')

        self.driver = webdriver.Chrome(options=options)
        self.wait = WebDriverWait(self.driver, 15)

    def _close_modal(self):
        """Close the initial modal popup if present."""
        try:
            close_btn = self.wait.until(
                EC.element_to_be_clickable((By.CSS_SELECTOR, "button.custom-close"))
            )
            close_btn.click()
            time.sleep(1)
            return True
        except TimeoutException:
            return False

    def _fill_form(self, nombre: str, primer_apellido: str,
                   segundo_apellido: Optional[str] = None,
                   curp: Optional[str] = None):
        """Fill in the search form."""
        # Fill nombre (required)
        nombre_input = self.wait.until(
            EC.presence_of_element_located((By.ID, "nombre"))
        )
        nombre_input.clear()
        nombre_input.send_keys(nombre.upper())

        # Fill primer apellido (required)
        primer_input = self.driver.find_element(By.ID, "primerApellido")
        primer_input.clear()
        primer_input.send_keys(primer_apellido.upper())

        # Fill segundo apellido (optional)
        if segundo_apellido:
            segundo_input = self.driver.find_element(By.ID, "segundoApellido")
            segundo_input.clear()
            segundo_input.send_keys(segundo_apellido.upper())

        # Fill CURP (optional)
        if curp:
            curp_input = self.driver.find_element(By.ID, "curp")
            curp_input.clear()
            curp_input.send_keys(curp.upper())

    def _click_search(self):
        """Click the search button."""
        search_btn = self.wait.until(
            EC.element_to_be_clickable((By.CSS_SELECTOR, "button.btn-primary"))
        )
        search_btn.click()

    def _wait_for_results(self, timeout: int = 120) -> str:
        """
        Wait for search results to load.

        Returns:
            'results': Results found
            'no_results': No results message displayed
            'timeout': Timed out waiting
        """
        start_time = time.time()

        while time.time() - start_time < timeout:
            body_text = self.driver.execute_script("return document.body.innerText")
            page_source = self.driver.page_source

            # Check for no results message
            if "No se encontró información" in body_text:
                return "no_results"

            # Check for results table - multiple detection methods
            # Method 1: Look for "Resultados de la Búsqueda" header
            if "Resultados de la" in body_text or "Resultados de la Búsqueda" in page_source:
                time.sleep(2)  # Wait for table to fully render
                return "results"

            # Method 2: Look for table with data rows containing cedula numbers
            if '<td>' in page_source:
                try:
                    tables = self.driver.find_elements(By.TAG_NAME, "table")
                    for table in tables:
                        rows = table.find_elements(By.CSS_SELECTOR, "tbody tr")
                        if rows and len(rows) > 0:
                            # Check if first row has actual data
                            first_row = rows[0]
                            cells = first_row.find_elements(By.TAG_NAME, "td")
                            if cells and len(cells) >= 5:
                                time.sleep(1)
                                return "results"
                except:
                    pass

            time.sleep(1)

        return "timeout"

    def _extract_table_data(self) -> List[Dict[str, Any]]:
        """Extract data from the results table."""
        results = []

        try:
            # Find the results table
            table = self.driver.find_element(By.CSS_SELECTOR, "table")
            rows = table.find_elements(By.CSS_SELECTOR, "tbody tr")

            for row in rows:
                cells = row.find_elements(By.TAG_NAME, "td")
                if len(cells) >= len(self.COLUMNS) - 1:  # -1 because constancia might be empty
                    record = {}
                    for i, col in enumerate(self.COLUMNS):
                        if i < len(cells):
                            record[col] = cells[i].text.strip()
                        else:
                            record[col] = ""
                    results.append(record)

        except NoSuchElementException:
            pass

        return results

    def _get_total_pages(self) -> int:
        """Get the total number of pages from pagination."""
        try:
            # Look for pagination
            page_text = self.driver.execute_script("return document.body.innerText")

            # Try to find page numbers in pagination
            pagination = self.driver.find_elements(By.CSS_SELECTOR, ".pagination a, .page-link")
            if pagination:
                # Get the highest page number
                page_nums = []
                for p in pagination:
                    try:
                        num = int(p.text.strip())
                        page_nums.append(num)
                    except ValueError:
                        continue
                if page_nums:
                    return max(page_nums)

            return 1  # Single page
        except Exception:
            return 1

    def _go_to_page(self, page_num: int) -> bool:
        """Navigate to a specific page number."""
        try:
            # Find page link and click
            page_links = self.driver.find_elements(By.CSS_SELECTOR, ".pagination a, .page-link")
            for link in page_links:
                if link.text.strip() == str(page_num):
                    link.click()
                    time.sleep(2)  # Wait for page to load
                    return True

            # Try clicking "next" if available
            next_btn = self.driver.find_elements(By.CSS_SELECTOR, ".pagination .next a, [aria-label='Next']")
            if next_btn:
                next_btn[0].click()
                time.sleep(2)
                return True

            return False
        except Exception:
            return False

    def _take_screenshot(self, name: str) -> str:
        """Take a screenshot and return the filename."""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"{name}_{timestamp}.png"
        filepath = os.path.join(self.screenshot_dir, filename)
        self.driver.save_screenshot(filepath)
        return filepath

    def search(self, nombre: str, primer_apellido: str,
               segundo_apellido: Optional[str] = None,
               curp: Optional[str] = None,
               take_screenshots: bool = True,
               timeout: int = 120) -> Dict[str, Any]:
        """
        Search for professional licenses.

        Args:
            nombre: First name(s) - e.g., "ANDRES MANUEL" (required)
            primer_apellido: Father's surname / first lastname (required)
            segundo_apellido: Mother's surname / second lastname (optional)
            curp: CURP identifier (optional)
            take_screenshots: Whether to capture screenshots (default True)
            timeout: Maximum wait time for results in seconds (default 120)

        Returns:
            Dictionary with:
                - 'success': bool indicating if search completed
                - 'results': List of dictionaries with license data
                - 'total_results': Total number of results found
                - 'screenshots': List of screenshot file paths
                - 'search_params': The search parameters used
                - 'error': Error message if any
        """
        response = {
            'success': False,
            'results': [],
            'total_results': 0,
            'screenshots': [],
            'search_params': {
                'nombre': nombre.upper(),
                'primer_apellido': primer_apellido.upper(),
                'segundo_apellido': segundo_apellido.upper() if segundo_apellido else None,
                'curp': curp.upper() if curp else None
            },
            'error': None
        }

        try:
            # Setup driver
            self._setup_driver()

            # Navigate to the page
            self.driver.get(self.URL)
            time.sleep(3)

            # Close modal
            self._close_modal()
            time.sleep(1)

            # Fill the form
            self._fill_form(nombre, primer_apellido, segundo_apellido, curp)

            if take_screenshots:
                response['screenshots'].append(
                    self._take_screenshot("01_form_filled")
                )

            # Click search
            self._click_search()

            # Wait for results
            result_status = self._wait_for_results(timeout)

            if result_status == "no_results":
                response['success'] = True
                response['results'] = []
                response['total_results'] = 0
                if take_screenshots:
                    response['screenshots'].append(
                        self._take_screenshot("02_no_results")
                    )
                return response

            if result_status == "timeout":
                response['error'] = f"Timeout waiting for results after {timeout} seconds"
                if take_screenshots:
                    response['screenshots'].append(
                        self._take_screenshot("error_timeout")
                    )
                return response

            # Results found - extract data
            if take_screenshots:
                response['screenshots'].append(
                    self._take_screenshot("02_results_page1")
                )

            # Extract first page
            all_results = self._extract_table_data()

            # Check for pagination and extract all pages
            total_pages = self._get_total_pages()
            current_page = 1

            while current_page < total_pages:
                current_page += 1
                if self._go_to_page(current_page):
                    if take_screenshots:
                        response['screenshots'].append(
                            self._take_screenshot(f"03_results_page{current_page}")
                        )
                    page_results = self._extract_table_data()
                    all_results.extend(page_results)
                else:
                    break

            response['success'] = True
            response['results'] = all_results
            response['total_results'] = len(all_results)

        except Exception as e:
            response['error'] = str(e)
            if take_screenshots and self.driver:
                try:
                    response['screenshots'].append(
                        self._take_screenshot("error_exception")
                    )
                except:
                    pass

        finally:
            if self.driver:
                self.driver.quit()
                self.driver = None

        return response


def search_cedula(nombre: str, primer_apellido: str,
                  segundo_apellido: Optional[str] = None,
                  curp: Optional[str] = None,
                  headless: bool = True,
                  screenshot_dir: Optional[str] = None,
                  take_screenshots: bool = True) -> Dict[str, Any]:
    """
    Convenience function to search for professional licenses.

    Args:
        nombre: First name(s) - e.g., "ANDRES MANUEL" (required)
        primer_apellido: Father's surname / first lastname (required)
        segundo_apellido: Mother's surname / second lastname (optional)
        curp: CURP identifier (optional)
        headless: Run browser without GUI (default True)
        screenshot_dir: Directory for screenshots (default: current directory)
        take_screenshots: Whether to capture screenshots (default True)

    Returns:
        Dictionary with search results and metadata

    Example:
        >>> results = search_cedula(
        ...     nombre="ANDRES MANUEL",
        ...     primer_apellido="LOPEZ",
        ...     segundo_apellido="OBRADOR"
        ... )
        >>> if results['success']:
        ...     for record in results['results']:
        ...         print(f"Cédula: {record['num_cedula']}")
        ...         print(f"Profesión: {record['profesion']}")
    """
    scraper = CedulaScraper(headless=headless, screenshot_dir=screenshot_dir)
    return scraper.search(
        nombre=nombre,
        primer_apellido=primer_apellido,
        segundo_apellido=segundo_apellido,
        curp=curp,
        take_screenshots=take_screenshots
    )


# Main entry point for testing
if __name__ == "__main__":
    print("Testing CedulaScraper...")
    print("=" * 60)

    # Test search
    results = search_cedula(
        nombre="ANDRES MANUEL",
        primer_apellido="LOPEZ",
        segundo_apellido="OBRADOR",
        screenshot_dir="./screenshots"
    )

    print(f"\nSuccess: {results['success']}")
    print(f"Total results: {results['total_results']}")
    print(f"Error: {results['error']}")
    print(f"Screenshots: {results['screenshots']}")

    print("\nResults:")
    for i, record in enumerate(results['results'], 1):
        print(f"\n--- Record {i} ---")
        for key, value in record.items():
            print(f"  {key}: {value}")
