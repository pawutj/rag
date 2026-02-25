"""
Data Upload Script for Legal RAG System
สคริปต์สำหรับผู้สอน Workshop - อัปโหลดข้อมูลกฎหมายไป Supabase

สคริปต์นี้จะ:
1. อ่านไฟล์ PDF จาก data/laws/
2. แยกข้อความและแบ่งเป็น chunks
3. สร้าง embeddings ด้วย OpenAI
4. อัปโหลดไป Supabase vector database
"""

import os
import sys
from pathlib import Path
from PyPDF2 import PdfReader
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_openai import OpenAIEmbeddings
from supabase import create_client, Client
from dotenv import load_dotenv
import json
from typing import List, Dict

# โหลด environment variables
load_dotenv()

# สี ANSI สำหรับ terminal output
GREEN = '\033[92m'
BLUE = '\033[94m'
YELLOW = '\033[93m'
RED = '\033[91m'
RESET = '\033[0m'
BOLD = '\033[1m'

def print_header(text: str):
    """พิมพ์หัวข้อแบบมีสี"""
    print(f"\n{BOLD}{BLUE}{'='*60}{RESET}")
    print(f"{BOLD}{BLUE}{text}{RESET}")
    print(f"{BOLD}{BLUE}{'='*60}{RESET}\n")

def print_success(text: str):
    """พิมพ์ข้อความสำเร็จ"""
    print(f"{GREEN}✓ {text}{RESET}")

def print_error(text: str):
    """พิมพ์ข้อความ error"""
    print(f"{RED}✗ {text}{RESET}")

def print_info(text: str):
    """พิมพ์ข้อความ info"""
    print(f"{YELLOW}ℹ {text}{RESET}")

# ตรวจสอบ required environment variables
required_vars = ["SUPABASE_URL", "SUPABASE_KEY", "OPENAI_API_KEY"]
missing_vars = [var for var in required_vars if not os.getenv(var)]

if missing_vars:
    print_error(f"Missing environment variables: {', '.join(missing_vars)}")
    print_info("Please create .env file from .env.example and fill in your credentials")
    sys.exit(1)

# Initialize Supabase client
try:
    supabase: Client = create_client(
        os.getenv("SUPABASE_URL"),
        os.getenv("SUPABASE_KEY")
    )
    print_success("Connected to Supabase")
except Exception as e:
    print_error(f"Failed to connect to Supabase: {str(e)}")
    sys.exit(1)

# Initialize OpenAI embeddings
try:
    embeddings = OpenAIEmbeddings(
        openai_api_key=os.getenv("OPENAI_API_KEY"),
        model=os.getenv("EMBEDDING_MODEL", "text-embedding-ada-002")
    )
    print_success("Connected to OpenAI")
except Exception as e:
    print_error(f"Failed to initialize OpenAI: {str(e)}")
    sys.exit(1)


def extract_text_from_pdf(pdf_path: Path) -> str:
    """
    แยกข้อความจาก PDF

    Args:
        pdf_path: Path to PDF file

    Returns:
        Extracted text from PDF
    """
    print_info(f"Reading PDF: {pdf_path.name}")

    try:
        reader = PdfReader(str(pdf_path))
        text = ""
        total_pages = len(reader.pages)

        for i, page in enumerate(reader.pages, 1):
            page_text = page.extract_text()
            text += page_text
            print(f"   Page {i}/{total_pages} extracted", end='\r')

        print()  # New line after progress
        print_success(f"Extracted {len(text):,} characters from {total_pages} pages")
        return text

    except Exception as e:
        print_error(f"Failed to read PDF: {str(e)}")
        raise


def chunk_text(text: str, chunk_size: int = 1000, chunk_overlap: int = 200) -> List[str]:
    """
    แบ่งข้อความเป็น chunks ด้วย RecursiveCharacterTextSplitter

    Args:
        text: Full text to split
        chunk_size: Maximum size of each chunk
        chunk_overlap: Overlap between chunks

    Returns:
        List of text chunks
    """
    print_info(f"Splitting text into chunks (size={chunk_size}, overlap={chunk_overlap})")

    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        separators=["\n\n", "\n", "มาตรา", " ", ""],
        length_function=len,
    )

    chunks = text_splitter.split_text(text)
    print_success(f"Created {len(chunks)} chunks")

    return chunks


