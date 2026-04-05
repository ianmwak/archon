import argparse
import os
import json
import logging
import pandas as pd
from docx import Document
from pypdf import PdfReader

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def read_file(file_path):
    """Reads content from various file formats."""
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"{file_path} not found.")

    ext = os.path.splitext(file_path)[1].lower()
    content = ""

    current_cwd = os.getcwd() # Debug info

    if ext == '.docx':
        doc = Document(file_path)
        content = "\n".join([para.text for para in doc.paragraphs])
        
    elif ext == '.pdf':
        reader = PdfReader(file_path)
        for page in reader.pages:
            content += page.extract_text() + "\n"
            
    elif ext in ['.xlsx', '.xls', '.csv']:
        df = None
        if ext == '.csv':
            df = pd.read_csv(file_path)
        else:
            df = pd.read_excel(file_path)
        content = df.to_string() # Convert dataframe to string representation
        
    elif ext in ['.txt', '.md', '.json', '.py', '.js']:
        with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
            content = f.read()
            
    else:
        raise ValueError(f"Unsupported file extension: {ext}")
        
    print(content) # Output to stdout for capture
    return content

def write_doc(content, output_path):
    """Writes text content to a Word document."""
    doc = Document()
    for line in content.split('\n'):
        doc.add_paragraph(line)
    doc.save(output_path)
    logger.info(f"Saved document to {output_path}")

def write_sheet(data_json, output_path):
    """Writes JSON list of lists to an Excel sheet."""
    try:
        data = json.loads(data_json)
        df = pd.DataFrame(data)
        df.to_excel(output_path, index=False, header=False) # Assuming raw data, no headers provided in simple list
        logger.info(f"Saved spreadsheet to {output_path}")
    except json.JSONDecodeError:
        logger.error("Invalid JSON data provided for sheet.")

def main():
    parser = argparse.ArgumentParser(description="Content Utility Manager")
    parser.add_argument("--action", required=True, choices=['read', 'write_doc', 'write_sheet'])
    parser.add_argument("--file", help="Input file path for reading")
    parser.add_argument("--content", help="Content string for writing doc")
    parser.add_argument("--data", help="JSON data string for writing sheet")
    parser.add_argument("--output", help="Output file path for writing")
    
    args = parser.parse_args()
    
    try:
        if args.action == 'read':
            if not args.file:
                print("Error: --file required for read")
                return
            read_file(args.file)
            
        elif args.action == 'write_doc':
            if not args.content or not args.output:
                print("Error: --content and --output required for write_doc")
                return
            write_doc(args.content, args.output)
            
        elif args.action == 'write_sheet':
            if not args.data or not args.output:
                print("Error: --data and --output required for write_sheet")
                return
            write_sheet(args.data, args.output)
            
    except Exception as e:
        logger.error(f"Error: {e}")

if __name__ == "__main__":
    main()
