from uuid import uuid4
from app.factories.file_loader_factory import FileLoaderFactory
from app.pipelines.chunking import chunk_text,semantic_chunk_text, structured_chunk_text,normalize_row


class IngestionPipeline:

    def __init__(self, embedder, vector_store):
        self.embedder = embedder
        self.vector_store = vector_store

    def run(self, collection_name: str, files: list, tenant_id: str, user_id: str):
        all_chunks = []
        all_metadata = []
        all_ids = []

        for file in files:
            loader = FileLoaderFactory.create(file.file_type)
            text = loader.load(file)

            chunks = chunk_text(text)
            # chunks =  semantic_chunk_text(
            #                     text=text,
            #                     embedder=self.embedder,
            #                     max_chunk_size=500,
            #                     similarity_threshold=0.75
            #                 )
            
            ## Structured chunking based on document structure (headings/sections)
            # raw_chunks = structured_chunk_text(text)

            # chunks = []

            # for chunk in raw_chunks:
            #     lines = chunk.split("\n")

            #     processed_lines = [normalize_row(line) for line in lines if line.strip()]

            #     final_chunk = "\n".join(processed_lines)

            #     chunks.append(final_chunk)
             ## Structured chunking end

            for idx, chunk in enumerate(chunks):
                all_chunks.append(chunk)
                all_metadata.append({
                    #"file_name": file.file_name,
                    "chunk_index": idx,
                    "tenant_id": tenant_id,
                    "user_id": user_id,
                    "access_level": file.access_level,
                    "text": chunk
                })
                all_ids.append(str(uuid4()))

        vectors = self.embedder.embed(all_chunks)

        self.vector_store.upsert(
            collection_name=collection_name,
            vectors=vectors,
            metadatas=all_metadata,
            ids=all_ids
        )
        
        