def upload_chunks_to_supabase(chunks: List[str], metadata: Dict) -> None:
    """
    อัปโหลด chunks พร้อม embeddings ไป Supabase

    Args:
        chunks: List of text chunks
        metadata: Metadata for the document
    """
    print_header(f"Uploading {len(chunks)} chunks to Supabase")

    for i, chunk in enumerate(chunks):
        try:
            # สร้าง embedding สำหรับ chunk นี้
            print(f"[{i+1}/{len(chunks)}] Creating embedding...", end=" ", flush=True)
            embedding = embeddings.embed_query(chunk)

            # เตรียม metadata สำหรับ chunk นี้
            chunk_metadata = {
                **metadata,
                "chunk_index": i,
                "chunk_total": len(chunks),
                "chunk_length": len(chunk)
            }

            # Insert ลง Supabase
            response = supabase.table("law_documents").insert({
                "content": chunk,
                "metadata": chunk_metadata,
                "embedding": embedding
            }).execute()

            print(f"{GREEN}✓{RESET}")

        except Exception as e:
            print(f"{RED}✗{RESET}")
            print_error(f"Error uploading chunk {i+1}: {str(e)}")
            raise

    print_success(f"Successfully uploaded all {len(chunks)} chunks!")


def process_pdf(pdf_path: Path, law_name: str = None) -> None:
    """
    ประมวลผล PDF ทั้งหมด: extract → chunk → embed → upload

    Args:
        pdf_path: Path to PDF file
        law_name: Name of the law document (optional)
    """
    if not pdf_path.exists():
        print_error(f"File not found: {pdf_path}")
        sys.exit(1)

    print_header(f"Processing: {pdf_path.name}")

    # 1. Extract text from PDF
    text = extract_text_from_pdf(pdf_path)

    # 2. Chunk the text
    chunks = chunk_text(text)

    # 3. Prepare metadata
    metadata = {
        "source": pdf_path.name,
        "type": "law_document",
        "law_name": law_name or pdf_path.stem,
        "file_path": str(pdf_path)
    }

    print_info("Metadata:")
    for key, value in metadata.items():
        print(f"   {key}: {value}")

    # 4. Upload to Supabase
    upload_chunks_to_supabase(chunks, metadata)

    print_header(f"✅ Completed: {pdf_path.name}")


def main():
    """Main function to process all PDFs"""
    print_header("Legal RAG Data Upload Script")
    print_info("This script will upload law documents to Supabase")

    # ค้นหา PDF files ใน data/laws/
    data_dir = Path("data/laws")

    if not data_dir.exists():
        print_error(f"Directory not found: {data_dir}")
        print_info("Please create data/laws/ directory and add PDF files")
        sys.exit(1)

    pdf_files = list(data_dir.glob("*.pdf"))

    if not pdf_files:
        print_error(f"No PDF files found in {data_dir}")
        print_info("Please add PDF files to data/laws/ directory")
        sys.exit(1)

    print_success(f"Found {len(pdf_files)} PDF file(s):")
    for pdf_file in pdf_files:
        print(f"   - {pdf_file.name}")

    # ยืนยันก่อนดำเนินการ
    print()
    response = input(f"{YELLOW}Proceed with upload? (y/n): {RESET}").lower()
    if response != 'y':
        print_info("Upload cancelled")
        sys.exit(0)

    # ประมวลผลแต่ละไฟล์
    for pdf_file in pdf_files:
        try:
            # กำหนดชื่อกฎหมายตามชื่อไฟล์
            if "sheet" in pdf_file.stem.lower() or "ลิขสิทธิ์" in pdf_file.stem:
                law_name = "พระราชบัญญัติลิขสิทธิ์ พ.ศ. 2537"
            else:
                law_name = pdf_file.stem

            process_pdf(pdf_file, law_name)

        except Exception as e:
            print_error(f"Error processing {pdf_file.name}: {str(e)}")
            continue

    print_header("✅ All files processed successfully!")
    print_info(f"Data uploaded to: {os.getenv('SUPABASE_URL')}")
    print_info("You can now proceed with the workshop!")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print()
        print_info("Upload interrupted by user")
        sys.exit(0)
    except Exception as e:
        print_error(f"Unexpected error: {str(e)}")
        sys.exit(1)
