# DataForge
## AI-Powered Data Collection and Intelligent Data Generation Platform

<p align="center">
  <strong>From Natural-Language Requirements to Structured, Quality-Checked Datasets</strong>
</p>

<p align="center">
  An integrated platform for intelligent data discovery, collection, processing, dataset management, and synthetic data generation.
</p>

<p align="center">
  <a href="https://github.com/agrawalabhi881-a11y/DataForge">GitHub Repository</a> •
  <a href="https://data-forge-nine-gamma.vercel.app">Live Web Platform</a> •
  <a href="https://dataforge-production-fa03cb88.up.railway.app/docs">API Documentation</a> •
  <a href="https://github.com/agrawalabhi881-a11y/DataForge/releases">Android Releases</a>
</p>

---

## Table of Contents

1. [Project Overview](#1-project-overview)
2. [Problem Statement](#2-problem-statement)
3. [Objectives](#3-project-objectives)
4. [Proposed Solution and Workflow](#4-proposed-solution-and-workflow)
5. [Major System Modules](#5-major-system-modules)
6. [Technology Stack](#6-technology-stack)
7. [System Architecture](#7-system-architecture)
8. [Database and Data Provenance](#8-database-and-data-provenance)
9. [API Overview](#9-api-overview)
10. [Web and Android Applications](#10-web-and-android-applications)
11. [Local Development Setup](#11-local-development-setup)
12. [Configuration and Environment Variables](#12-configuration-and-environment-variables)
13. [Testing and Quality Assurance](#13-testing-and-quality-assurance)
14. [Security and Data Reliability](#14-security-and-data-reliability)
15. [Implementation Status and Limitations](#15-implementation-status-and-limitations)
16. [Future Scope](#16-future-scope)
17. [Team Members and Contributions](#17-team-members-and-contributions)
18. [Repository Structure](#18-repository-structure)
19. [Learning Outcomes and Technical Significance](#19-learning-outcomes-and-technical-significance)
20. [Conclusion](#20-conclusion)
21. [Project Links](#21-project-links)
22. [License and Usage](#22-license-and-usage)

---

# 1. Project Overview

DataForge is an AI-powered data intelligence platform designed to simplify and automate the dataset creation lifecycle.

High-quality datasets are essential for machine learning, artificial intelligence, analytics, and research. However, preparing a usable dataset often requires several disconnected activities: understanding the requirements, finding suitable sources, collecting data, cleaning inconsistent records, removing duplicates, validating quality, identifying missing information, and preparing the final dataset.

DataForge brings these activities together through a modular platform. Users can organize their work into projects, submit dataset requirements, and use the platform's connected application and processing workflows to discover, acquire, process, evaluate, manage, and export datasets.

The system combines:

- Natural-language dataset requirement processing.
- Large Language Model (LLM)-assisted schema and feature extraction.
- Public data source discovery and acquisition.
- Controlled web scraping.
- Data cleaning and preprocessing.
- Dataset quality evaluation.
- Dataset and project management.
- Data provenance and lineage.
- Synthetic data generation as an extensible processing capability.
- Web and Android application access.

DataForge is designed as a foundation that can grow from a dataset management and generation platform into a broader data ecosystem for research, development, and cybersecurity applications.

### Project Information

| Attribute | Description |
|---|---|
| Project Name | DataForge |
| Category | Artificial Intelligence, Data Engineering, Full-Stack Development |
| Project Type | AI-powered data collection and intelligent dataset platform |
| Primary Objective | Simplify and automate dataset creation |
| Backend | Python, FastAPI |
| Database | PostgreSQL |
| Web Frontend | React, TypeScript |
| Android Application | Kotlin, Jetpack Compose |
| AI Component | Multi-provider LLM integration |
| Target Users | Students, researchers, developers, data scientists, and organizations |
| Application Platforms | Web and Android |
| Repository | [DataForge on GitHub](https://github.com/agrawalabhi881-a11y/DataForge) |

---

# 2. Problem Statement

Developing a machine learning or data-driven application requires relevant, representative, and well-structured data. In practice, dataset preparation creates several challenges.

### 2.1 Fragmented Data Sources

Relevant data is distributed across public repositories, open-data portals, APIs, and websites. Finding suitable sources and collecting information from them requires time and technical effort.

### 2.2 Unstructured and Inconsistent Data

Collected files may contain missing values, duplicate records, inconsistent formats, different naming conventions, irrelevant columns, and incomplete labels. These issues can reduce the usefulness of a dataset.

### 2.3 Translating Requirements into Schemas

A user may know the kind of dataset they need without knowing how to express that requirement as columns, features, labels, data types, and validation constraints.

### 2.4 Insufficient or Imbalanced Data

An acquired dataset may not contain enough records or may lack important features and labels. Class imbalance can also make a dataset unsuitable for some machine learning tasks.

### 2.5 Limited Traceability

When data is collected and transformed through several stages, users need to know where it came from, what processing was applied, and whether records are real or synthetically generated.

### 2.6 Disconnected Workflows

Discovery, collection, cleaning, validation, storage, and export are often performed using separate tools. This makes the process difficult to manage and reproduce.

## Proposed Solution

DataForge addresses these challenges through a unified, modular workflow. It connects requirement processing, data discovery, acquisition, engineering, quality evaluation, provenance, and dataset management through a common application and backend.

The objective is not simply to collect more data, but to help users create datasets that are structured, traceable, and appropriate for their stated requirements.

---

# 3. Project Objectives

The primary objectives are:

1. Provide a user-friendly interface for expressing dataset requirements.
2. Use LLMs to interpret natural-language descriptions and extract structured requirements.
3. Identify relevant public datasets and eligible data sources.
4. Support data acquisition through APIs and controlled web scraping.
5. Build reusable data cleaning and preprocessing workflows.
6. Detect duplicate records and missing or unsuitable features.
7. Evaluate dataset completeness, validity, uniqueness, and other applicable quality dimensions.
8. Assess the gap between acquired data and the requested dataset.
9. Support adaptive dataset creation strategies.
10. Integrate synthetic generation to address suitable dataset gaps.
11. Track source information and distinguish real and synthetic records.
12. Provide centralized project and dataset management.
13. Support structured dataset exports.
14. Provide access through web and Android applications.
15. Establish an extensible foundation for future AI and cybersecurity applications.

---

# 4. Proposed Solution and Workflow

DataForge follows a modular pipeline. Each stage has a defined responsibility, and its output is intended to provide the input or metadata required by the next stage.

## 4.1 End-to-End Workflow

\`\`\`mermaid
flowchart TD
    A["User"] --> B["Web / Android Application"]
    B --> C["FastAPI Backend"]
    C --> D["Dataset Requirement"]
    D --> E["LLM Requirement Processing"]
    E --> F["Schema and Feature Mapping"]
    F --> G["Data Source Discovery"]
    G --> H["Data Acquisition"]
    H --> I["Data Engineering"]
    I --> J["Cleaning and Validation"]
    J --> K["Dataset Gap Analysis"]
    K --> L["Adaptive Dataset Strategy"]
    L --> M["Synthetic Generation Component"]
    M --> N["Quality and Provenance"]
    N --> O["Dataset Storage"]
    O --> P["Dataset Management"]
    P --> Q["Export"]
\`\`\`

This diagram represents the intended integrated architecture. The implementation status of individual stages is described in Section 15.

## 4.2 Stage 1 — User Requirement Submission

The user creates a project and submits a dataset request. A request can describe the dataset domain, desired record count, required features, labels, and additional constraints.

The project-oriented workflow helps organize dataset requests and their resulting artifacts.

## 4.3 Stage 2 — LLM-Based Requirement Processing

The LLM component interprets natural-language requirements and helps convert them into structured information.

Its responsibilities include:

- Extracting relevant features and fields.
- Identifying possible dataset columns.
- Understanding the requested domain.
- Mapping descriptions to structured schema information.
- Producing validated structured output for downstream components.

The LLM layer is designed for multiple configurable providers. Provider-specific communication is separated from the canonical requirement representation so that the rest of the application can work with structured data.

LLM output is treated as input that must be validated, not as an unquestionable source of truth. Explicit structured request fields remain authoritative where applicable.

## 4.4 Stage 3 — Data Source Discovery

The discovery component identifies candidate sources relevant to the requested domain and requirements.

The documented integration includes connectors for public GitHub datasets, UCI, and CKAN-compatible open-data sources. Additional sources can be introduced through the modular connector architecture.

Candidate sources must be evaluated for relevance and licensing eligibility before their contents are used.

## 4.5 Stage 4 — Data Acquisition

The acquisition component retrieves eligible source data and records information about its origin.

The workflow is designed to:

- Retrieve supported source files.
- Preserve original acquired artifacts.
- Record source metadata.
- Maintain checksums and provenance information.
- Avoid treating unknown or unverified licensing as permission to use data.

## 4.6 Stage 5 — Data Engineering

The data engineering component prepares acquired information for downstream use.

Applicable operations include:

- Loading supported file formats.
- Cleaning and preprocessing.
- Normalizing field names and values.
- Detecting and removing exact duplicate records from processed data.
- Applying domain-specific processors when their required canonical columns are available.
- Preparing structured dataset artifacts.

Original raw files are retained separately from processed copies so that processing does not silently replace the source material.

## 4.7 Stage 6 — Dataset Quality Evaluation

The quality component evaluates the resulting dataset using checks that are applicable and configured.

| Quality Dimension | Purpose |
|---|---|
| Completeness | Measures whether required values are present |
| Validity | Checks values against applicable rules |
| Uniqueness | Identifies duplicate records |
| Consistency | Checks consistency between related fields |
| Feature Coverage | Evaluates availability of requested features |
| Label Distribution | Examines the availability and distribution of labels |

Quality metrics should be calculated from the actual resulting dataset. A dimension without a configured validation rule must be identified as unassessed rather than represented as a successful check.

## 4.8 Stage 7 — Dataset Gap Analysis

The platform evaluates the difference between the requested dataset and the data that has actually been acquired and processed.

Relevant factors include:

- Target and acquired record counts.
- Required and available features.
- Missing features.
- Required labels.
- Label distribution.
- Source relevance.
- License eligibility.
- Measured quality dimensions.

This analysis provides information for choosing an appropriate dataset creation strategy.

## 4.9 Stage 8 — Adaptive Dataset Strategy

The backend documents strategy values including:

- \`real_only\`
- \`real_plus_synthetic\`
- \`synthetic_only\`

The strategy layer is intended to use the actual acquired data and the generation plan rather than relying only on the user's requested record count.

A generation plan can include the target record count, real records to use, records to generate, missing features, missing labels, class minimums, and required labels.

## 4.10 Stage 9 — Synthetic Data Generation

The synthetic data generation component is intended to augment datasets when suitable real data is insufficient.

Its planned responsibilities include:

- Consuming a structured generation plan.
- Identifying records, features, or labels that require augmentation.
- Applying domain-appropriate generation strategies.
- Producing schema-compatible records.
- Validating generated records.
- Recording generation method and provenance.
- Keeping synthetic records distinguishable from real observations.

**Current integration boundary:** The existing main-branch integration documentation describes synthetic generation as a pending integration boundary. It records a planned generation count with \`generated_count=0\` and \`status=pending\`; it does not fabricate synthetic rows in that placeholder workflow. Full generation must be connected and verified before this stage can be described as operational.

## 4.11 Stage 10 — Storage, Provenance, and Export

The platform stores dataset metadata and artifacts and connects them to their request and source information.

The export workflow documents support for CSV, JSON, JSONL, Parquet, and XLSX formats. Actual availability depends on the deployed backend and the relevant export dependencies.

---

# 5. Major System Modules

DataForge is divided into specialized modules that communicate through defined application and data interfaces.

## 5.1 Frontend Module

The frontend is the primary web interface.

Responsibilities include:

- Authentication interfaces.
- Dashboard and project management.
- Dataset request creation.
- Dataset discovery and management interfaces.
- Quality information and reporting views.
- Export workflows.
- Application settings.

**Technology:** React, TypeScript, Vite, Tailwind CSS.

## 5.2 Backend Module

The backend is the central application and orchestration layer.

Responsibilities include:

- REST API development.
- Authentication and authorization.
- Project and request management.
- Pipeline orchestration.
- Database operations.
- Dataset and export services.
- Communication with processing modules.
- Persistent application state.

**Technology:** Python, FastAPI, PostgreSQL, SQLAlchemy, Alembic.

## 5.3 LLM and Schema Mapping Module

This module connects natural-language input to structured dataset requirements.

Responsibilities include:

- Requirement parsing.
- Schema and feature extraction.
- Structured output generation.
- Provider abstraction.
- Provider configuration and fallback handling where configured.
- Validation of model output.

The canonical schema helps isolate the rest of the platform from provider-specific response formats.

## 5.4 Data Discovery and Scraping Module

This module finds and collects relevant external data.

Responsibilities include:

- Public source discovery.
- Open-data connector integration.
- API-based acquisition.
- Controlled web scraping.
- Source metadata collection.
- License eligibility checks.

Scraping is restricted to explicitly configured allowlisted domains. A discovered page with unknown licensing is not automatically treated as eligible data.

## 5.5 Data Engineering and Quality Module

This module transforms acquired files into structured data artifacts.

Responsibilities include:

- Loading supported formats.
- Data cleaning and normalization.
- Duplicate detection.
- Feature processing.
- Domain-specific preprocessing.
- Dataset validation.
- Quality measurement.
- Preparation of processed artifacts.

## 5.6 Synthetic Data Generation Module

This module is intended to generate additional records when real data does not adequately satisfy the dataset requirements.

Its planned responsibilities include generation planning, schema compatibility, domain-specific generation, class distribution handling, validation, and provenance.

Its operational status must be interpreted according to Section 15.

## 5.7 Android Application Module

The Android application provides a mobile interface to the DataForge platform.

**Technology:** Kotlin, Jetpack Compose, Retrofit, OkHttp, AndroidX DataStore.

The Android application is configured to communicate with the shared FastAPI backend rather than maintaining an independent application database.

---

# 6. Technology Stack

| Layer | Technology | Purpose |
|---|---|---|
| Web Frontend | React | Component-based user interface |
| Frontend Language | TypeScript | Typed application development |
| Frontend Build Tool | Vite | Development and production builds |
| Styling | Tailwind CSS | UI styling |
| Backend Language | Python | Backend and data processing |
| Backend Framework | FastAPI | REST API and application services |
| Database | PostgreSQL | Persistent relational data |
| ORM | SQLAlchemy | Database interaction |
| Migrations | Alembic | Database schema evolution |
| AI Integration | Multi-provider LLM architecture | Requirement interpretation |
| Android Language | Kotlin | Mobile application development |
| Android UI | Jetpack Compose | Declarative mobile UI |
| Android Networking | Retrofit and OkHttp | Backend communication |
| Android Storage | DataStore | Local application preferences |
| API Documentation | OpenAPI / Swagger UI | API exploration |
| Version Control | Git and GitHub | Collaboration and source control |
| Web Deployment | Vercel | Frontend hosting |
| Backend Deployment | Railway | Backend hosting |

---

# 7. System Architecture

DataForge follows a modular full-stack architecture. Client applications communicate with a shared backend, which coordinates application services and data-processing components.

## 7.1 High-Level Architecture

\`\`\`mermaid
flowchart TB
    subgraph CLIENTS["Client Layer"]
        WEB["React Web Application"]
        MOBILE["Android Application"]
    end

    subgraph APP["Application Layer"]
        API["FastAPI REST API"]
        AUTH["Authentication and Authorization"]
        PROJECTS["Project and Dataset Management"]
        ORCHESTRATION["Pipeline Orchestration"]
    end

    subgraph PROCESSING["Intelligence and Processing Layer"]
        LLM["LLM Requirement Parser"]
        DISCOVERY["Data Discovery"]
        ACQUISITION["Data Acquisition and Scraping"]
        ENGINEERING["Data Engineering"]
        QUALITY["Quality Evaluation"]
        SYNTHETIC["Synthetic Generation Component"]
    end

    subgraph PERSISTENCE["Persistence Layer"]
        DB[("PostgreSQL")]
        RAW["Raw Data Storage"]
        ARTIFACTS["Dataset and Export Artifacts"]
    end

    WEB --> API
    MOBILE --> API
    API --> AUTH
    API --> PROJECTS
    API --> ORCHESTRATION
    ORCHESTRATION --> LLM
    ORCHESTRATION --> DISCOVERY
    DISCOVERY --> ACQUISITION
    ACQUISITION --> ENGINEERING
    ENGINEERING --> QUALITY
    QUALITY --> SYNTHETIC
    AUTH --> DB
    PROJECTS --> DB
    ORCHESTRATION --> DB
    ACQUISITION --> RAW
    ENGINEERING --> ARTIFACTS
    SYNTHETIC --> ARTIFACTS
\`\`\`

The diagram describes the intended logical architecture; it is not a claim that every displayed processing stage is currently active in production.

## 7.2 Architectural Principles

**Modularity:** Major capabilities have distinct responsibilities and can evolve independently.

**Separation of Concerns:** User interfaces, API services, processing logic, and persistence are separated.

**Reusability:** Data processing components are designed for reuse across supported domains.

**Extensibility:** New sources, LLM providers, processors, and generation strategies can be introduced.

**Data Integrity:** Raw inputs and processed outputs are handled separately.

**Security:** Authentication, access control, source eligibility, and provenance are considered throughout the system.

**Traceability:** Requests, processing stages, datasets, and outputs are intended to remain connected through persistent metadata.

---

# 8. Database and Data Provenance

PostgreSQL is the primary relational database. The backend uses SQLAlchemy for database access and Alembic for schema migrations.

The documented backend model includes entities and workflows for:

| Entity / Area | Purpose |
|---|---|
| Users | User identity and authentication |
| Projects | Organize dataset work |
| Dataset Requests | Store dataset requirements |
| Pipeline Stages | Track processing progress |
| Jobs | Track processing operations |
| Datasets | Store dataset metadata |
| Quality Reports | Store quality information |
| Sources | Track external data sources |
| Lineage | Record data provenance |
| Exports | Manage dataset export requests |

The actual migration history and database models are authoritative for the deployed schema.

## 8.1 Provenance Model

DataForge is designed to distinguish between two record origins:

**Real records:** Collected from eligible external sources and associated with their original source information.

**Synthetic records:** Created by a generation process and associated with generation metadata.

The backend handoff documentation describes lineage rules in which real records carry an original source reference, while synthetic records carry a generation method.

This distinction supports reproducibility, research transparency, and downstream model evaluation.

## 8.2 Raw Data and Processed Artifacts

Original acquired files should be preserved separately from transformed dataset artifacts. Checksums and source metadata help identify the original inputs used in processing.

---

# 9. API Overview

The FastAPI backend exposes versioned REST endpoints.

**Base path:** \`/api/v1\`

**Interactive documentation:** [Swagger UI](https://dataforge-production-fa03cb88.up.railway.app/docs)

The following endpoint groups are documented in the backend handoff:

| Module | Method and Path | Purpose |
|---|---|---|
| Authentication | GET \`/auth/google/login\` | Start Google login |
| Authentication | GET \`/auth/me\` | Retrieve current user |
| Authentication | POST \`/auth/logout\` | End web session |
| Mobile Authentication | GET \`/auth/mobile/google/login\` | Start mobile OAuth with PKCE |
| Mobile Authentication | POST \`/auth/mobile/exchange\` | Exchange one-time code for mobile tokens |
| Mobile Authentication | POST \`/auth/mobile/refresh\` | Rotate mobile refresh token |
| Mobile Authentication | POST \`/auth/mobile/logout\` | Revoke mobile session |
| Projects | POST / GET \`/projects\` | Create and list projects |
| Projects | GET / PATCH / DELETE \`/projects/{id}\` | Retrieve, update, or delete a project |
| Requests | POST \`/requests\` | Submit a dataset request |
| Requests | GET \`/requests\` | List dataset requests |
| Requests | GET \`/requests/{id}\` | Retrieve request information |
| Requests | POST \`/requests/{id}/run\` | Run a pending request |
| Requests | GET \`/requests/{id}/stages\` | Retrieve pipeline progress |
| Requests | GET \`/requests/{id}/summary\` | Retrieve request and result summary |
| Strategy | POST \`/strategy/preview\` | Preview adaptive strategy |
| Datasets | GET \`/datasets\` | List datasets |
| Datasets | GET \`/datasets/{id}\` | Retrieve dataset details |
| Quality | GET \`/datasets/{id}/quality\` | Retrieve quality report |
| Lineage | GET \`/datasets/{id}/lineage\` | Retrieve provenance information |
| Exports | POST / GET \`/datasets/{id}/exports\` | Create or list dataset exports |
| Exports | GET \`/exports/{id}\` | Retrieve export information |
| Dashboard | GET \`/dashboard/stats\` | Retrieve dashboard statistics |
| Health | GET \`/health\` | Backend health check |

For exact request schemas, response models, status values, and authentication requirements, refer to the live OpenAPI documentation and \`docs/HANDOFF.md\`.

---

# 10. Web and Android Applications

## 10.1 Web Platform

The web application provides the primary interface for working with DataForge.

**Live website:** [https://data-forge-nine-gamma.vercel.app](https://data-forge-nine-gamma.vercel.app)

The project-oriented interface is designed to organize dataset requests and provide access to dataset management workflows through a common application.

## 10.2 Android Application

**Application:** DataForge Smart Data Generator

| Attribute | Value |
|---|---|
| Platform | Android |
| Development Language | Kotlin |
| UI Framework | Jetpack Compose |
| Networking | Retrofit and OkHttp |
| Backend | Shared DataForge FastAPI backend |
| Minimum Android SDK | 26 |
| Published Release Tag | v1.0.0 |

### Download

[Download DataForge Smart Data Generator APK v1.0.0](https://github.com/agrawalabhi881-a11y/DataForge/releases/download/v1.0.0/DataForge-Smart-Data-Generator.apk)

[View all GitHub releases](https://github.com/agrawalabhi881-a11y/DataForge/releases)

### Installation

1. Open the Android release link.
2. Download \`DataForge-Smart-Data-Generator.apk\`.
3. Open the downloaded APK on an Android device.
4. If prompted, allow installation from that source.
5. Install and launch the application.

**Build note:** The published APK was produced as a debug build and is not a production-signed release. A production distribution should use a properly managed release signing key and a verified release build.

---

# 11. Local Development Setup

The following instructions describe the development environment. Use the repository's current environment examples and module-specific dependency files as the source of truth for exact configuration.

## 11.1 Prerequisites

Install:

- Git
- Python 3.12 or the version supported by the backend dependencies
- PostgreSQL
- Node.js and npm
- Android Studio (for Android development)

## 11.2 Clone the Repository

\`\`\`bash
git clone https://github.com/agrawalabhi881-a11y/DataForge.git
cd DataForge
\`\`\`

## 11.3 Backend Setup

Create a virtual environment in the backend working directory:

\`\`\`bash
python -m venv backend-venv
\`\`\`

Activate it on Windows PowerShell:

\`\`\`powershell
.\\backend-venv\\Scripts\\Activate.ps1
\`\`\`

Install dependencies using the backend's requirements file:

\`\`\`bash
python -m pip install -r requirements.txt
\`\`\`

Create the environment file from the provided example:

\`\`\`powershell
Copy-Item .env.example .env
\`\`\`

Configure the database, authentication, storage, and provider settings required by the backend.

Run migrations:

\`\`\`bash
alembic upgrade head
\`\`\`

Start the API server:

\`\`\`bash
uvicorn app.main:app --reload --port 5000
\`\`\`

Local API documentation:

\`http://localhost:5000/docs\`

> Run these commands from the backend directory containing the relevant application package, migration configuration, and dependency file.

## 11.4 Frontend Setup

Open a separate terminal:

\`\`\`bash
cd Frontend
npm install
npm run dev
\`\`\`

Build the frontend:

\`\`\`bash
npm run build
\`\`\`

Vite prints the local development URL in the terminal.

## 11.5 Android Setup

1. Open Android Studio.
2. Select the repository's \`android\` directory.
3. Allow Gradle synchronization to complete.
4. Configure required application and authentication settings.
5. Select an Android emulator or connected device.
6. Run the application.

To build a debug APK from the Android project directory on Windows:

\`\`\`powershell
.\\gradlew.bat assembleDebug
\`\`\`

The generated APK is normally located at:

\`app/build/outputs/apk/debug/app-debug.apk\`

---

# 12. Configuration and Environment Variables

DataForge uses environment variables for service configuration. The repository's \`.env.example\` and module-specific configuration files define the exact variable names and required values.

Configuration areas include:

| Configuration Area | Purpose |
|---|---|
| Database URL | PostgreSQL connection |
| Session Secret | Web session security |
| Google OAuth Credentials | Google authentication |
| Mobile Token Secret | Mobile authentication |
| LLM Provider Keys | Access configured LLM providers |
| LLM Model Settings | Select configured models |
| GitHub Token | Access permitted GitHub resources |
| Open-Data API Settings | Configure open-data acquisition |
| Storage Directory | Configure artifact storage |
| Scraping Allowlist | Restrict permitted scraping domains |
| Frontend URL | Configure application origins |

### Security Rules

- Never commit real API keys, passwords, access tokens, or production secrets.
- Keep local environment files out of version control.
- Use separate secrets for different environments.
- Restrict credentials to the minimum required permissions.
- Rotate credentials if they are accidentally exposed.

---

# 13. Testing and Quality Assurance

Testing is important because DataForge connects multiple components with different responsibilities.

## 13.1 Backend Tests

Run the backend test suite from the backend working directory:

\`\`\`bash
pytest -q
\`\`\`

The backend handoff specifies a separate PostgreSQL database named \`dataforge_test\`. Test execution should not use production data.

## 13.2 Frontend Build Verification

Run:

\`\`\`bash
npm run build
\`\`\`

This executes the TypeScript build and Vite production build.

## 13.3 Android Build Verification

Run:

\`\`\`powershell
.\\gradlew.bat assembleDebug
\`\`\`

This verifies that the Android debug application can be assembled.

## 13.4 Integration Testing

Integration tests should verify communication and data flow across:

- Frontend and backend.
- Authentication and user sessions.
- Project and dataset request management.
- LLM requirement processing.
- Data discovery and acquisition.
- Data engineering and validation.
- Dataset persistence.
- Dataset export and download.
- Android and backend communication.

## 13.5 End-to-End Testing

A complete end-to-end scenario should verify:

1. A user authenticates successfully.
2. The user creates a project.
3. The user submits a dataset request.
4. The backend stores the request.
5. The pipeline executes its configured stages.
6. Eligible sources are discovered and processed.
7. Data engineering and applicable quality checks run.
8. Dataset metadata and artifacts are persisted.
9. The user can retrieve the resulting dataset.
10. The user can export the dataset in a supported format.

Synthetic generation should be included in end-to-end verification only after its real generation implementation is connected.

### Testing Transparency

A successful build or unit test does not prove that every deployed feature works. Production readiness requires integration testing, real-data verification, and testing against deployed services. Test counts and coverage should be reported only from the corresponding current test run.

---

# 14. Security and Data Reliability

DataForge is intended to manage datasets from multiple sources and users. Security, licensing, and data reliability are therefore important design considerations.

## 14.1 Authentication and Authorization

The documented backend supports web authentication and mobile authentication workflows. Backend authorization must ensure that users can access only resources they are permitted to access.

## 14.2 Source Licensing

- External sources must be evaluated for licensing eligibility.
- Unknown licensing must not be interpreted as permission.
- Source metadata should be retained.
- Scraping must respect the configured allowlist and applicable source restrictions.

## 14.3 Data Integrity

- Preserve original source artifacts.
- Record checksums and source metadata.
- Validate processed records.
- Maintain provenance information.
- Avoid silently replacing raw inputs with transformed data.

## 14.4 Privacy

- Avoid collecting unnecessary personal information.
- Apply access restrictions to private user data.
- Protect authentication credentials and tokens.
- Prevent cross-user access to private resources.

## 14.5 Synthetic Data Transparency

Generated records must be identifiable as synthetic. They must not be represented as authentic observations collected from external sources.

---

# 15. Implementation Status and Limitations

This section distinguishes the documented implementation from the broader project vision. It is included to make the project's current capabilities and remaining engineering work clear.

| Component | Documented Status |
|---|---|
| React and TypeScript frontend | Implemented |
| FastAPI backend | Implemented |
| PostgreSQL persistence | Implemented |
| Alembic migrations | Implemented |
| Google web authentication | Implemented |
| Android application | Built and published |
| Project management APIs | Implemented |
| Dataset request workflow | Implemented |
| LLM requirement processing | Integrated with configured providers |
| Data source discovery | Connectors documented in integration |
| Data acquisition | Integrated workflow documented |
| Controlled web scraping | Configurable and allowlist-restricted |
| Data engineering | Processing workflow documented |
| Quality evaluation | Implemented for configured quality checks |
| Provenance and lineage | Supported by documented data model |
| Dataset export | Supported formats documented |
| Synthetic generation | Full generation integration and end-to-end verification remain outstanding |

### Known Integration Boundary

The current main-branch integration documentation explicitly describes the generation stage as a placeholder:

- Planned generation count is recorded with \`generated_count=0\`.
- Generation status is recorded as \`pending\`.
- Synthetic records are not fabricated by that placeholder.
- Until the generation module is connected, resulting artifacts contain successfully acquired and processed real records only.

### Engineering Work Remaining

1. Complete and integrate the real synthetic generation module.
2. Verify each processing stage using eligible real source data.
3. Verify that quality metrics are dataset-specific and correctly measured.
4. Verify export and download behavior across supported formats.
5. Expand automated integration and end-to-end test coverage.
6. Verify production behavior across web, backend, and Android deployments.
7. Improve processing scalability for larger datasets.

The status of a feature can change as the project evolves. The code, tests, and current deployment should be checked before treating a planned capability as production-ready.

---

# 16. Future Scope

DataForge is designed to evolve beyond a standalone dataset creation platform into a larger intelligent data ecosystem.

## 16.1 Advanced Synthetic Data Generation

Potential improvements include:

- Domain-specific generation models.
- Improved feature and label coverage.
- Class imbalance handling.
- Generated-data validation.
- Real-versus-synthetic similarity analysis.
- Privacy-aware generation.
- Configurable generation strategies.

## 16.2 Community Dataset Ecosystem

Potential capabilities include:

- Public dataset discovery and sharing.
- Community-contributed datasets.
- Private and restricted datasets.
- Dataset versioning.
- Dataset quality ratings.
- Licensing and provenance information.

## 16.3 Advanced Data Intelligence

Potential capabilities include:

- Automated schema inference.
- Feature recommendations.
- Dataset profiling.
- Data drift analysis.
- Advanced quality dashboards.
- Intelligent dataset recommendations.

## 16.4 Cybersecurity Applications

A major long-term direction is to use datasets generated and managed through DataForge to support specialized cybersecurity applications.

| Proposed Application | Intended Purpose |
|---|---|
| PhishGuard | Phishing URL and email detection |
| NetGuard | Network traffic and threat analysis |
| CodeShield | Vulnerable code identification |
| ThreatGraph | Threat relationship and intelligence visualization |
| Malware Intelligence | Malware-related dataset analysis |
| User Behaviour Analytics | Detection of abnormal user activity |

These are future ecosystem directions and should not be interpreted as claims that all listed applications are currently implemented.

## 16.5 Research and Machine Learning Integration

Future work can connect DataForge datasets with:

- Machine learning experimentation.
- Model training pipelines.
- Benchmark dataset creation.
- Model evaluation.
- Reproducible research workflows.

## 16.6 Scalable Infrastructure

As usage grows, the platform can evolve towards:

- Background processing workers.
- Distributed job execution.
- Object storage.
- Improved caching.
- Scalable data processing.
- Monitoring and observability.

---

# 17. Team Members and Contributions

DataForge is a collaborative software engineering project developed by six team members. The work is divided into specialized areas, with system integration connecting the individual modules into a unified platform.

| Team Member | Roll Number | Primary Module | Responsibilities |
|---|---|---|---|
| **Abhishek Agrawal** | AD25B1002 | System Integration and Android Application | Connecting the frontend, backend, LLM, data acquisition, data engineering, and synthetic generation modules; end-to-end application integration; Android application development; mobile-backend connectivity; integration of the complete application workflow. |
| **Dipendra Vikram Singh** | CS25B1015 | Frontend and LLM Development | Frontend interface and application screens; user workflows; LLM-based natural-language requirement processing; schema mapping; structured dataset request generation. |
| **Akhand Verma** | CS25B1006 | Backend Development | FastAPI backend; REST API development; PostgreSQL integration; database migrations; authentication; backend services; API testing. |
| **Navneet Joshi** | CS25B1029 | Data Acquisition and Web Scraping | Public data source discovery; API-based data collection; web scraping; source integration; ingestion and acquisition workflows. |
| **Rhythem Goel** | AD25B1029 | Data Engineering and Data Quality | Data cleaning; preprocessing; normalization; deduplication; feature processing; validation; quality measurement; dataset preparation. |
| **Tote Harshini** | CS25B1041 | Synthetic Data Generation | Synthetic dataset generation module; generation strategies; generation workflows; generated-record validation; integration of generated records into the dataset pipeline. |

### Collaborative Development

The contribution table identifies each member's primary area of responsibility. Integration, review, testing, and collaboration can involve multiple team members. The table describes the agreed work distribution and is not intended as an audited measurement of individual commits.

---

# 18. Repository Structure

The repository contains the web application, Android application, LLM component, backend services, and project documentation.

High-level component overview:

\`\`\`text
DataForge/
│
├── Frontend/                 # React and TypeScript web application
│
├── android/                  # Kotlin Android application
│   └── app/
│
├── llm/                      # LLM and schema processing component
│
├── backend application       # FastAPI services and API modules
│
├── docs/
│   └── HANDOFF.md            # Backend API and integration documentation
│
├── .env.example              # Environment configuration template
│
└── README.md                 # Project documentation
\`\`\`

The exact source layout may evolve as modules are integrated. The current repository tree is authoritative for exact file locations.

---

# 19. Learning Outcomes and Technical Significance

The development of DataForge combines multiple areas of computer science and software engineering.

### Artificial Intelligence

- LLM integration.
- Natural-language requirement processing.
- Structured information extraction.
- Schema and feature mapping.
- Multi-provider architecture.

### Data Engineering

- Data acquisition.
- Data preprocessing.
- Data transformation.
- Duplicate detection.
- Data validation.
- Dataset quality evaluation.
- Data provenance.

### Backend Engineering

- REST API design.
- Authentication and authorization.
- Relational database modeling.
- Database migrations.
- Service-layer architecture.
- Pipeline orchestration.

### Frontend Engineering

- Component-based development.
- TypeScript application development.
- API integration.
- Application state and user workflows.
- Dashboard and management interfaces.

### Mobile Application Development

- Kotlin.
- Jetpack Compose.
- API communication.
- Authentication workflows.
- Android application packaging.

### Software Engineering

- Modular architecture.
- Version control.
- Team collaboration.
- Testing and debugging.
- Integration.
- Deployment.

The technical significance of DataForge lies in bringing AI-assisted requirement understanding, data engineering, application development, and dataset management into one extensible platform.

---

# 20. Conclusion

DataForge aims to make dataset creation more intelligent, structured, and accessible.

By combining natural-language requirement processing, data discovery, acquisition, data engineering, quality evaluation, provenance, and dataset management, the platform provides a foundation for automating a workflow that is otherwise fragmented across multiple tools.

Its modular architecture supports future expansion into advanced synthetic data generation, community dataset sharing, research workflows, and specialized AI applications.

The long-term vision is to establish DataForge as an integrated data ecosystem in which high-quality, traceable datasets can support research, machine learning, and real-world cybersecurity solutions.

**DataForge — From Natural Language to Intelligent Data.**

---

# 21. Project Links

| Resource | Link |
|---|---|
| GitHub Repository | [DataForge](https://github.com/agrawalabhi881-a11y/DataForge) |
| Live Web Platform | [Open DataForge](https://data-forge-nine-gamma.vercel.app) |
| Backend Service | [Railway Backend](https://dataforge-production-fa03cb88.up.railway.app) |
| API Documentation | [Swagger UI](https://dataforge-production-fa03cb88.up.railway.app/docs) |
| Android APK | [Download v1.0.0](https://github.com/agrawalabhi881-a11y/DataForge/releases/download/v1.0.0/DataForge-Smart-Data-Generator.apk) |
| Android Releases | [GitHub Releases](https://github.com/agrawalabhi881-a11y/DataForge/releases) |

---

# 22. License and Usage

Please refer to the repository's \`LICENSE\` file for the applicable licensing terms.

External datasets, APIs, and source material remain subject to their respective licenses, terms of use, attribution requirements, and applicable laws.

For development, collaboration, bug reports, and project-related discussions, use the GitHub repository and its issue-tracking facilities.
