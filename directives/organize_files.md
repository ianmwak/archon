# Organize Files Directive

**Goal**: Organize files in a specified directory into subfolders based on file type.

**Inputs**:
- Target Directory Path (e.g., `C:\Users\themo\Downloads` or a specific OneDrive folder)

**Tools**:
- `execution/organize_local_files.py`: Scans and moves files.

**Categories & Rules**:
- **Images**: `.jpg`, `.jpeg`, `.png`, `.gif`, `.bmp`, `.svg`, `.webp`
- **Documents**: `.pdf`, `.docx`, `.doc`, `.txt`, `.rtf`, `.odt`, `.xlsx`, `.xls`, `.pptx`, `.ppt`, `.csv`
- **Audio**: `.mp3`, `.wav`, `.aac`, `.flac`, `.ogg`, `.m4a`
- **Video**: `.mp4`, `.mkv`, `.avi`, `.mov`, `.wmv`, `.flv`
- **Archives**: `.zip`, `.rar`, `.7z`, `.tar`, `.gz`
- **Executables**: `.exe`, `.msi`
- **Code**: `.py`, `.js`, `.html`, `.css`, `.java`, `.cpp`, `.c`, `.json`, `.xml`

**Workflow**:
1.  **Scan**: List all files in the target directory (non-recursive by default to avoid messing up projects).
2.  **Categorize**: Determine the destination folder for each file based on extension.
3.  **Move**: Create the destination folder if it doesn't exist, then move the file.
4.  **Log**: Record each move in `.tmp/organization_log.txt`.

**Edge Cases**:
- **Duplicate Names**: If a file with the same name exists in the destination, append a timestamp or counter (e.g., `file_1.txt`).
- **Unknown Extensions**: Leave in the root or move to a `Misc` folder (default: Leave in root).
