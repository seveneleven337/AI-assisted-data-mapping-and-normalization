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
- `normalized`: the whole normalized table, as `columns` (in order) and `rows` (one object per row). Show it to the user, and send it to `/normalize` to download it as CSV. [Normalization Rules](#normalization-rules) explains how each value is converted.
- `model`: the Gemini model that was used.
- `time`: how long the request took, in whole milliseconds.
  - `preprocessing_ms` runs from reading the CSV to the finished prompt.
  - `gemini_ms` runs from sending the prompt to Gemini until its answer is parsed.
  - `postprocessing_ms` covers normalizing the values and building the report.

Confidence is the AI's own estimate, not a calibrated probability. A confidence of 0.95 does not mean the mapping is correct 95% of the time.

The report is also printed to the backend log as a plain-text table, which you can follow with `make logs`.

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

## Normalization Rules

For each field of the proposed schema, Gemini chooses a `dtype` (`string`, `integer`, `float`, `boolean`, `date` or `datetime`) and a `text_case` (`lower`, `upper`, `title` or `none`). The backend (`app/postprocessing/normalizer.py`) then converts every value of each mapped column with the rules below.

### General Rules

- **Spaces:** before a value is converted, spaces at its start and end are removed, and runs of spaces inside it become one space.
- **Empty values** stay empty.
- **Values that can't be converted** are kept exactly as they are in the file. Each column with such values gets one warning in `warnings`, with up to three examples. No data is lost.
- **Column names:** each mapped column is renamed to its target field. The columns keep their order.
- **Unmapped columns** keep their name and values. A column mapped to a field that is not in the proposed schema is renamed to that field, but its values are copied unchanged, without trimming. Both cases are listed in `warnings`.
- **Several columns mapped to the same field** are all kept, named `<field> (<source column>)`, for example `salary (Pay)` and `salary (Pay2)`.

### `string`

The spaces are cleaned, then the proposed `text_case` is applied:

| `text_case` | Result | Example |
|---|---|---|
| `lower` | All letters lowercase. | `ALICE@EXAMPLE.COM` → `alice@example.com` |
| `upper` | All letters uppercase. | `ab-12` → `AB-12` |
| `title` | A letter that follows anything other than a letter, digit or apostrophe is capitalized. All other letters are lowercased. | `FINANCIAL ANALYST` → `Financial Analyst`, `jean-luc` → `Jean-Luc`, `r&d` → `R&D`, `don't` → `Don't`, `3rd floor` → `3rd Floor` |
| `none` | Only the spaces are cleaned. Gemini uses it for identifiers and free text. | `emp-1036` → `emp-1036` |

### `integer` and `float`

1. **Currency.** One currency symbol or code, before or after the amount, is removed.
   - Symbols: `$`, `€`, `£`, `¥` and `₹`. Codes, in any case: `USD`, `EUR`, `GBP`, `JPY`, `CNY`, `INR`, `SEK`, `NOK`, `DKK`, `CHF`, `CAD` and `AUD`.
   - The currency goes into a new `<field>_currency` column right after the field, written as an uppercase code. Symbols become `€` → `EUR`, `£` → `GBP`, `$` → `USD`, `¥` → `JPY` and `₹` → `INR`.
   - The currency column is only added when at least one value has a currency. It is empty for rows without one.
   - A sign before the symbol is kept: `-€5` → `-5` with `EUR`.
2. **Separators.** Spaces between groups of three digits are removed (`1 234 567` → `1234567`). Then the dots and commas are read like this:

   | Value | Result | Rule |
   |---|---|---|
   | `1,234.50`, `1.234,50` | `1234.50` | With both a dot and a comma, the last one is the decimal mark. |
   | `1.234.567`, `1,234,567` | `1234567` | A mark that appears more than once is a thousands separator. |
   | `1,234` | `1234` | One comma with exactly three digits after it, and one to three digits other than a lone `0` before it, is a thousands separator. |
   | `3,5`, `0,125` | `3.5`, `0.125` | Any other single comma is the decimal mark. |
   | `12.5`, `45.000` | `12.5`, `45.000` | A single dot is always the decimal mark. |
   | `.5` | `0.5` | A missing whole part is read as 0. |

   Thousands groups must have exactly three digits, so `1,23,456` can't be converted. Apart from a leading `+` or `-` and the marks, only digits are accepted, so `1e5` can't be converted either.
3. **Output.**
   - `integer`: the whole number. A zero fraction is dropped (`5.0` → `5`). Any other fraction can't be converted (`5.5`).
   - `float`: the number with its decimals as written and no exponent: `3573` → `3573`, `12.50` → `12.50`.

### `boolean`

Case doesn't matter. `true`, `yes`, `y`, `t` and `1` become `true`, and `false`, `no`, `n`, `f` and `0` become `false`. Any other value can't be converted.

Pattern detection in preprocessing does not count `1`/`0` and `t`/`f` as booleans, because they are easily confused with counts and codes. Once Gemini proposes `boolean` for a field, they are converted.

### `date` and `datetime`

Only these formats are read:

| `dtype` | Formats read | Output |
|---|---|---|
| `date` | `2024-05-27`, `27/05/2024`, `05/27/2024`, `2024/05/27` | `2024-05-27` |
| `datetime` | `2024-05-27 14:30:15`, `2024-05-27T14:30:15`, `2024-05-27 14:30`, `2024-05-27T14:30` | `2024-05-27T14:30:15`, with `:00` added when the seconds are missing |

Any other value can't be converted. For example:

- other separators: `28.05.2024`, `27-05-2024`
- month names: `May 15, 2024`
- two-digit years: `01/02/24`
- a time in a `date` column: `21/05/2024 00:00:00`
- a date without a time in a `datetime` column: `2024-05-27`
- impossible dates: `31/02/2024`

**Day/month or month/day.** Within a column, the formats are ranked by how many of its values each one can read. Each value is then read with the first format in that ranking that fits. On a tie, ISO comes first and day/month comes before month/day, so each column is read one way as a whole:

- A day above 12 decides it. In a column with `12/31/2024`, `03/04/2024` becomes `2024-03-04`.
- If no value decides it, the column is read as day/month.
- A warning is added only when slashed dates are the column's most common format and some of them would read differently the other way. A few ambiguous slashed dates in a mostly ISO column are read as day/month without a warning.

### Not Handled Yet

- **Placeholders** such as `N/A`, `Null`, `unknown` and `TBD` are treated as normal values. They stay as text in `string` columns and can't be converted in other types.
- **Categories are not unified.** In a `string` column, `Active`, `Actve` and `A` stay three different values.
- **Title case lowercases acronyms and letters after an apostrophe:** `HR` → `Hr`, `O'BRIEN` → `O'brien`.
- **Amounts with extra text or two currencies** can't be converted, for example `6950 EURk`, `€5136 EUR` and `4526 EUR per year`.
- **A single dot is always a decimal mark**, so `45.000` meant as forty-five thousand is read as 45.
- **Date formats** other than the ones listed above can't be converted.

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