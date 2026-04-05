# Content Assistant Directive

**Goal**: Read existing files and assist in creating new content (emails, docs, sheets).

**Inputs**:
- Action: `read`, `write_email`, `write_doc`, `write_sheet`
- Source File: Path to input file (for reading/context)
- Target Content/Prompt: Description of what to write
- Output Path: Where to save the drafted file

**Tools**:
- `execution/content_utils.py`: Utility script for file I/O and generation.

**Workflow**:

1.  **Read File**
    - Command: `python execution/content_utils.py --action read --file [PATH]`
    - Output: Extracted text/data printed to stdout (or saved to tmp).

2.  **Generate Document**
    - Command: `python execution/content_utils.py --action write_doc --content "Text content..." --output [PATH]`
    - Logic: Creates a `.docx` file with the provided text.

3.  **Generate Spreadsheet**
    - Command: `python execution/content_utils.py --action write_sheet --data "[JSON_DATA]" --output [PATH]`
    - Logic: Creates an `.xlsx` file from a JSON list of lists (rows).

**Supported Formats**:
- Read: `.docx`, `.pdf`, `.txt`, `.xlsx`, `.csv`
- Write: `.docx`, `.xlsx`, `.txt`

**Edge Cases**:
- **PDF encryption**: Will fail if password protected.
- **Complex formatting**: Reading extracts raw text only; writing supports basic text paragraphs (no fancy styling).
