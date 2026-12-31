# Zameen.com – Automated Real Estate Data Extraction

A Python-based real estate data extraction pipeline designed to collect, clean, validate and export residential rental property listings from Islamabad, Pakistan.

The project demonstrates REST API integration, NDJSON requests, automated pagination, data cleaning, duplicate removal and structured CSV and Excel exports.

[![Offline tests](https://github.com/talha-the-dev1169/zameen-real-estate-scraper/actions/workflows/tests.yml/badge.svg)](https://github.com/talha-the-dev1169/zameen-real-estate-scraper/actions/workflows/tests.yml)
![Python](https://img.shields.io/badge/Python-3.12%20%7C%203.13-3776AB?logo=python&logoColor=white)
![Pandas](https://img.shields.io/badge/Pandas-Data%20Processing-150458?logo=pandas)
![Export](https://img.shields.io/badge/Export-CSV%20%7C%20Excel-217346)
![Records](https://img.shields.io/badge/Verified%20Run-12%2C247%20Records-success)

## Key Features

- Automated API-based property extraction
- Offset and cursor-based pagination
- Extraction beyond 10,000 results
- Duplicate detection and removal
- Automatic retries and timeout handling
- Data cleaning and validation
- Interactive and command-line execution
- CSV and formatted Excel exports
- Clickable property hyperlinks
- Automated unit testing
- Partial extraction reporting

## Sample Datasets

Download the synthetic sample datasets containing 50 records and 18 columns.

- [CSV Dataset](samples/sample_rentals.csv)
- [Excel Dataset](samples/sample_rentals.xlsx)

Sample records are synthetic and provided for demonstration purposes.

## Excel Output Preview

![Excel Output](docs/screenshots/06-excel-output.png)

## Verified Extraction Results

Results from a recorded live extraction.

| Metric | Result |
|---|---:|
| Total API listings | 12,247 |
| Successfully extracted | 12,247 |
| Pages processed | 490 |
| Duplicate records | 0 |
| Rejected records | 0 |
| Automated tests passed | 17/17 |
| CSV and Excel consistency | Passed |
| Excel hyperlink validation | Passed |

Listing availability changes continuously. Results may vary between executions.

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Core programming language |
| Requests | HTTP requests and API integration |
| Pandas | Data processing |
| OpenPyXL | Excel generation |
| BeautifulSoup | Optional property detail parsing |
| JSON / NDJSON | API communication |
| Unittest | Automated testing |
| GitHub Actions | Continuous integration |

## System Architecture

![System Architecture](docs/system.png)

## Installation

Clone the repository and navigate to the project directory.

```powershell
cd zameen-real-estate-scraper
```

Create a virtual environment.

```powershell
python -m venv .venv
```

Activate the virtual environment.

```powershell
.\.venv\Scripts\Activate.ps1
```

Install dependencies.

```powershell
python -m pip install -r requirements.txt
```

## Usage

### Extract a limited number of pages

```powershell
python scraper.py --pages 5 --output output/test
```

### Extract all available listings

```powershell
python scraper.py --pages all --batch 20 --output output/full
```

### Interactive mode

```powershell
python scraper.py
```

### Attempt property description enrichment

```powershell
python scraper.py --pages 1 --details --output output/details
```

## Command-Line Arguments

| Argument | Description |
|---|---|
| --pages | Positive page count or all |
| --batch | Pages per multi-search request, from 1 to 20 |
| --output | Output directory |
| --details | Attempt accessible property detail pages |
| --html-dir | Read locally saved property HTML files |

## Extracted Data Fields

The exported datasets contain 18 columns.

| Field | Description |
|---|---|
| Property ID | Unique property identifier |
| Property Title | Listing title |
| Rental Price (PKR) | Numeric rental price |
| Purpose | Rental listing purpose |
| Location | Property location |
| Bedrooms | Number of bedrooms |
| Bathrooms | Number of bathrooms |
| Property Area (sq ft) | Standardised property area |
| Property Type | Residential property category |
| Description | Available property description |
| Agency Name | Real estate agency |
| Posted Date | Listing publication timestamp |
| Property URL | Direct listing URL |
| URL Source | Origin of the property URL |
| Detail Status | Property detail retrieval status |
| Description Source | Origin of the description |
| Rent Frequency | Rental payment frequency if available |
| Area Review | Unusual property area indicator |

## Automated Testing

Run all automated tests.

```powershell
python -m unittest -v -b
```

![Automated Tests](docs/screenshots/01-automated-tests.png)

## Pagination Testing

The scraper supports configurable page limits and automated pagination across available results.

![Pagination Test](docs/screenshots/02-pagination-test.png)

## Live Extraction Progress

![Live Extraction](docs/screenshots/03-live-extraction.png)

## Successful Extraction

![Extraction Complete](docs/screenshots/04-extraction-complete.png)

## Data Validation

Validate the generated CSV and Excel datasets.

```powershell
python verify.py output/full/islamabad_rentals.csv
```

Validation includes:

- Unique property identifiers
- Duplicate detection
- CSV and Excel consistency
- Newest-first sorting
- Property URL structure
- Excel hyperlink consistency
- Missing agency reporting
- Unusual property area reporting

![Data Validation](docs/screenshots/05-data-validation.png)

## Manual Property Verification

Example comparison between a website listing and its corresponding extracted Excel record.

![Property Verification](docs/screenshots/07-property-verification.png)

## Generate Sample Datasets

```powershell
python scripts/generate_samples.py
```

The sample generator creates reproducible synthetic CSV and Excel datasets for portfolio demonstration.

## Project Structure

```text
zameen-real-estate-scraper/
├── .github/
│   └── workflows/
│       └── tests.yml
├── docs/
│   ├── screenshots/
│   ├── system.png
│   └── system.dot
├── samples/
│   ├── sample_rentals.csv
│   └── sample_rentals.xlsx
├── scripts/
│   └── generate_samples.py
├── .gitignore
├── README.md
├── requirements.txt
├── scraper.py
├── details.py
├── verify.py
├── test_scraper.py
└── test_details.py
```

## Error Handling

The scraper includes handling for:

- Network connection failures
- Request timeouts
- Temporary HTTP errors
- Unexpected API responses
- Invalid property records
- Duplicate listings
- Repeated pagination results
- Incomplete extraction

Partial datasets are saved with a _partial suffix when usable records are available.

## Known Limitations

- Search API descriptions may contain excerpts.
- Full property descriptions depend on accessible property detail pages.
- Some listings may have missing agency information.
- Listing availability and prices may change during extraction.
- The underlying API may change over time.
- Automated URL validation does not guarantee continued website availability.

## Responsible Use

This project is intended for educational and portfolio demonstration purposes.

Users should respect website terms, applicable permissions, rate limits and access restrictions.

## Disclaimer

This is an independent project and is not affiliated with or endorsed by Zameen.com.

---

## Author

**Muhammad Talha**

Python Developer | Web Scraping & Data Extraction Specialist

Specialising in web scraping, API integration, browser automation,
data cleaning and structured data extraction solutions.

- **GitHub:** [@talha-the-dev1169](https://github.com/talha-the-dev1169)