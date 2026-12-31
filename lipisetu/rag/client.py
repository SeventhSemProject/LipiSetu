"""Call a chat model through the OpenAI-style API of llama.cpp, Ollama or a paid service."""

import json
import os
import urllib.request
from collections.abc import Sequence
from concurrent.futures import ThreadPoolExecutor

from lipisetu.rag.config import GeneratorConfig


class ChatClient:
    def __init__(self, config: GeneratorConfig, timeout: float, max_tokens: int) -> None:
        self._config = config
        self._timeout = timeout
        self._max_tokens = max_tokens
        self._pool = ThreadPoolExecutor(max_workers=4, thread_name_prefix="generator")

    def complete(self, messages: Sequence[dict[str, str]]) -> str:
        """The model's reply. Raises TimeoutError or OSError if there is none in time.

        urllib's own timeout starts again with every packet, so the total is limited here.
        """
        return self._pool.submit(self._request, messages).result(timeout=self._timeout)

    def _request(self, messages: Sequence[dict[str, str]]) -> str:
        body = {
            "model": self._config.model,
            "messages": list(messages),
            "temperature": 0,
            "max_tokens": self._max_tokens,
        } | self._config.extra_body
        headers = {"Content-Type": "application/json"}
        if name := self._config.api_key_env:
            headers["Authorization"] = f"Bearer {os.environ[name]}"
        request = urllib.request.Request(
            self._config.url.rstrip("/") + "/chat/completions",
            data=json.dumps(body).encode(),
            headers=headers,
        )
        with urllib.request.urlopen(request, timeout=self._timeout) as response:
            return json.load(response)["choices"][0]["message"]["content"]
