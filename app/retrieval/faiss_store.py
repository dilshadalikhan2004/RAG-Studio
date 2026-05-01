"""
Ultra-fast FAISSStore Phase 3:
- Content-based deduplication
- Multi-tier retrieval (Cache -> BM25 -> FAISS)
- SentenceTransformers (all-MiniLM-L6-v2)
"""

import faiss
import numpy as np
import pickle
import logging
import re
import hashlib
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple
from sentence_transformers import SentenceTransformer
from rank_bm25 import BM25Okapi
from app.core.config import get_settings

logger = logging.getLogger("faiss_store")

class FAISSStore:
    _model = None # Singleton model

    def __init__(self, index_path: str = "./data/faiss_index"):
        self.settings = get_settings()
        self.index_path = Path(index_path)
        
        if FAISSStore._model is None:
            logger.info("Loading SentenceTransformer (all-MiniLM-L6-v2) for the first time...")
            FAISSStore._model = SentenceTransformer('all-MiniLM-L6-v2')
        
        self.model = FAISSStore._model
        self.dimension = 384
        
        self._query_cache: Dict[str, Tuple[np.ndarray, List[Dict]]] = {}
        
        # Tracking hashes for deduplication
        self.doc_hashes: set = set()
        
        self.index = faiss.IndexHNSWFlat(self.dimension, 32)
        self.metadata: List[Dict[str, Any]] = []
        self.documents: List[str] = []
        self.bm25: Optional[BM25Okapi] = None
        
        self.index_file = self.index_path / "index.faiss"
        self.meta_file = self.index_path / "metadata.pkl"
        
        self.index_path.mkdir(parents=True, exist_ok=True)
        self._load()

    def _get_hash(self, text: str) -> str:
        return hashlib.md5(text.encode('utf-8')).hexdigest()

    def _normalize_query(self, query: str) -> str:
        return re.sub(r'[^\w\s]', '', query.lower()).strip()

    def add_documents(self, documents: List[str], metadatas: List[Dict[str, Any]]):
        if not documents: return
        
        new_docs = []
        new_meta = []
        
        for doc, meta in zip(documents, metadatas):
            d_hash = self._get_hash(doc)
            if d_hash not in self.doc_hashes:
                new_docs.append(doc)
                new_meta.append(meta)
                self.doc_hashes.add(d_hash)
        
        if not new_docs:
            logger.info("All documents are duplicates, skipping ingestion.")
            return

        embeddings = self.model.encode(new_docs, convert_to_numpy=True).astype('float32')
        self.index.add(embeddings)
        
        self.documents.extend(new_docs)
        self.metadata.extend(new_meta)
        
        tokenized_corpus = [doc.lower().split() for doc in self.documents]
        self.bm25 = BM25Okapi(tokenized_corpus)
        
        self.save()
        self._query_cache.clear()
        logger.info(f"Ingested {len(new_docs)} unique chunks.")

    async def search(self, query: str, top_k: int = 3) -> List[Dict[str, Any]]:
        norm_query = self._normalize_query(query)
        
        if norm_query in self._query_cache:
            return self._query_cache[norm_query][1]

        # 1. Semantic Search (FAISS)
        query_emb = self.model.encode([query], convert_to_numpy=True).astype('float32')
        semantic_distances, semantic_indices = self.index.search(query_emb, top_k * 2)
        
        # 2. Keyword Search (BM25)
        bm25_results = []
        if self.bm25:
            tokenized_query = query.lower().split()
            bm25_scores = self.bm25.get_scores(tokenized_query)
            top_bm25_indices = np.argsort(bm25_scores)[::-1][:top_k * 2]
            bm25_results = [
                {"idx": int(idx), "score": float(bm25_scores[idx])} 
                for idx in top_bm25_indices if bm25_scores[idx] > 0
            ]

        # 3. Hybrid Reranking (Combine indices)
        seen_indices = set()
        final_results = []
        
        # Priority 1: High BM25 scores (exact matches for names like "Dilshad")
        for res in bm25_results:
            idx = res["idx"]
            if idx not in seen_indices and len(final_results) < top_k:
                final_results.append({
                    "text": self.documents[idx],
                    "metadata": self.metadata[idx],
                    "score": res["score"],
                    "type": "keyword"
                })
                seen_indices.add(idx)

        # Priority 2: Semantic matches
        for dist, idx in zip(semantic_distances[0], semantic_indices[0]):
            if idx == -1: continue
            if idx not in seen_indices and len(final_results) < top_k:
                final_results.append({
                    "text": self.documents[idx],
                    "metadata": self.metadata[idx],
                    "score": float(dist),
                    "type": "semantic"
                })
                seen_indices.add(idx)
            
        self._query_cache[norm_query] = (query_emb, final_results)
        return final_results

    def save(self):
        faiss.write_index(self.index, str(self.index_file))
        with open(self.meta_file, "wb") as f:
            pickle.dump({
                "docs": self.documents, 
                "meta": self.metadata,
                "hashes": self.doc_hashes
            }, f)

    def _load(self):
        if self.index_file.exists() and self.meta_file.exists():
            self.index = faiss.read_index(str(self.index_file))
            with open(self.meta_file, "rb") as f:
                data = pickle.load(f)
                self.documents = data["docs"]
                self.metadata = data["meta"]
                self.doc_hashes = data.get("hashes", set())
                
                # Rebuild hashes if missing (migration)
                if not self.doc_hashes:
                    self.doc_hashes = {self._get_hash(d) for d in self.documents}
            
            if self.documents:
                tokenized_corpus = [doc.lower().split() for doc in self.documents]
                self.bm25 = BM25Okapi(tokenized_corpus)
            else:
                self.bm25 = None

    def count(self) -> int:
        return len(self.documents)

    def list_sources(self) -> List[str]:
        """Returns unique source names from metadata."""
        return list(set(m.get("source", "Unknown") for m in self.metadata))

    def delete_source(self, source_name: str) -> bool:
        """Removes all chunks for a source and rebuilds the index."""
        logger.info(f"Deleting source: {source_name}")
        
        # 1. Filter out documents and metadata
        indices_to_keep = [i for i, m in enumerate(self.metadata) if m.get("source") != source_name]
        
        if len(indices_to_keep) == len(self.metadata):
            return False # Nothing to delete

        self.documents = [self.documents[i] for i in indices_to_keep]
        self.metadata = [self.metadata[i] for i in indices_to_keep]
        self.doc_hashes = {self._get_hash(d) for d in self.documents}

        # 2. Rebuild FAISS index
        self.index = faiss.IndexHNSWFlat(self.dimension, 32)
        if self.documents:
            embeddings = self.model.encode(self.documents, convert_to_numpy=True).astype('float32')
            self.index.add(embeddings)
        
        # 3. Rebuild BM25
        if self.documents:
            tokenized_corpus = [doc.lower().split() for doc in self.documents]
            self.bm25 = BM25Okapi(tokenized_corpus)
        else:
            self.bm25 = None

        self.save()
        self._query_cache.clear()
        return True
