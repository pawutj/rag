"""
PDF to JSON Converter for Legal Documents
แปลง sheet.pdf → JSON สำหรับมาตรา 1-7

Output Format:
{
  "law_name": "พระราชบัญญัติลิขสิทธิ์ พ.ศ. 2537",
  "articles": [
    {
      "article_number": 1,
      "content": "เนื้อหาเต็มของมาตรา..."
    }
  ]
}
"""

import json
import re
from pathlib import Path
from PyPDF2 import PdfReader
from typing import List, Dict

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
            text += page_text + "\n"
            print(f"   Page {i}/{total_pages} extracted", end='\r')

        print()  # New line after progress
        print_success(f"Extracted {len(text):,} characters from {total_pages} pages")
        return text

    except Exception as e:
        print_error(f"Failed to read PDF: {str(e)}")
        raise


def extract_articles(text: str, start_article: int = 1, end_article: int = 7) -> List[Dict]:
    """
    แยกมาตราจากข้อความที่ extract มา

    Args:
        text: Full text from PDF
        start_article: เริ่มจากมาตราที่ (default: 1)
        end_article: ถึงมาตราที่ (default: 7)

    Returns:
        List of articles with article_number and content
    """
    print_info(f"Extracting articles {start_article}-{end_article}...")

    articles = []

    # แผนที่ตัวเลขไทย → อารบิก
    thai_to_arabic_map = {
        '๐': '0', '๑': '1', '๒': '2', '๓': '3', '๔': '4',
        '๕': '5', '๖': '6', '๗': '7', '๘': '8', '๙': '9'
    }

    # แผนที่ตัวเลขอารบิก → ไทย
    arabic_to_thai_map = {v: k for k, v in thai_to_arabic_map.items()}

    for article_num in range(start_article, end_article + 1):
        # สร้าง pattern ที่รองรับทั้งตัวเลขไทยและอารบิก
        thai_num = arabic_to_thai_map[str(article_num)]
        next_num = article_num + 1
        thai_next = arabic_to_thai_map.get(str(next_num), str(next_num))

        # Pattern: จับจาก "มาตรา X" ไปจนถึง "มาตรา X+1" หรือ "หมวด" หรือจบข้อความ
        # รองรับทั้งตัวเลขไทยและอารบิก
        pattern = rf'มาตรา\s*[{thai_num}{article_num}]\s+(.+?)(?=มาตรา\s*[{thai_next}{next_num}]|หมวด\s*\d+|$)'

        match = re.search(pattern, text, re.DOTALL)

        if match:
            content = match.group(1).strip()

            # ทำความสะอาดข้อความ
            # ลบ whitespace ซ้ำแต่คงไว้ขึ้นบรรทัดใหม่สำหรับข้อย่อย
            content = re.sub(r'[ \t]+', ' ', content)  # ลบ space/tab ซ้ำ
            content = re.sub(r'\n{3,}', '\n\n', content)  # ลดบรรทัดว่างซ้ำ
            content = content.strip()

            # ลบหมายเหตุท้ายหน้าถ้ามี
            content = re.sub(r'-\s*\d+\s*-\s*หมายเหตุ.+$', '', content, flags=re.DOTALL)
            content = content.strip()

            articles.append({
                "article_number": article_num,
                "content": content
            })
            print_success(f"Found Article {article_num} ({len(content)} chars)")
        else:
            print_error(f"Article {article_num} not found!")
            print_info(f"Tried pattern: มาตรา [{thai_num}{article_num}]")

    return articles


def convert_pdf_to_json(
    pdf_path: Path,
    output_path: Path,
    law_name: str = "พระราชบัญญัติลิขสิทธิ์ พ.ศ. 2537",
    start_article: int = 1,
    end_article: int = 7
) -> None:
    """
    แปลง PDF → JSON

    Args:
        pdf_path: Path to PDF file
        output_path: Path to output JSON file
        law_name: ชื่อกฎหมาย
        start_article: เริ่มจากมาตราที่
        end_article: ถึงมาตราที่
    """
    print_header(f"Converting {pdf_path.name} → JSON")

    # 1. Extract text from PDF
    text = extract_text_from_pdf(pdf_path)

    # 2. Extract articles
    articles = extract_articles(text, start_article, end_article)

    if not articles:
        print_error("No articles found!")
        return

    # 3. Create JSON structure
    data = {
        "law_name": law_name,
        "articles": articles
    }

    # 4. Write to JSON file
    print_info(f"Writing to {output_path}...")
    try:
        output_path.parent.mkdir(parents=True, exist_ok=True)

        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

        print_success(f"JSON file created: {output_path}")
        print_info(f"Total articles: {len(articles)}")

        # แสดงตัวอย่าง
        print_info("Preview:")
        print(json.dumps(data, ensure_ascii=False, indent=2)[:500] + "...")

    except Exception as e:
        print_error(f"Failed to write JSON: {str(e)}")
        raise


def main():
    """Main function"""
    print_header("PDF to JSON Converter - Legal Documents")

    # กำหนด paths
    pdf_path = Path("data/laws/sheet.pdf")
    output_path = Path("data/json/copyright_law_articles_1-7.json")

    # ตรวจสอบว่าไฟล์มีอยู่จริง
    if not pdf_path.exists():
        print_error(f"PDF file not found: {pdf_path}")
        print_info("Please make sure sheet.pdf exists in data/laws/")
        return

    # แปลง PDF → JSON
    try:
        convert_pdf_to_json(
            pdf_path=pdf_path,
            output_path=output_path,
            law_name="พระราชบัญญัติลิขสิทธิ์ พ.ศ. 2537",
            start_article=1,
            end_article=7
        )

        print_header("✅ Conversion Complete!")
        print_info(f"Output file: {output_path}")

    except Exception as e:
        print_error(f"Conversion failed: {str(e)}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
