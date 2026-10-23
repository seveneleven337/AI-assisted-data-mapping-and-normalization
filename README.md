# AI-Assisted Data Normalization Engine

An AI-assisted data normalization engine designed to analyze heterogeneous tabular data, identify structural and observable patterns, and normalize the data semantically using Generative AI.

The backend takes a CSV file, profiles its columns and builds a prompt from them. Gemini uses the prompt to propose a normalized schema and a mapping from each source column to a field of that schema. The backend then normalizes every value using that proposal and returns the normalized table, which can be downloaded as CSV.

**Gemini only proposes, and the backend normalizes.** Gemini decides what each column means: its target field, its data type and the text case of its values. It never changes the data itself. All renaming and value conversion is done by deterministic backend code, so the same proposal always gives the same result.

## Current Architecture

```mermaid
flowchart TD
    A[CSV File] --> B[CSV Ingestion]
    B --> C[Column Profiling]
    C --> D[Pattern Detection]
    D --> E[Table Representation]

    F[Domain Knowledge] --> G[AI Representation]
    U[User Context] --> G

    E --> G
    G --> H[Prompt Builder]
    H --> I[Prompt]

    I --> J[Gemini]
    J --> K[Normalization Proposal<br/>schema + mappings]
    K --> V[Value Normalization]
    B --> V
    V --> L[Report<br/>/analyze]

    L -. normalized table .-> M[CSV Export<br/>/normalize]
    M --> N[Normalized CSV]
```

- **Preprocessing** (`app/preprocessing`): reads and validates the CSV, profiles each column and detects value patterns (email, url, uuid, phone, percentage, currency, boolean, date, datetime).
- **GenAI** (`app/genai`): turns the preprocessing output, the domain knowledge and the user's context into a prompt. It sends the prompt to Gemini (`llm/gemini.py`) and checks the reply against the response schema (`response/models.py`).
- **Postprocessing** (`app/postprocessing`): normalizes every value using Gemini's proposal (`normalizer.py`), builds the report returned by `/analyze` (`report.py`) and writes the CSV for `/normalize` (`export.py`).
- **API** (`app/api`): the routes, plus the shared CSV → prompt pipeline (`pipeline.py`) and the standard response envelope (`response.py`).

## Getting Started

1. Copy `.env.example` to `.env.dev` and set `GEMINI_API_KEY` there. `.env.dev` is git-ignored. Never commit the key.
2. Build and start the containers: type `docker compose --env-file .env.dev up --build -d`. Rebuild whenever `requirements.txt` changes.
3. Open the interactive API docs at http://localhost:8000/docs.

### Environment Variables

| Variable | Default | Description |
|---|---|---|
| `GEMINI_API_KEY` | *(empty)* | Gemini API key. `/analyze` returns 503 if it is not set. |
| `GEMINI_MODEL` | `gemini-3.8-flash` | Gemini model used for the analysis. |
| `MAX_UPLOAD_SIZE_MB` | `10` | Largest CSV that can be uploaded. |
| `BACKEND_PORT` | `8000` | Host port of the backend. |
| `EVALUATION_SERVICE_PORT` | `8001` | Host port of the evaluation service. |

## API

All endpoints except `/normalize` respond with the same envelope, and `/normalize` uses it for its errors:

```json
{ "status": true, "code": 200, "message": "...", "data": { } }
```

`status` is `false` on errors, `code` matches the HTTP status code, and `data` is `null` on errors.

| Endpoint | Description |
|---|---|
| `GET /health` | Health check. |
| `GET /settings` | Settings the UI needs: upload and context limits, the domains with built-in knowledge and the review threshold. |
| `POST /analyze` | Builds the prompt, asks Gemini for a normalization proposal, normalizes every value in the backend and returns the report with the normalized table. |
| `POST /normalize` | Turns the normalized table from `/analyze` into a CSV download. It only writes the file and doesn't change any values. |

`POST /prompt` builds the prompt without calling Gemini, which is useful for checking prompts without API cost. It is for development only and is currently disabled. To use it locally, uncomment the route in `app/api/routes/prompt.py`. It takes the same form fields as `/analyze`.

### `POST /analyze`

Form fields:

- `file`: the CSV file (UTF-8, with a header row).
- `domain` (optional): for example `hr`. Domains with built-in knowledge add a dictionary of known concepts to the prompt. Other domains are passed to the model as plain context.
- `context` (optional, at most 2000 characters): free text from the user about the fields.

`/analyze` returns this report in `data`:

- `mappings`: one entry per source column, combining the mapping with the proposed schema field it maps to:

  ```json
  {
    "source": "First_Name",
    "target": "first_name",
    "dtype": "string",
    "confidence": 1,
    "status": "high_confidence",
    "description": "The first name of the employee.",
    "reason": "Direct match for employee's first name."
  }
  ```

  `confidence` is from 0 to 1. A mapping below the review threshold (0.95) gets the status `review_required` instead of `high_confidence`. If the target is not in the proposed schema, `dtype` and `description` are `null`.
- `summary`: counts of rows, schema fields, source and mapped columns, high-confidence mappings, mappings to review, and warnings.
- `warnings`: for example unmapped columns, several columns mapped to the same field, proposed fields with no source column, or values that could not be converted.
- `normalized`: the whole normalized table, as `columns` (in order) and `rows` (one object per row). Show it to the user, and send it to `/normalize` to download it as CSV.
- `model`: the Gemini model that was used.
- `time`: how long the request took, in whole milliseconds.
  - `preprocessing_ms` runs from reading the CSV to the finished prompt.
  - `gemini_ms` runs from sending the prompt to Gemini until its answer is parsed.
  - `postprocessing_ms` covers normalizing the values and building the report.

