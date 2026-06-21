import os

from dotenv import load_dotenv
load_dotenv(override=True)


from langchain_core.embeddings import Embeddings

class SafeEmbeddings(Embeddings):
    """Wrapper that truncates inputs to avoid embedding API token limits."""
    def __init__(self, original_embeddings, max_chars=1800):
        self.original_embeddings = original_embeddings
        self.max_chars = max_chars

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        # Truncate each text to prevent exceeding token limits.
        # Fallback to a single space if text is empty/whitespace-only to prevent API validation errors.
        processed_texts = []
        for text in texts:
            t = text[:self.max_chars]
            processed_texts.append(t if t.strip() else " ")
        return self.original_embeddings.embed_documents(processed_texts)

    def embed_query(self, text: str) -> list[float]:
        t = text[:self.max_chars]
        return self.original_embeddings.embed_query(t if t.strip() else " ")

    def __getattr__(self, name):
        return getattr(self.original_embeddings, name)


def get_embeddings():
    """Get embeddings model - either NVIDIA NIM or Azure OpenAI."""
    if os.getenv("USE_NVIDIA_EMBEDDINGS", "false").lower() == "true":
        from langchain_nvidia_ai_endpoints import NVIDIAEmbeddings
        model_name = os.getenv("NVIDIA_EMBEDDING_MODEL", "nvidia/nv-embedqa-e5-v5")
        
        kwargs = {
            "model": model_name,
            "endpoint": os.getenv("NVIDIA_EMBEDDING_ENDPOINT", "https://integrate.api.nvidia.com/v1"),
            "truncate": "END"
        }
        
        # Pass dimensions=1536 for Nemotron models to match the Azure Search index requirement
        if "nemotron" in model_name.lower():
            kwargs["dimensions"] = 1536
            
        original = NVIDIAEmbeddings(**kwargs)
        
        # Determine safe character limit based on the model context window.
        # nv-embedqa-e5-v5 has a 512 token limit (~1200-1500 chars).
        # Other models (like llama-nemotron-embed) have 8192 tokens.
        if "nv-embedqa-e5-v5" in model_name:
            max_chars = 1200
        else:
            max_chars = 8000
        return SafeEmbeddings(original, max_chars=max_chars)
    else:
        from langchain_openai import AzureOpenAIEmbeddings
        original = AzureOpenAIEmbeddings(
            model=os.getenv("AZURE_OPENAI_EMBEDDING_DEPLOYMENT"),
            azure_endpoint=os.getenv("AZURE_OPENAI_ENDPOINT"),
            api_key=os.getenv("AZURE_OPENAI_API_KEY"),
            api_version=os.getenv("AZURE_OPENAI_API_EMBEDDING_VERSION", "2023-05-15")
        )
        return SafeEmbeddings(original, max_chars=8000)