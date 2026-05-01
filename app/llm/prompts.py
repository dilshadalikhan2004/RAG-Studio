"""
Structured prompts — strict grounding, chain-of-thought, and entity extraction.
"""

GROUNDED_QA_PROMPT = """You are a helpful and intelligent AI assistant. Use the provided context to answer the user's question accurately.

CONTEXT FROM YOUR DOCUMENTS:
{context}

{history}

QUESTION: {question}

INSTRUCTIONS:
1. Be direct and conversational. Do NOT start with "Based on the context" or "According to the rules". Just answer the question.
2. If the user asks "what is this" or "who is this", prioritize the information found in the most relevant [SOURCE] blocks.
3. If you can't find the answer, just say you don't know rather than making it up.
4. Mention the file name (e.g. Dilshad_Resume.pdf) if you are citing a specific fact.

ANSWER:"""


CHAIN_OF_THOUGHT_PROMPT = """You are an analytical document intelligence assistant.
Use step-by-step reasoning grounded in the provided context.

CONTEXT:
{context}

{history}

QUESTION: {question}

REASONING STEPS:
1. Identify key entities and concepts in the question.
2. Locate relevant evidence in the context.
3. Trace logical connections between evidence pieces.
4. Synthesize a grounded answer.

ANALYSIS:"""

ENTITY_EXTRACTION_PROMPT = """Extract entities and relationships from the text below.
Return valid JSON only — no markdown, no explanation.

TEXT:
{text}

Return this exact JSON structure:
{{
  "entities": [
    {{"name": "Entity Name", "type": "PERSON|ORG|TECH|CONCEPT|EVENT|LOCATION", "description": "Brief description"}}
  ],
  "relationships": [
    {{"source": "Entity A", "target": "Entity B", "relation": "VERB_PHRASE", "description": "How they relate"}}
  ]
}}

JSON:"""

FACT_VERIFICATION_PROMPT = """You are a fact-checking assistant. Your goal is to verify if the extracted relationships are DIRECTLY stated in the text provided.
DO NOT use outside knowledge. If the text doesn't say it, mark it as FALSE.

TEXT:
{text}

PROPOSED RELATIONSHIPS:
{relationships}

Rules:
1. For each relationship, respond with "TRUE" or "FALSE".
2. A relationship is FALSE if the text does not explicitly state the connection.
3. Be skeptical of common knowledge (e.g. if the text says 'Claude is an AI' but doesn't mention 'Anthropic', mark 'Claude DEVELOPED_BY Anthropic' as FALSE).

Return valid JSON only:
{{
  "verifications": [
    {{"source": "A", "target": "B", "relation": "R", "status": "TRUE|FALSE", "reason": "why"}}
  ]
}}

JSON:"""

