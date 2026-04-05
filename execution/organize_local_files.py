import os
import shutil
import pathlib
import datetime
import argparse
import logging

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(".tmp/organization_log.txt"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

DIRECTIVES = {
    "Images": [".jpg", ".jpeg", ".png", ".gif", ".bmp", ".svg", ".webp"],
    "Documents": [".pdf", ".docx", ".doc", ".txt", ".rtf", ".odt", ".xlsx", ".xls", ".pptx", ".ppt", ".csv", ".md"],
    "Audio": [".mp3", ".wav", ".aac", ".flac", ".ogg", ".m4a"],
    "Video": [".mp4", ".mkv", ".avi", ".mov", ".wmv", ".flv"],
    "Archives": [".zip", ".rar", ".7z", ".tar", ".gz"],
    "Executables": [".exe", ".msi"],
    "Code": [".py", ".js", ".html", ".css", ".java", ".cpp", ".c", ".json", ".xml", ".yaml", ".yml"]
}

def get_category(extension):
    """Returns the category for a given extension."""
    ext = extension.lower()
    for category, extensions in DIRECTIVES.items():
        if ext in extensions:
            return category
    return None

def get_unique_filename(destination_folder, filename):
    """Generates a unique filename if the file already exists."""
    base_name = pathlib.Path(filename).stem
    extension = pathlib.Path(filename).suffix
    counter = 1
    new_filename = filename
    
    while (destination_folder / new_filename).exists():
        new_filename = f"{base_name}_{counter}{extension}"
        counter += 1
        
    return new_filename

def organize_files(target_dir):
    """Organizes files in the target directory."""
    target_path = pathlib.Path(target_dir)
    
    if not target_path.exists():
        logger.error(f"Target directory {target_dir} does not exist.")
        return

    logger.info(f"Scanning directory: {target_dir}")
    
    files_moved = 0
    
    for item in target_path.iterdir():
        if item.is_file():
            # Skip hidden files and the script itself if it were here
            if item.name.startswith('.'):
                continue
                
            category = get_category(item.suffix)
            if category:
                dest_folder = target_path / category
                dest_folder.mkdir(exist_ok=True)
                
                new_filename = get_unique_filename(dest_folder, item.name)
                dest_path = dest_folder / new_filename
                
                try:
                    shutil.move(str(item), str(dest_path))
                    logger.info(f"Moved: {item.name} -> {category}/{new_filename}")
                    files_moved += 1
                except Exception as e:
                    logger.error(f"Failed to move {item.name}: {e}")
            else:
                logger.debug(f"Skipping {item.name} (Unknown category)")
                
    logger.info(f"Organization complete. Moved {files_moved} files.")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Organize files by extension.")
    parser.add_argument("directory", help="The directory to organize")
    args = parser.parse_args()
    
    organize_files(args.directory)
