# Manage Cloud Files Directive

**Goal**: Manage files across multiple Google Drive accounts. List files, download specific files or folders, and maintain synchronization.

**Inputs**:
- Account Name (must match `config.json`, e.g., 'personal', 'work')
- Action: `list`, `download_file`, `download_folder`
- Target ID (File/Folder ID from Drive)
- Destination Path (for downloads)

**Configuration**:
- `execution/config.json`: Defines accounts and their token files.
- `credentials.json`: OAuth Client Secret (required for initial auth).

**Tools**:
- `execution/google_drive_manager.py`: Main script for Drive interactions.

**Workflow**:

1.  **List Files**
    - Command: `python execution/google_drive_manager.py --action list --account [NAME] --query "name contains 'Project'"`
    - Output: JSON list of files matching query.

2.  **Download Specific File**
    - Command: `python execution/google_drive_manager.py --action download_file --account [NAME] --file_id [ID] --dest [PATH]`
    - Logic: Downloads file to `PATH`. Auto-resolves MIME types for Google Docs (export to PDF/Docx).

3.  **Download Folder (Recursive)**
    - Command: `python execution/google_drive_manager.py --action download_folder --account [NAME] --folder_id [ID] --dest [DIR]`
    - Logic: Recursively traverses folder structure and downloads all contents to local `DIR`.

**MIME Type Handling (Exports)**:
- Google Docs -> `.docx`
- Google Sheets -> `.xlsx`
- Google Slides -> `.pdf` (or `.pptx` if preferred)

**Edge Cases**:
- **Auth**: Triggers browser flow if token is expired/missing.
- **Large Files**: Stream download to avoid memory issues.
