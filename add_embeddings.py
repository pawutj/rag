import json
import google.generativeai as genai
from pathlib import Path

# Configure API
genai.configure(api_key="YOUR_API_KEY")  # Replace with your actual API key

def add_embeddings_to_json(input_file: str, output_file: str = None):
    """Add embeddings to each article in the copyright law JSON file."""

    # Read JSON file
    with open(input_file, 'r', encoding='utf-8') as f:
        data = json.load(f)

    # Generate embeddings for each article
    for article in data['articles']:
        text = article['content']

        # Generate embedding using Google's text-embedding-004
        result = genai.embed_content(
            model="models/text-embedding-004",
            content=text,
            task_type="retrieval_document"
        )

        # Add embeddings to article
        article['embeddings'] = result['embedding']

    # Write updated JSON
    output_path = output_file or input_file
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    print(f"✅ Added embeddings to {len(data['articles'])} articles")
    print(f"📝 Saved to: {output_path}")

if __name__ == "__main__":
    add_embeddings_to_json(
        input_file="data/json/copyright_law_articles_1-7.json"
    )
