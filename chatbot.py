"""NextLeap Chatbot — answers queries using scraped website content."""

import json
import os
import re

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

DATA_FILE = "scraped_data.json"


class NextLeapChatbot:
    def __init__(self, data_path: str = DATA_FILE):
        self.pages = []
        self.chunks = []       # list of text chunks
        self.chunk_meta = []   # metadata for each chunk (url, title)
        self.vectorizer = None
        self.tfidf_matrix = None
        self._load_and_index(data_path)

    def _load_and_index(self, data_path: str):
        if not os.path.exists(data_path):
            raise FileNotFoundError(
                f"{data_path} not found. Run `python scraper.py` first."
            )

        with open(data_path, "r", encoding="utf-8") as f:
            self.pages = json.load(f)

        # Build chunks from pages
        for page in self.pages:
            page_chunks = self._split_into_chunks(page["content"], max_len=500)
            for chunk in page_chunks:
                self.chunks.append(chunk)
                self.chunk_meta.append({
                    "url": page["url"],
                    "title": page["title"],
                    "headings": page.get("headings", []),
                    "meta_description": page.get("meta_description", ""),
                })

        # Also add title + meta + headings as a summary chunk per page
        for page in self.pages:
            summary = f"{page['title']}. {page.get('meta_description', '')}. "
            summary += ". ".join(page.get("headings", []))
            self.chunks.append(summary)
            self.chunk_meta.append({
                "url": page["url"],
                "title": page["title"],
                "headings": page.get("headings", []),
                "meta_description": page.get("meta_description", ""),
            })

        # Build TF-IDF index
        self.vectorizer = TfidfVectorizer(
            stop_words="english",
            max_features=10000,
            ngram_range=(1, 2),
        )
        self.tfidf_matrix = self.vectorizer.fit_transform(self.chunks)
        print(f"Indexed {len(self.chunks)} chunks from {len(self.pages)} pages.")

    @staticmethod
    def _split_into_chunks(text: str, max_len: int = 500) -> list:
        """Split text into chunks of roughly max_len words."""
        words = text.split()
        chunks = []
        for i in range(0, len(words), max_len):
            chunk = " ".join(words[i : i + max_len])
            if len(chunk.strip()) > 20:
                chunks.append(chunk)
        return chunks if chunks else [text]

    def search(self, query: str, top_k: int = 5) -> list:
        """Find the most relevant chunks for a query."""
        query_vec = self.vectorizer.transform([query])
        scores = cosine_similarity(query_vec, self.tfidf_matrix).flatten()
        top_indices = np.argsort(scores)[::-1][:top_k]

        results = []
        seen_urls = set()
        for idx in top_indices:
            if scores[idx] < 0.01:
                continue
            meta = self.chunk_meta[idx]
            results.append({
                "score": float(scores[idx]),
                "text": self.chunks[idx][:1500],
                "url": meta["url"],
                "title": meta["title"],
            })
            seen_urls.add(meta["url"])
        return results

    def answer(self, query: str) -> str:
        """Generate an answer for the user query based on scraped content."""
        results = self.search(query, top_k=5)

        if not results:
            return (
                "I couldn't find any relevant information on NextLeap's website "
                "for your query. Try rephrasing or ask about their courses, "
                "fees, curriculum, placements, or other offerings."
            )

        # Build answer from top results
        answer_parts = []
        answer_parts.append(f"Based on information from NextLeap's website:\n")

        sources = set()
        for i, r in enumerate(results):
            # Trim chunk to most relevant portion
            text = r["text"].strip()
            # Clean up repeated whitespace
            text = re.sub(r"\s+", " ", text)
            if len(text) > 600:
                text = text[:600] + "..."
            answer_parts.append(f"**{r['title']}**\n{text}\n")
            sources.add(r["url"])

        answer_parts.append("\n**Sources:**")
        for url in sources:
            answer_parts.append(f"- {url}")

        return "\n".join(answer_parts)
