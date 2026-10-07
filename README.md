# AI-Assisted Data Normalization Engine

An AI-assisted data normalization engine designed to analyze heterogeneous tabular data, identify structural and observable patterns, and prepare the data for semantic normalization using Generative AI.

The current implementation focuses on the **backend preprocessing pipeline**. The system currently processes CSV files, profiles their columns, and prepares the information that will later be provided to an AI model.

## Current Architecture

```mermaid
flowchart TD
    A[CSV] --> B[CSV Ingestion]
    B --> C[Column Profiling]
    C --> D[Pattern Detection]
    D --> E[Table Representation]
    E --> F[AI Representation]
    F --> G[Prompt]
    G --> H[GenAI]
```

The current implementation stops before the GenAI stage.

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

Commit messages use a prefix related to the component being modified.

### Preprocessing

```text
preprocessing: add column profiling
preprocessing: detect observable data patterns