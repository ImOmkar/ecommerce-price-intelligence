# E-Commerce Price Intelligence

A full-stack smartphone price comparison platform built with Python, Flask, React, and PostgreSQL. It collects product listings from multiple Indian retailers, matches equivalent smartphone variants, and presents prices in a consolidated comparison.

## Features

- Search smartphones by model, storage, colour, and budget.
- Fetch live product listings from multiple retailer websites.
- Compare prices across different retailers.
- Normalize product names and identify matching variants.
- Display selling price, MRP, discounts, and product availability when available.
- Store product listings and price records for historical tracking.
- View product details, retailer offers, and price history.
- Calculate estimated EMI using configurable interest rates and repayment tenures.
- Support optional down payment in EMI calculations.
- Run optional manual or scheduled background scraping.
- Handle individual retailer failures without blocking successful results from other sources.

## Technology Stack

**Backend**
- Python
- Flask
- Flask-SQLAlchemy
- Flask-Migrate
- PostgreSQL
- Requests
- BeautifulSoup
- APScheduler
- Pytest

**Frontend**
- React
- Vite
- Tailwind CSS
- Axios
- Recharts
- Lucide React

## Retailer Integrations

The current scraper registry includes:

| Retailer | Integration |
|---|---|
| Vijay Sales | Implemented |
| Reliance Digital | Implemented |
| Poorvika | Implemented |
| SS Mobile | Implemented |

Product availability and search coverage depend on the data exposed by each retailer website. A retailer may occasionally return no results or fail to respond.

The application does not attempt to bypass CAPTCHA, authentication, or other retailer access controls.

## Project Structure

```text
ecommerce-price-intelligence/
|
|-- backend/
|   |-- app/
|   |   |-- jobs/
|   |   |-- models/
|   |   |-- repositories/
|   |   |-- routes/
|   |   |-- scrapers/
|   |   |-- services/
|   |   |-- utils/
|   |   |-- __init__.py
|   |   |-- config.py
|   |
|   |-- migrations/
|   |-- tests/
|   |-- .env.example
|   |-- requirements.txt
|   |-- run.py
|   |-- run_refresh.py
|   |-- run_scheduler.py
|
|-- frontend/
|   |-- public/
|   |-- src/
|   |-- package.json
|   |-- vite.config.js
|
|-- README.md
```

## Prerequisites

- Python 3.10 or later
- Node.js and npm
- PostgreSQL
- Git

## Backend Setup

Open a terminal in the project root:

```powershell
cd backend
```

Create and activate a virtual environment:

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

Install the dependencies:

```powershell
pip install -r requirements.txt
```

### Environment Configuration

Create a local environment file:

```powershell
Copy-Item .env.example .env
```

Configure the database credentials and application settings in `backend/.env`.

Example:

```env
SECRET_KEY=replace-with-a-secure-secret

DATABASE_URL=postgresql+psycopg://postgres:password@localhost:5432/ecommerce_price_intelligence

FRONTEND_URL=http://localhost:5173

EMI_DEFAULT_ANNUAL_INTEREST_RATE=15
EMI_DEFAULT_TENURES=3,6,9,12,18,24

SCHEDULER_ENABLED=false
SCHEDULER_TIMEZONE=Asia/Kolkata
SCRAPE_REFRESH_INTERVAL_HOURS=6
SCRAPE_SEARCH_QUERIES=OPPO Reno16c,Vivo T5x,Samsung Galaxy S series
```

Create the PostgreSQL database before starting the application.

### Database Migrations

From the backend directory:

```powershell
flask --app run db upgrade
```

This applies the existing database migrations.

### Start the Backend

```powershell
python run.py
```

The backend runs at:

```text
http://127.0.0.1:5000
```

Health check:

```text
http://127.0.0.1:5000/health
```

## Frontend Setup

Open another terminal from the project root:

```powershell
cd frontend
```

Install dependencies:

```powershell
npm install
```

Start the development server:

```powershell
npm run dev
```

The frontend is available at:

```text
http://localhost:5173
```

The Vite development server proxies `/api` and `/health` requests to the Flask backend.

### Production Build

```powershell
npm run build
```

The generated production files are placed in `frontend/dist`.

## Search Workflow

1. The user enters a smartphone model and optional filters.
2. The backend validates the search request.
3. Registered retailer scrapers fetch matching product listings concurrently.
4. Product information is normalized to identify equivalent models and variants.
5. Results from successful retailers are consolidated.
6. Collected product and price information is persisted for future reference.
7. Estimated EMI options are calculated using the configured assumptions.

Individual retailer failures are handled separately, allowing successful retailer results to be returned even when another source is unavailable.

## Background Scraping

Live retailer searches are performed when a user submits a search request.

In addition, the application supports optional background refreshes using configured search queries.

### Manual Refresh

From the backend directory:

```powershell
python run_refresh.py
```

This executes the configured searches and persists the collected results.

### Scheduled Refresh

The scheduler is disabled by default.

To enable it, update the backend `.env`:

```env
SCHEDULER_ENABLED=true
```

Start the scheduler:

```powershell
python run_scheduler.py
```

The default refresh interval is six hours. The interval, timezone, and search queries can be configured through environment variables.

## EMI Calculation

The application provides estimated EMI calculations based on:

- Product selling price
- Optional down payment
- Configured annual interest rate
- Selected repayment tenure

The financed principal is calculated as:

```text
Financed Principal = Selling Price - Down Payment
```

Default configuration:

```env
EMI_DEFAULT_ANNUAL_INTEREST_RATE=15
EMI_DEFAULT_TENURES=3,6,9,12,18,24
```

These calculations are estimates and should not be interpreted as confirmed bank or credit-card offers.

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/health` | Backend and database health check |
| POST | `/api/search` | Search and compare retailer listings |
| GET | `/api/product/<product_id>` | Retrieve product details and listings |
| GET | `/api/offers/<product_id>` | Retrieve available product offers |
| GET | `/api/price-history/<product_id>` | Retrieve historical price records |

### Search Request Example

`POST /api/search`

```json
{
  "model": "Vivo T5x",
  "storage_gb": 128,
  "colour": "Flame Red",
  "budget": 40000,
  "down_payment": 10000
}
```

The model is required. Storage, colour, budget, and down payment are optional filters or calculation inputs.

## Testing

Run backend tests from the backend directory:

```powershell
pytest -q
```

Build the frontend from the frontend directory:

```powershell
npm run build
```

## Implementation Notes

- Live searches use the registered retailer scrapers rather than relying exclusively on previously stored product records.
- Product and price information is persisted to support product details and historical price tracking.
- Product matching uses normalized product and variant information.
- Retailer coverage and availability depend on the data accessible from each website.
- Actual bank/card discounts, exchange promotions, and product-specific EMI offers depend on information exposed by the retailer integrations.
- Estimated EMI is separate from confirmed retailer financing offers.
- Partial results are returned when at least one retailer successfully provides matching products.

## Responsible Scraping

The application uses publicly accessible retailer pages and structured page data where available. Requests should use appropriate timeouts and reasonable request rates while respecting retailer terms, robots policies, and access restrictions.
