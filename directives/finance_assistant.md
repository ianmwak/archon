# Finance Assistant Directive (CSV Edition)

**Goal**: Manage personal finances by parsing **CSV bank statements** found in emails (or manually placed), storing them locally, and visualizing them in a web dashboard.

**Data Flow**:
1.  **Input**: CSV Files from Bank (e.g., Chase, Wells Fargo).
    *   Source 1: User manually drops files into `C:\Users\themo\OneDrive\Documents\money`.
    *   Source 2: Assistant finds emails with CSV attachments and saves them to the folder.
2.  **Storage**: SQLite Database (`data/finance.db`).
3.  **Visualization**: Local Web Dashboard (Flask + Chart.js).

**Directory Structure**:
-   `C:\Users\themo\OneDrive\Documents\money`: **Hot Folder** for new CSVs.
-   `data/finance.db`: Relational data.

**Tools**:
-   `execution/finance_manager.py`: Handles CSV parsing and Database insertion.
-   `execution/email_scanner.py`: (New) Scans inbox for CSV attachments.
-   `execution/dashboard.py`: (New) Flask app for UI.

**Workflow**:
1.  **Ingest**:
    *   Run `python execution/finance_manager.py --import`
    *   Scans `.../money` folder.
    *   Parses every `*.csv` file.
    *    Deduplicates based on (Date, Description, Amount).
    *   Moves processed CSVs to `.../money/processed`.
2.  **View**:
    *   Run `python execution/dashboard.py`
    *   Opens `http://localhost:5000` showing spending breakdown.

**CSV Format Assumptions**:
*   Headers usually include: `Date`, `Description`, `Amount`, `Category` (optional).
*   If `Category` is missing, the system should allow manual or rule-based categorization later (optional future feature).
