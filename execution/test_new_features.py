import os
import shutil
import logging
from organize_local_files import organize_files
from content_utils import write_doc, read_file

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("Test")

TEST_DIR = ".tmp/test_organization"
TEST_FILE = ".tmp/test_doc.docx"

def setup_test_files():
    if os.path.exists(TEST_DIR):
        shutil.rmtree(TEST_DIR)
    os.makedirs(TEST_DIR)
    
    # Create dummy files
    with open(os.path.join(TEST_DIR, "image.jpg"), "w") as f: f.write("img")
    with open(os.path.join(TEST_DIR, "doc.txt"), "w") as f: f.write("text")
    with open(os.path.join(TEST_DIR, "code.py"), "w") as f: f.write("print('hello')")
    
    logger.info("Created test files.")

def test_organization():
    logger.info("Testing Organization...")
    organize_files(TEST_DIR)
    
    # Verify moves
    assert os.path.exists(os.path.join(TEST_DIR, "Images", "image.jpg"))
    assert os.path.exists(os.path.join(TEST_DIR, "Documents", "doc.txt"))
    assert os.path.exists(os.path.join(TEST_DIR, "Code", "code.py"))
    logger.info("Organization Test Passed!")

def test_content_utils():
    logger.info("Testing Content Utils...")
    
    # Test Write
    content = "Hello, this is a test document."
    write_doc(content, TEST_FILE)
    assert os.path.exists(TEST_FILE)
    
    # Test Read
    read_content = read_file(TEST_FILE).strip()
    assert read_content == content
    logger.info("Content Utils Test Passed!")

if __name__ == "__main__":
    setup_test_files()
    test_organization()
    test_content_utils()
    
    # Cleanup
    # shutil.rmtree(TEST_DIR)
    # os.remove(TEST_FILE)
    logger.info("All tests passed.")
