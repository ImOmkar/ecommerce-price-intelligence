# E-Commerce Price Intelligence

A full-stack smartphone price comparison platform built with Flask, Python, React, and PostgreSQL. It collects smartphone product and pricing information from multiple Indian retailers, normalizes product variants, stores price history, and compares available deals.

## Features

- Search smartphones by model, storage, colour, and budget.
- Compare product listings across multiple retailers.
- Normalize product names and match equivalent product variants.
- Track selling price, MRP, discount, availability, and source information.
- Store historical price records with scrape timestamps.
- View product details, retailer offers, and price history through API endpoints.
- Compare estimated EMI options using configurable interest rates and tenures.
- Support optional down payment when calculating estimated EMI.
- Run scraping manually or through an optional scheduled background process.
- Handle partial retailer failures without requiring every retailer to succeed.

## Technology Stack

### Backend
- Python
- Flask
- Flask-SQLAlchemy
- Flask-Migrate / Alembic
- PostgreSQL
- BeautifulSoup
- Requests
- APScheduler
- Pytest

### Frontend
- React
- Vite
- Tailwind CSS
- Axios
- Recharts
- Lucide React

## Project Structure

```text
ecommerce-price-intelligence/
│
├── backend/
│   ├── app/
│   │   ├── models/
│   │   ├── repositories/
│   │   ├── routes/
│   │   ├── scrapers/
│   │   ├── services/
│   │   ├── jobs/
│   │   ├── utils/
│   │   └── ...
│   ├── migrations/
│   ├── tests/
│   ├── .env.example
│   ├── requirements.txt
│   ├── run.py
│   ├── run_refresh.py
│   ├── run_scheduler.py
│   └── seed.py
│
├── frontend/
│   ├── src/
│   ├── public/
│   ├── package.json
│   └── vite.config.js
│
└── README.md
```

## Retailer Integrations

The current scraper registry includes:

| Retailer | Integration |
|---|---|
| Vijay Sales | Implemented |
| Reliance Digital | Implemented |
| Poorvika | Implemented |
| Croma | Not currently configured |

Scrapers use retailer product pages and available structured page data. Product availability and coverage may vary depending on retailer website changes and access restrictions.

The application does not attempt to bypass CAPTCHA, authentication, or retailer access controls.

## Prerequisites

- Python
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

Install dependencies:

```powershell
pip install -r requirements.txt
```

### Environment Configuration

Create your local environment file:

```powershell
Copy-Item .env.example .env
```

Update `backend/.env` with your local PostgreSQL credentials and configuration.

Example:

```env
FLASK_ENV=development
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

Create the PostgreSQL database before running migrations.

### Database Migration

From the `backend` directory, with the virtual environment activated:

```powershell
flask --app run db upgrade
```

This applies the existing Alembic database migrations.

### Seed Retailers

```powershell
python seed.py
```

This inserts the configured retailer records if they do not already exist.

### Start the Backend

```powershell
python run.py
```

The Flask API starts at:

```text
http://127.0.0.1:5000
```

## Frontend Setup

Open a separate terminal:

```powershell
cd frontend
```

Install dependencies:

```powershell
npm install
```

Start the Vite development server:

```powershell
npm run dev
```

Frontend:

```text
http://localhost:5173
```

The Vite development server proxies `/api` and `/health` requests to the Flask backend at `http://127.0.0.1:5000`.

### Production Build

```powershell
npm run build
```

The generated production files are placed in the `frontend/dist` directory.

## Background Scraping

Search requests retrieve persisted database records. Scraping is performed separately so retailer network requests do not block normal product searches.

### Manual Refresh

From the backend directory:

```powershell
python run_refresh.py
```

This runs the configured search queries against the registered retailer scrapers and persists the collected data.

The script prints a refresh summary after completion.

### Scheduled Refresh

The scheduler is disabled by default.

To enable it, update the backend `.env`:

```env
SCHEDULER_ENABLED=true
```

Start the scheduler in a separate backend terminal:

```powershell
python run_scheduler.py
```

The default refresh interval is six hours. Search queries, timezone, and refresh interval can be configured through environment variables.

## EMI Calculation

The application distinguishes between:

- **Actual retailer EMI offers:** Calculations based on extracted retailer EMI offer details, when available.
- **Estimated EMI:** Calculations using the configured annual interest rate and tenure assumptions.

Estimated EMI supports an optional down payment. The financed principal is calculated as:

```text
Financed Principal = Selling Price - Down Payment
```

Default assumptions:

```env
EMI_DEFAULT_ANNUAL_INTEREST_RATE=15
EMI_DEFAULT_TENURES=3,6,9,12,18,24
```

Estimated EMI values are indicative and should not be interpreted as confirmed bank or card offers.

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/health` | Backend health check |
| POST | `/api/search` | Search and compare persisted product listings |
| GET | `/api/product/<product_id>` | Retrieve product details |
| GET | `/api/offers/<product_id>` | Retrieve product offers |
| GET | `/api/price-history/<product_id>` | Retrieve historical prices |

### Search Request Example

```json
{
  "model": "Vivo T5x",
  "storage_gb": 128,
  "colour": "Flame Red",
  "budget": 40000,
  "down_payment": 10000
}
```

Optional filters can be omitted when not required.

## Testing

Run backend tests from the `backend` directory:

```powershell
pytest -q
```

Frontend production build:

```powershell
npm run build
```

## Current Implementation Notes

- Product searches use persisted database records rather than triggering live retailer scraping on every request.
- Price records are stored over successive refreshes to support historical price tracking.
- Product matching is based on normalized product and variant information; retailer listings remain separate.
- Retailer availability and scraped coverage depend on the data exposed by each retailer.
- Bank/card discounts, exchange promotions, and product-specific EMI offers are not currently extracted by the active scraper adapters. The offer model and persistence layer provide the underlying structure for future integration.
- Estimated EMI is separate from actual retailer EMI offers.
- A retailer may return no matching product for a particular search. Partial results are still useful when another retailer succeeds.

## Responsible Scraping

The application uses publicly accessible retailer pages and structured page data where available. Scraping should be performed responsibly, with appropriate request timeouts and rate limits, while respecting retailer terms, robots policies, and access restrictions.
