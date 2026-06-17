"""Retrieval over the combined NovaCell corpus (FR-2.1).

Uses TF-IDF + cosine similarity. This is deliberately a self-contained, offline,
deterministic retriever: the corpus is small (tens of short passages) and a
lexical index gives stable, debuggable scores with no model download or network
call. The interface (`Retriever.retrieve`) is what a production system would keep
even if the backend were swapped for dense embeddings.
"""

from __future__ import annotations

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from .config import Settings
from .ingest import load_corpus
from .models import Document, RetrievedSource


class Retriever:
    def __init__(self, documents: list[Document]):
        self.documents = documents
        self._index_text = [self._indexable(d) for d in documents]
        # Sublinear TF + unigrams/bigrams works well for short FAQ/ticket text.
        self._vectorizer = TfidfVectorizer(
            stop_words="english",
            ngram_range=(1, 2),
            sublinear_tf=True,
            min_df=1,
        )
        if self._index_text:
            self._matrix = self._vectorizer.fit_transform(self._index_text)
        else:
            self._matrix = None

    @staticmethod
    def _indexable(doc: Document) -> str:
        # Index the title (often the customer-facing question) plus body, and
        # repeat the category as a light topical signal.
        return f"{doc.title}\n{doc.text}\n{doc.category}"

    @classmethod
    def from_settings(cls, settings: Settings) -> "Retriever":
        return cls(load_corpus(settings))

    def retrieve(self, query: str, top_k: int = 5) -> list[RetrievedSource]:
        """Return the top_k most relevant documents with cosine scores."""
        if self._matrix is None or not query.strip():
            return []
        query_vec = self._vectorizer.transform([query])
        scores = cosine_similarity(query_vec, self._matrix)[0]
        ranked = sorted(
            zip(self.documents, scores), key=lambda pair: pair[1], reverse=True
        )
        results: list[RetrievedSource] = []
        for doc, score in ranked[:top_k]:
            if score <= 0.0:
                continue
            results.append(RetrievedSource(document=doc, score=float(score)))
        return results

    def by_id(self, doc_id: str) -> Document | None:
        for doc in self.documents:
            if doc.id == doc_id:
                return doc
        return None
