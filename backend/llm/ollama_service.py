"""
ollama_service.py
------------------
Sends prompts to a local Ollama LLM and returns generated text.

WHY OLLAMA (explain in viva):
Ollama runs open-source LLMs (Llama, Qwen, etc.) entirely locally on
your machine's CPU/GPU -- no API key, no internet needed at inference
time, no per-token cost. This matches the project's constraint of
avoiding paid APIs and keeping everything demonstrable offline.

Ollama exposes a simple local HTTP API (default http://localhost:11434)
that mimics a typical LLM completion API, which is why we talk to it
with plain `requests` rather than a special SDK -- this also makes it
easy to swap in a different provider later (just replace this one file;
the rest of the RAG pipeline doesn't need to change).
"""

import requests

from backend.config import settings


class OllamaError(Exception):
    """Raised when the Ollama server can't be reached or returns an error."""
    pass


class OllamaService:
    def __init__(self, base_url: str | None = None, model: str | None = None):
        self.base_url = (base_url or settings.OLLAMA_URL).rstrip("/")
        self.model = model or settings.LLM_MODEL

    def generate(self, prompt: str, timeout: int = 60) -> str:
        """
        Send a prompt to Ollama and return the generated text.

        Uses Ollama's /api/generate endpoint with stream=False so we
        get back one complete JSON response instead of a stream of
        partial tokens (simpler to handle for a college project; a
        streaming UI could use stream=True as a future enhancement).
        """
        url = f"{self.base_url}/api/generate"
        payload = {
            "model": self.model,
            "prompt": prompt,
            "stream": False,
        }

        try:
            response = requests.post(url, json=payload, timeout=timeout)
        except requests.exceptions.ConnectionError:
            raise OllamaError(
                f"Could not connect to Ollama at {self.base_url}. "
                "Is Ollama running? Try: `ollama serve` in a separate terminal."
            )
        except requests.exceptions.Timeout:
            raise OllamaError(f"Ollama request timed out after {timeout}s.")

        if response.status_code == 404:
            raise OllamaError(
                f"Model '{self.model}' not found on Ollama. "
                f"Try: `ollama pull {self.model}`"
            )
        if response.status_code != 200:
            raise OllamaError(f"Ollama returned status {response.status_code}: {response.text}")

        data = response.json()
        return data.get("response", "").strip()


def get_ollama_service() -> OllamaService:
    """Returns an OllamaService built from current settings. Cheap to construct -- no caching needed."""
    return OllamaService()


if __name__ == "__main__":
    # Self-test: run with `python -m backend.llm.ollama_service`
    service = get_ollama_service()
    print(f"Sending test prompt to Ollama (model={service.model}) ...")
    try:
        answer = service.generate("In one sentence, what is information retrieval?")
        print("\nOllama response:")
        print(answer)
        print("\nPASS: Ollama responded successfully.")
    except OllamaError as e:
        print(f"\nERROR: {e}")
