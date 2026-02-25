# Legal Chatbot Workshop - LINE + n8n + RAG + Supabase

แชทบอทสำหรับถามตอบกฎหมายบน LINE โดยใช้ RAG (Retrieval-Augmented Generation) เพื่อค้นหาและอ้างอิงมาตราที่เกี่ยวข้อง

## 🎯 วัตถุประสงค์

โปรเจกต์นี้ออกแบบมาเพื่อเป็น **Workshop / Tutorial** สำหรับสอนการสร้างแชทบอท AI ที่สามารถตอบคำถามเกี่ยวกับกฎหมายไทย (พระราชบัญญัติลิขสิทธิ์) โดยใช้:

- **LINE Messaging API** - แพลตฟอร์มแชทบอท
- **n8n** - เครื่องมือ workflow automation สำหรับประสานงานระบบ
- **Supabase (pgvector)** - Vector database สำหรับ semantic search
- **OpenAI** - Embeddings และ LLM

## 🏗️ สถาปัตยกรรมระบบ

```
ผู้ใช้ (LINE App)
    ↓
LINE Messaging API (Webhook)
    ↓
n8n Workflow
    ↓
├─→ Supabase Vector DB (ค้นหามาตราที่เกี่ยวข้อง)
├─→ OpenAI API (สร้างคำตอบ)
└─→ LINE Reply API (ส่งคำตอบกลับ)
```

## 📁 โครงสร้างโปรเจกต์

```
rag/
├── data/
│   └── laws/           # เอกสารกฎหมาย (PDF)
│       └── sheet.pdf   # พระราชบัญญัติลิขสิทธิ์ พ.ศ. 2537
├── scripts/
│   └── pdf_to_chunks.py    # สคริปต์แปลง PDF → chunks → Supabase
├── workflows/
│   └── (n8n workflow JSON files)
├── .env.example        # ตัวอย่างไฟล์ environment variables
├── requirements.txt    # Python dependencies
└── README.md          # เอกสารนี้
```

## 🚀 Quick Start

### 1. ติดตั้ง Dependencies

```bash
# สร้าง virtual environment
python -m venv venv

# เปิดใช้งาน virtual environment
# Windows:
venv\Scripts\activate
# Linux/Mac:
source venv/bin/activate

# ติดตั้ง packages
pip install -r requirements.txt
```

### 2. ตั้งค่า Environment Variables

```bash
# คัดลอกไฟล์ตัวอย่าง
cp .env.example .env

# แก้ไขไฟล์ .env และใส่ API keys
```

### 3. ตั้งค่า Supabase

