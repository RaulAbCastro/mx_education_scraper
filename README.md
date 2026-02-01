# SEP Cédula Profesional Scraper

A Python web scraper for the Mexican Professional License Registry (Registro Nacional de Profesionistas).

**Target website:** https://cedulaprofesional.sep.gob.mx/

## Overview

This scraper automates searching for professional licenses (cédulas profesionales) issued by Mexico's Secretaría de Educación Pública (SEP). It fills in the search form, waits for results, captures screenshots, and extracts data into structured Python dictionaries.

## Requirements

- Python 3.8+
- Google Chrome or Chromium browser
- ChromeDriver (automatically managed by Selenium 4.x)

### Dependencies

```bash
pip install selenium
```

## Usage

### Basic Usage

```python
from cedula_scraper import search_cedula

results = search_cedula(
    nombre="ANDRES MANUEL",        # First name(s) - REQUIRED
    primer_apellido="LOPEZ",       # Father's surname - REQUIRED
    segundo_apellido="OBRADOR",    # Mother's surname - optional
    curp=None                      # CURP identifier - optional
)

if results['success']:
    print(f"Found {results['total_results']} result(s)")
    for record in results['results']:
        print(f"  Cédula: {record['num_cedula']}")
        print(f"  Profesión: {record['profesion']}")
```

### Advanced Usage

```python
from cedula_scraper import CedulaScraper

# Create scraper with custom settings
scraper = CedulaScraper(
    headless=False,                    # Show browser window
    screenshot_dir="./my_screenshots"  # Custom screenshot directory
)

# Perform search
results = scraper.search(
    nombre="CLAUDIA",
    primer_apellido="SHEINBAUM",
    segundo_apellido="PARDO",
    take_screenshots=True,
    timeout=180  # Wait up to 3 minutes for slow queries
)
```

## Parameters

### Search Parameters

| Parameter | Required | Description |
|-----------|----------|-------------|
| `nombre` | Yes | First name(s). Can include multiple names, e.g., "ANDRES MANUEL" |
| `primer_apellido` | Yes | Father's surname (first lastname) |
| `segundo_apellido` | No | Mother's surname (second lastname) |
| `curp` | No | CURP (Clave Única de Registro de Población) |

### Configuration Options

| Option | Default | Description |
|--------|---------|-------------|
| `headless` | `True` | Run browser without GUI |
| `screenshot_dir` | Current directory | Where to save screenshots |
| `take_screenshots` | `True` | Capture screenshots during scraping |
| `timeout` | `120` | Max seconds to wait for results |

## Return Value

The `search()` function returns a dictionary with:

```python
{
    'success': bool,          # True if search completed (even with 0 results)
    'results': [              # List of license records
        {
            'num_cedula': str,        # License number
            'nombre': str,            # First name(s)
            'primer_apellido': str,   # Father's surname
            'segundo_apellido': str,  # Mother's surname
            'genero': str,            # Gender (MASCULINO/FEMENINO)
            'institucion': str,       # Educational institution
            'profesion': str,         # Profession/Degree title
            'entidad_federativa': str,# State where institution is located
            'anio_registro': str,     # Year of registration
            'constancia': str         # Certificate info (usually empty)
        },
        ...
    ],
    'total_results': int,     # Number of records found
    'screenshots': [str],     # List of screenshot file paths
    'search_params': dict,    # The search parameters used
    'error': str or None      # Error message if any
}
```

## Examples

### Search by full name

```python
results = search_cedula(
    nombre="MARIA ELENA",
    primer_apellido="GARCIA",
    segundo_apellido="MARTINEZ"
)
```

### Search with CURP

```python
results = search_cedula(
    nombre="JUAN",
    primer_apellido="PEREZ",
    curp="PEGJ800101HDFRNN09"
)
```

### Handle results

```python
results = search_cedula(nombre="CARLOS", primer_apellido="SLIM")

if results['success']:
    if results['total_results'] == 0:
        print("No professional licenses found")
    else:
        for r in results['results']:
            print(f"{r['nombre']} {r['primer_apellido']} {r['segundo_apellido']}")
            print(f"  Cédula: {r['num_cedula']}")
            print(f"  Título: {r['profesion']}")
            print(f"  Institución: {r['institucion']}")
            print(f"  Año: {r['anio_registro']}")
            print()
else:
    print(f"Search failed: {results['error']}")
```

## Notes

- **Case insensitive:** Names are automatically converted to uppercase
- **Accents:** The website handles accented characters (e.g., LÓPEZ, GARCÍA)
- **Timeouts:** Common names may take longer due to large result sets
- **Rate limiting:** Be respectful of the server; add delays between searches
- **SSL:** The scraper ignores SSL certificate errors (government site has certificate issues)

## Troubleshooting

### Search times out

- Try adding `segundo_apellido` to narrow results
- Increase `timeout` parameter
- Very common name combinations (JUAN GARCIA) may return thousands of results

### No results found

- Verify spelling of names
- Try without `segundo_apellido`
- Names must match exactly as registered

### ChromeDriver issues

Selenium 4.x should auto-manage ChromeDriver. If issues persist:

```bash
pip install webdriver-manager
```

Then modify the scraper to use:

```python
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.chrome.service import Service

service = Service(ChromeDriverManager().install())
driver = webdriver.Chrome(service=service, options=options)
```

## License

MIT License - Use responsibly and respect the website's terms of service.

## Disclaimer

This tool is for educational and research purposes. The data retrieved belongs to the Mexican government (SEP). Users are responsible for complying with applicable laws and the website's terms of use.
