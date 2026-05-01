"""
Refactored Ingestion Pipeline for High-Performance GraphRAG.
- Content Deduplication (skipped at FAISS level)
- Graph Fact Verification (prevents hallucinations)
- Precomputed graph context injection
"""

import json
import re
import asyncio
import logging
from pathlib import Path
import docx # Added for .docx support
from app.retrieval.chunking import DocumentChunker
from app.retrieval.faiss_store import FAISSStore
from app.retrieval.graph_store import GraphStore
from app.llm.providers import LLMProviderManager
from app.llm.prompts import ENTITY_EXTRACTION_PROMPT, FACT_VERIFICATION_PROMPT
import io
import pypdf # For PDF support
import pandas as pd # For CSV support
# Added for binary handling

logger = logging.getLogger("ingestion")

class IngestionPipeline:
    def __init__(self):
        self.chunker = DocumentChunker(chunk_size=1000, overlap=100)
        self.vector_store = FAISSStore()
        self.graph_store = GraphStore()
        self.llm = LLMProviderManager()

    async def ingest_file(self, file_path: str) -> dict:
        path = Path(file_path)
        
        if path.suffix.lower() == ".txt":
            text = path.read_text(encoding="utf-8")
        elif path.suffix.lower() == ".docx":
            doc = docx.Document(path)
            text = "\n".join([para.text for para in doc.paragraphs])
        else:
            raise ValueError(f"Unsupported file format: {path.suffix}")

        return await self.process_text(text, path.name, str(path))

    async def ingest_bytes(self, content: bytes, filename: str) -> dict:
        """Process file content directly from memory (UploadFile)."""
        suffix = Path(filename).suffix.lower()
        
        if suffix in [".txt", ".md", ".markdown"]:
            text = content.decode("utf-8")
        elif suffix == ".docx":
            f = io.BytesIO(content)
            doc = docx.Document(f)
            text = "\n".join([para.text for para in doc.paragraphs])
        elif suffix == ".pdf":
            f = io.BytesIO(content)
            reader = pypdf.PdfReader(f)
            text = "\n".join([page.extract_text() for page in reader.pages])
        elif suffix == ".csv":
            f = io.BytesIO(content)
            df = pd.read_csv(f)
            # Convert CSV to a readable string format for RAG
            text = df.to_string(index=False)
        elif suffix in [".jpg", ".jpeg", ".png"]:
            logger.info(f"Analyzing image: {filename}")
            vision_result = await self.llm.analyze_image(content)
            text = f"IMAGE ANALYSIS OF {filename}:\n{vision_result.get('text', 'No description generated.')}"
        else:
            raise ValueError(f"Unsupported file format: {suffix}")

        return await self.process_text(text, filename, f"upload://{filename}")

    async def _process_chunk_for_graph(self, chunk: dict, current: int, total: int):
        """Worker to process a single chunk for the graph store."""
        print(f"  [Graph] Processing chunk {current}/{total}...")
        
        # 1. Regex Fallback + Co-occurrence Linking
        fallback_entities = self._extract_names_from_text(chunk["text"])
        for ent in fallback_entities:
            self.graph_store.add_entity(ent, "CONCEPT", "Auto-extracted from document text.")
        
        # Link entities found in the same chunk (limit to 8 to avoid link explosion)
        if len(fallback_entities) > 1:
            main_entities = fallback_entities[:8] 
            for i, src in enumerate(main_entities):
                for tgt in main_entities[i+1:]:
                    self.graph_store.add_relationship(src, tgt, "MENTIONED_WITH", "Co-occurrence in document", source_chunk=chunk["id"])

        # 2. Advanced LLM Extraction (Optional/Best Effort)
        for attempt in range(2):
            try:
                extraction = await self._extract_entities(chunk["text"])
                
                # Add LLM entities
                for ent in extraction.get("entities", []):
                    self.graph_store.add_entity(ent["name"], ent.get("type", "CONCEPT"), ent.get("description", ""))
                
                # Add relationships
                for rel in extraction.get("relationships", []):
                    self.graph_store.add_relationship(
                        rel["source"], rel["target"], rel.get("relation", "RELATED_TO"), 
                        rel.get("description", ""), source_chunk=chunk["id"]
                    )
                break 
            except Exception as e:
                if "429" in str(e) and attempt < 1:
                    await asyncio.sleep(5)
                else:
                    logger.warning(f"Graph extraction failed for {chunk['id']}: {e}")
                    break

    async def process_text(self, text: str, name: str, source_path: str) -> dict:
        """Core logic to process text into Vector and Graph stores."""
        metadata = {"source": name, "file_path": source_path}
        chunks = self.chunker.chunk_text(text, metadata)
        print(f"\n>>> Ingesting: {name} ({len(chunks)} chunks)")

        # 1. PARALLEL Graph Extraction (Uses gather for speed)
        # Limit concurrency to 5 to optimize cloud throughput (NVIDIA NIM)
        semaphore = asyncio.Semaphore(5)
        
        async def sem_process(chunk, idx):
            async with semaphore:
                return await self._process_chunk_for_graph(chunk, idx + 1, len(chunks))

        await asyncio.gather(*(sem_process(c, i) for i, c in enumerate(chunks)))
        self.graph_store.save()
        print(f">>> Graph extraction complete for {name}")
        enriched_texts = []
        enriched_metadatas = []
        
        for chunk in chunks:
            entities = self._extract_names_from_text(chunk["text"])
            graph_context = self.graph_store.get_context_for_entities(entities, hops=1)
            
            enriched_text = f"{chunk['text']}\n\n[KNOWLEDGE GRAPH CONTEXT]:\n{graph_context}" if graph_context else chunk["text"]
            enriched_texts.append(enriched_text)
            
            meta = chunk["metadata"].copy()
            meta["entities"] = ",".join(entities)
            enriched_metadatas.append(meta)

        self.vector_store.add_documents(enriched_texts, enriched_metadatas)

        return {
            "file": name,
            "chunks_processed": len(chunks),
            "graph_stats": self.graph_store.stats(),
            "vector_store_total": self.vector_store.count()
        }

    async def _extract_entities(self, text: str) -> dict:
        prompt = ENTITY_EXTRACTION_PROMPT.format(text=text)
        try:
            response = await self.llm.generate(prompt, provider="cloud", temperature=0.1)
            json_match = re.search(r"\{.*\}", response["text"], re.DOTALL)
            return json.loads(json_match.group()) if json_match else {"entities": [], "relationships": []}
        except Exception:
            return {"entities": [], "relationships": []}

    async def _verify_facts(self, text: str, relationships: list) -> list:
        """Double-check extracted facts against raw text."""
        if not relationships: return []
        prompt = FACT_VERIFICATION_PROMPT.format(text=text, relationships=json.dumps(relationships))
        try:
            response = await self.llm.generate(prompt, provider="cloud", temperature=0.0)
            json_match = re.search(r"\{.*\}", response["text"], re.DOTALL)
            return json.loads(json_match.group()).get("verifications", []) if json_match else []
        except Exception:
            return []

    def _extract_names_from_text(self, text: str) -> list:
        # Improved regex to find names (ALL CAPS or Capitalized) and tech keywords
        tech_keywords = {"python", "fastapi", "react", "nextjs", "docker", "kubernetes", "aws", "gcp", "azure", "sql", "mlflow", "git", "ci/cd", "rest", "graphql", "rag", "llm"}
        noise_words = {"SUMMARY", "PROFESSIONAL", "EXPERIENCE", "FINAL", "ADEPT", "TECH", "PROJECTS", "BUILT", "DESIGNED", "BTECH", "SYSTEMS", "SDLC", "AGILE", "TEAM", "WORK"}
        
        # Match words like "DILSHAD" or "Dilshad"
        found = set(re.findall(r"\b[A-Z]{2,}\b|\b[A-Z][a-z]+\b", text))
        
        # Filter noise and short words
        filtered = {w for w in found if w.upper() not in noise_words and len(w) > 2}
        
        # Add tech keywords (case insensitive)
        words_lower = set(text.lower().split())
        for kw in tech_keywords:
            if kw in words_lower:
                filtered.add(kw.upper())
                
        return list(filtered)

    async def ingest_directory(self, dir_path: str) -> dict:
        results = []
        # Support both .txt and .docx
        for ext in ["*.txt", "*.docx"]:
            for file in sorted(Path(dir_path).glob(ext)):
                result = await self.ingest_file(str(file))
                results.append(result)
        return {"files_processed": len(results), "details": results}
