"""
PDF to Chunks Script for Legal RAG System
แปลงเอกสาร PDF เป็น text chunks และอัปโหลดไป Supabase พร้อม embeddings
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

# โหลด environment variables
load_dotenv()

# ตรวจสอบ required environment variables
required_vars = ["SUPABASE_URL", "SUPABASE_KEY", "OPENAI_API_KEY"]
missing_vars = [var for var in required_vars if not os.getenv(var)]
if missing_vars:
    print(f"❌ Error: Missing environment variables: {', '.join(missing_vars)}")
    print("Please create .env file from .env.example and fill in your credentials")
    sys.exit(1)

# Initialize Supabase client
supabase: Client = create_client(
    os.getenv("SUPABASE_URL"),
    os.getenv("SUPABASE_KEY")
)

# Initialize OpenAI embeddings
embeddings = OpenAIEmbeddings(
    openai_api_key=os.getenv("OPENAI_API_KEY"),
    model=os.getenv("EMBEDDING_MODEL", "text-embedding-ada-002")
)


def extract_text_from_pdf(pdf_path: Path) -> str:
    """
    แยกข้อความจาก PDF

    Args:
        pdf_path: Path to PDF file

    Returns:
        Extracted text from PDF
    """
    print(f"📄 Reading PDF: {pdf_path.name}")
    reader = PdfReader(str(pdf_path))
    text = ""

    for i, page in enumerate(reader.pages, 1):
        page_text = page.extract_text()
        text += page_text
        print(f"   Page {i}/{len(reader.pages)} extracted")

    print(f"✓ Total {len(text)} characters extracted")
    return text


def chunk_text(text: str, chunk_size: int = 1000, chunk_overlap: int = 200) -> list[str]:
    """
    แบ่งข้อความเป็น chunks ด้วย RecursiveCharacterTextSplitter

    Args:
        text: Full text to split
        chunk_size: Maximum size of each chunk
        chunk_overlap: Overlap between chunks

    Returns:
        List of text chunks
    """
    print(f"\n📝 Splitting text into chunks...")
    print(f"   Chunk size: {chunk_size}")
    print(f"   Chunk overlap: {chunk_overlap}")

    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        separators=["\n\n", "\n", "มาตรา", " ", ""],
        length_function=len,
    )

    chunks = text_splitter.split_text(text)
    print(f"✓ Created {len(chunks)} chunks")

    return chunks


def upload_chunks_to_supabase(chunks: list[str], metadata: dict) -> None:
    """
    อัปโหลด chunks พร้อม embeddings ไป Supabase

    Args:
        chunks: List of text chunks
        metadata: Metadata for the document
    """
    print(f"\n🚀 Uploading {len(chunks)} chunks to Supabase...")

    for i, chunk in enumerate(chunks):
        try:
            # สร้าง embedding สำหรับ chunk นี้
            print(f"   [{i+1}/{len(chunks)}] Creating embedding...", end=" ")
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

            print(f"✓ Uploaded")

        except Exception as e:
            print(f"❌ Error uploading chunk {i+1}: {str(e)}")
            raise

    print(f"\n✅ Successfully uploaded all {len(chunks)} chunks!")


def process_pdf(pdf_path: Path, law_name: str = None) -> None:
    """
    ประมวลผล PDF ทั้งหมด: extract → chunk → embed → upload

    Args:
        pdf_path: Path to PDF file
        law_name: Name of the law document (optional)
    """
    if not pdf_path.exists():
        print(f"❌ Error: File not found: {pdf_path}")
        sys.exit(1)

    print(f"\n{'='*60}")
    print(f"Processing: {pdf_path.name}")
    print(f"{'='*60}\n")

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

    print(f"\n📋 Metadata:")
    for key, value in metadata.items():
        print(f"   {key}: {value}")

    # 4. Upload to Supabase
    upload_chunks_to_supabase(chunks, metadata)

    print(f"\n{'='*60}")
    print(f"✅ Completed processing: {pdf_path.name}")
    print(f"{'='*60}\n")


def main():
    """Main function to process all PDFs"""
    # ค้นหา PDF files ใน data/laws/
    data_dir = Path("data/laws")

    if not data_dir.exists():
        print(f"❌ Error: Directory not found: {data_dir}")
        print("Please create data/laws/ directory and add PDF files")
        sys.exit(1)

    pdf_files = list(data_dir.glob("*.pdf"))

    if not pdf_files:
        print(f"❌ Error: No PDF files found in {data_dir}")
        print("Please add PDF files to data/laws/ directory")
        sys.exit(1)

    print(f"\n🔍 Found {len(pdf_files)} PDF file(s):")
    for pdf_file in pdf_files:
        print(f"   - {pdf_file.name}")

    # ประมวลผลแต่ละไฟล์
    for pdf_file in pdf_files:
        try:
            # กำหนดชื่อกฎหมายตามชื่อไฟล์
            law_name = "พระราชบัญญัติลิขสิทธิ์ พ.ศ. 2537" if "sheet" in pdf_file.stem.lower() else pdf_file.stem
            process_pdf(pdf_file, law_name)
        except Exception as e:
            print(f"❌ Error processing {pdf_file.name}: {str(e)}")
            continue

    print("\n✅ All files processed successfully!")


if __name__ == "__main__":
    main()
