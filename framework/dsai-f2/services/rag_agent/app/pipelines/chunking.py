import re
import numpy as np

def semantic_chunk_text(
    text: str,
    embedder,
    max_chunk_size: int = 500,
    similarity_threshold: float = 0.75
) -> list:
    """
    Create semantically coherent chunks using embeddings
    """

    sentences = split_into_sentences(text)

    if not sentences:
        return []

    # Embed all sentences
    sentence_embeddings = embedder.embed(sentences)

    chunks = []
    current_chunk = sentences[0]
    current_embedding = sentence_embeddings[0]

    for i in range(1, len(sentences)):
        sentence = sentences[i]
        sentence_embedding = sentence_embeddings[i]

        similarity = cosine_similarity(current_embedding, sentence_embedding)

        # Condition 1: semantic similarity
        # Condition 2: size limit
        if (
            similarity >= similarity_threshold
            and len(current_chunk) + len(sentence) <= max_chunk_size
        ):
            current_chunk += " " + sentence

            # update embedding (average)
            current_embedding = (
                (np.array(current_embedding) + np.array(sentence_embedding)) / 2
            ).tolist()

        else:
            chunks.append(current_chunk.strip())
            current_chunk = sentence
            current_embedding = sentence_embedding

    # add last chunk
    chunks.append(current_chunk.strip())

    return chunks

def structured_chunk_text(text: str) -> list:
        """
        Chunk based on document structure (headings / sections)
        """

        # Split by section headers
        sections = re.split(
            r"(Section [A-Z].*|Unit Details|Sales Consideration|Payment Schedule.*)",
            text
        )

        chunks = []
        current_chunk = ""

        for part in sections:
            part = part.strip()
            if not part:
                continue

            # If it's a header → start new chunk
            if re.match(r"(Section [A-Z]|Unit Details|Sales Consideration|Payment Schedule)", part):
                if current_chunk:
                    chunks.append(current_chunk.strip())
                current_chunk = part
            else:
                current_chunk += "\n" + part

        if current_chunk:
            chunks.append(current_chunk.strip())

        return chunks

def chunk_text(text: str, chunk_size: int = 500, overlap: int = 100) -> list:
        """
        Split text into overlapping chunks.

        Args:
            text: input text
            chunk_size: max characters per chunk
            overlap: number of characters to overlap

        Returns:
            List of text chunks
        """

        if not text:
            return []

        chunks = []
        start = 0
        text_length = len(text)

        while start < text_length:
            end = start + chunk_size
            chunk = text[start:end]

            chunks.append(chunk.strip())

            # Move start forward with overlap
            start += chunk_size - overlap

            # Safety guard (avoid infinite loop)
            if start >= text_length:
                break

        return chunks

def split_into_sentences(text: str) -> list:
    # Simple sentence splitter
    sentences = re.split(r'(?<=[.!?])\s+', text)
    return [s.strip() for s in sentences if s.strip()]



def cosine_similarity(vec1, vec2):
    v1 = np.array(vec1)
    v2 = np.array(vec2)
    return np.dot(v1, v2) / (np.linalg.norm(v1) * np.linalg.norm(v2))

def normalize_row(row_text: str) -> str:
    parts = row_text.split()

    if len(parts) >= 2:
        amount = parts[-1]
        label = " ".join(parts[:-1])

        return f"{label} is {amount}"

    return row_text