Confidence is the AI's own estimate, not a calibrated probability. A confidence of 0.95 does not mean the mapping is correct 95% of the time.

The report is also printed to the backend log as a plain-text table, which you can follow with `make logs`.

### Value Normalization

For each field, Gemini proposes a `dtype` (`string`, `integer`, `float`, `boolean`, `date` or `datetime`) and a `text_case` (`lower`, `upper`, `title` or `none`). The backend then converts every value of the mapped column:

| `dtype` | Conversion | Example |
|---|---|---|
| `string` | Trims and collapses spaces, then applies the proposed `text_case` | `FINANCIAL ANALYST` → `Financial Analyst` (title) |
| `integer`, `float` | Removes currency symbols and codes, spaces and thousands separators, and accepts a decimal comma | `6959 EUR` → `6959`, `1.234,50` → `1234.50` |
| `boolean` | Converts yes/no, y/n, true/false, t/f and 1/0 | `Yes` → `true` |
| `date` | Writes ISO dates. The format is chosen per column from its values | `27/05/2024` → `2024-05-27` |
| `datetime` | Writes ISO date-times | `2024-05-27 14:30` → `2024-05-27T14:30:00` |

- **Currency:** when an amount column contains currencies, they go into a new `<field>_currency` column right after it, for example `salary_currency` with `EUR`. Symbols are written as codes (`€` → `EUR`, `$` → `USD`).
- **Dates:** a day above 12 (as in `27/05/2024`) decides whether a column is day/month or month/day. If no value decides it, the dates are read as day/month and a warning is added.
- **Values that can't be converted** are kept as they are and listed in `warnings`, for example `emp-1000` in an `integer` column. No data is lost.
- **Other cases:** empty values stay empty. Columns that are not mapped to a field of the proposed schema are copied unchanged.

### `POST /normalize`

Send the `normalized` object from `/analyze` as a JSON body. You can add the uploaded file's name so the download is named after it:

```json
{
  "filename": "employees.csv",
  "columns": ["employee_id", "salary", "salary_currency"],
  "rows": [
    { "employee_id": "1001", "salary": "6959", "salary_currency": "EUR" }
  ]
}
```

The response is a CSV file named `<original name>_normalized.csv` (`data_normalized.csv` without `filename`). Values are written exactly as sent. A missing or `null` cell is written as an empty cell.

### Error Codes

| Code | When |
|---|---|
| 400 | The file is not a `.csv`, or the CSV is empty, not UTF-8, or has invalid or duplicate headers. |
| 413 | The file is larger than `MAX_UPLOAD_SIZE_MB`. |
| 422 | Missing or invalid fields, for example no file or `context` is too long (`/analyze`), or missing `columns`, duplicate column names or values that are not text (`/normalize`). |
| 429 | Gemini rate limit reached (`/analyze`). |
| 502 | Gemini failed or returned a reply that does not match the response schema (`/analyze`). |
| 503 | `GEMINI_API_KEY` is not set, or Gemini is overloaded (`/analyze`). |

For Gemini errors, `message` contains Gemini's own message, and the full error is written to the backend log.

## Branching Strategy

We use the following branch structure:

- **main**  
  Stable development branch.

- **release**  
  Used for preparing production releases.

- **feature/**  
  New features under development.  
  Example: `feature/pattern-detection`

- **fix/**  
  Bug fixes for non-critical issues.  
  Example: `fix/csv-validation`

- **hotfix/**  
  Critical fixes that need to be applied quickly to production.  
  Example: `hotfix/security-patch`

- **chore/**  
  Maintenance tasks, refactoring, development configuration or tooling updates.  
  Example: `chore/update-dependencies`

## Commit Convention

We use the following commit structure:

- **preprocessing**  
  Changes related to data ingestion, validation, profiling, pattern detection, table representation, and preprocessing domain knowledge.  
  Examples:
  - `preprocessing: add CSV ingestion and validation`
  - `preprocessing: add column profiling and data statistics`
  - `preprocessing: detect observable data patterns`
  - `preprocessing: build table representation`
  - `preprocessing: add HR domain knowledge`

- **genai**  
  Changes related to GenAI processing, AI representations, and prompt generation.  
  Examples:
  - `genai: build AI representation from preprocessing data`
  - `genai: add prompt builder`

- **postprocessing**  
  Changes related to value normalization, the analysis report, and CSV export.  
  Examples:
  - `postprocessing: normalize values from the proposal`
  - `postprocessing: add currency column for amounts`

- **api**  
  Changes related to API endpoints and backend API functionality.  
  Example:
  - `api: add preprocessing endpoint`

- **docker**  
  Changes related to Docker configuration and containerization.  
  Example:
  - `docker: add backend container`

- **core**  
  Changes related to core project configuration and development infrastructure.  
  Example:
  - `core: configure test environment`

- **docs**  
  Changes related to project documentation.  
  Example:
  - `docs: update project documentation`

- **chore**  
  Maintenance tasks, development tooling, configuration, refactoring, or dependency updates.  
  Example:
  - `chore: add development tooling`

### Commit Guidelines

- Keep commits short and descriptive.
- Use the component responsible for the change as the commit prefix.
- Keep each commit focused on a single logical change.
- Add or update tests when introducing new functionality.
- Run the complete test suite before committing.
- Do not commit unfinished or failing changes.
- Keep preprocessing, GenAI, API, infrastructure, and documentation responsibilities separated.
- Avoid introducing domain-specific assumptions into generic preprocessing components.

### Testing

The project uses pytest for automated tests. Run the full suite in the backend container with:

```bash
make test
```

The tests use a fake Gemini client, so they need no API key or network access and do not spend API quota.