1. สร้าง Project ที่ [supabase.com](https://supabase.com)
2. เปิด SQL Editor และรัน:

```sql
-- Enable pgvector extension
create extension if not exists vector;

-- Create table for law documents
create table law_documents (
  id bigserial primary key,
  content text not null,
  metadata jsonb,
  embedding vector(1536),
  created_at timestamp with time zone default now()
);

-- Create index for vector similarity search
create index on law_documents
using ivfflat (embedding vector_cosine_ops)
with (lists = 100);

-- Create function for similarity search
create or replace function match_law_documents (
  query_embedding vector(1536),
  match_threshold float,
  match_count int
)
returns table (
  id bigint,
  content text,
  metadata jsonb,
  similarity float
)
language sql stable
as $$
  select
    law_documents.id,
    law_documents.content,
    law_documents.metadata,
    1 - (law_documents.embedding <=> query_embedding) as similarity
  from law_documents
  where 1 - (law_documents.embedding <=> query_embedding) > match_threshold
  order by similarity desc
  limit match_count;
$$;
```

### 4. อัปโหลดข้อมูลกฎหมาย

```bash
# รันสคริปต์เพื่อ process PDF และอัปโหลดไป Supabase
python scripts/pdf_to_chunks.py
```

### 5. ตั้งค่า LINE Official Account

1. ไปที่ [LINE Developers Console](https://developers.line.biz/console/)
2. สร้าง Provider และ Messaging API Channel
3. คัดลอก Channel Access Token และ Channel Secret ใส่ในไฟล์ `.env`

### 6. ตั้งค่า n8n

```bash
# ติดตั้ง n8n (เลือกวิธีใดวิธีหนึ่ง)
npm install -g n8n
# หรือ
docker run -it --rm --name n8n -p 5678:5678 -v ~/.n8n:/home/node/.n8n n8nio/n8n

# เริ่ม n8n
n8n start
```

จากนั้นนำเข้า workflow จากแผนการ (ดูรายละเอียดใน [plan file](C:\Users\astralaria\.claude\plans\rustling-moseying-adleman.md))

## 📚 Workshop Guide

เอกสารแผนการสอน Workshop แบบละเอียด (5 phases, ~2.5-3 ชั่วโมง) อย่เป็นไฟล์:
- [Workshop Plan](C:\Users\astralaria\.claude\plans\rustling-moseying-adleman.md)

### Phase Overview

1. **Phase 1** (15-20 นาที): ตั้งค่า LINE Official Account
2. **Phase 2** (20-30 นาที): ตั้งค่า Supabase Vector Database
3. **Phase 3** (30-45 นาที): เตรียมข้อมูลกฎหมาย
4. **Phase 4** (45-60 นาที): สร้าง n8n Workflow
5. **Phase 5** (15-30 นาที): ทดสอบและแก้ไข

## 🔧 การใช้งาน

### รันสคริปต์ประมวลผล PDF

```bash
# Process ไฟล์ PDF ทั้งหมดใน data/laws/
python scripts/pdf_to_chunks.py
```

### ทดสอบ Vector Search

```sql
-- ทดสอบดูข้อมูลที่อัปโหลด
SELECT content, metadata
FROM law_documents
LIMIT 5;

-- ทดสอบค้นหาด้วย similarity (ต้องใส่ embedding vector จริง)
SELECT content, metadata, similarity
FROM match_law_documents(
  '[embedding_vector_here]'::vector,
  0.7,
  3
);
```

## 🧪 ตัวอย่างการทดสอบ

ส่งข้อความถาม LINE Bot:

- "ลิขสิทธิ์คืออะไร" → คาดว่าได้คำตอบอ้างอิง มาตรา 4
- "ใครเป็นเจ้าของลิขสิทธิ์" → คาดว่าได้คำตอบอ้างอิง มาตรา 8
- "การละเมิดลิขสิทธิ์มีโทษอย่างไร" → คาดว่าได้คำตอบอ้างอิงมาตราที่เกี่ยวข้อง

## 🛠️ Technology Stack

- **Python 3.8+** - ภาษาสำหรับ data processing
- **PyPDF2** - อ่านไฟล์ PDF
- **LangChain** - Text splitting และ embeddings
- **OpenAI API** - Embeddings (text-embedding-ada-002) และ LLM (GPT-3.5-turbo)
- **Supabase** - PostgreSQL + pgvector extension
- **n8n** - Workflow automation
- **LINE Messaging API** - แพลตฟอร์มแชทบอท

## 📖 Key Concepts

### RAG (Retrieval-Augmented Generation)

```
1. Query → สร้าง embedding สำหรับคำถาม
2. Search → ค้นหาเอกสารที่เกี่ยวข้องด้วย vector similarity
3. Context → นำเอกสารที่เจอมาสร้าง context
4. Generate → ใช้ LLM สร้างคำตอบจาก context
5. Answer → ส่งคำตอบกลับพร้อมอ้างอิง
```

### Vector Similarity Search

- ใช้ **cosine similarity** เปรียบเทียบ embeddings
- **IVFFlat index** เพื่อเพิ่มความเร็วในการค้นหา
- **Threshold** (0.7) กรองเอกสารที่เกี่ยวข้องเท่านั้น

## 🎓 Learning Outcomes

Workshop นี้สอน:

- ✅ การใช้ LINE Messaging API
- ✅ RAG pattern สำหรับ AI chatbot
- ✅ Vector database และ semantic search
- ✅ n8n workflow automation
- ✅ การทำงานกับ embeddings และ LLM
- ✅ การ integrate หลายระบบเข้าด้วยกัน

## 🚀 Next Steps

หลังจาก Workshop สามารถพัฒนาต่อได้:

1. **เพิ่มฟีเจอร์**: แสดงภาพ/ตารางประกอบคำตอบ
2. **Multi-turn conversation**: เก็บประวัติการสนทนา
3. **Analytics**: วิเคราะห์คำถามยอดนิยม
4. **Deploy to cloud**: Railway, Render, หรือ cloud provider อื่นๆ
5. **เพิ่มกฎหมายอื่นๆ**: นำเอกสารกฎหมายตัวอื่นมาเพิ่ม

## 📝 License

โปรเจกต์นี้สร้างขึ้นเพื่อการศึกษา สามารถนำไปใช้และปรับแต่งได้ตามต้องการ

## 🤝 Contributing

ยินดีรับ feedback และ contribution ทุกรูปแบบ!

---

สร้างด้วย ❤️ สำหรับ Workshop การสร้าง AI Legal Chatbot