import json
import os
import urllib.error
import urllib.request
from typing import Any, Dict, Optional, Tuple

from fable.config import DEFAULT_MAX_NEW_TOKENS, resolve_default_model
from fable.ir.schema import Program
from fable.parser.base import ParseResult, Parser
from fable.parser.prompt import build_strict_ir_prompt


class LlmParserError(Exception):
    pass


class OllamaClient:
    def __init__(self, endpoint: str = "http://localhost:11434", timeout: int = 120):
        self.endpoint = endpoint.rstrip("/")
        self.timeout = timeout

    def generate(self, model: str, prompt: str, options: Optional[Dict[str, Any]] = None) -> str:
        payload: Dict[str, Any] = {
            "model": model,
            "prompt": prompt,
            "stream": False,
            "format": "json",
        }
        if options:
            payload["options"] = options
        body = json.dumps(payload).encode("utf-8")
        request = urllib.request.Request(
            f"{self.endpoint}/api/generate",
            data=body,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                data = json.loads(response.read().decode("utf-8"))
        except urllib.error.URLError as exc:
            raise LlmParserError(f"failed to call Ollama: {exc}") from exc
        except json.JSONDecodeError as exc:
            raise LlmParserError("Ollama returned invalid JSON") from exc
        generated = data.get("response")
        if not isinstance(generated, str) or not generated.strip():
            raise LlmParserError("Ollama response is empty")
        return generated


class TransformersClient:
    def __init__(
        self,
        max_new_tokens: int = DEFAULT_MAX_NEW_TOKENS,
        threads: Optional[int] = None,
        local_files_only: bool = True,
    ):
        self.max_new_tokens = max_new_tokens
        self.threads = threads
        self.local_files_only = local_files_only
        self._cache: Dict[str, Tuple[Any, Any, Any]] = {}

    def generate(self, model: str, prompt: str, options: Optional[Dict[str, Any]] = None) -> str:
        tokenizer, loaded_model, torch = self._load(model)
        options = options or {}
        if options.get("seed") is not None:
            torch.manual_seed(int(options["seed"]))
        text = _apply_chat_template(tokenizer, prompt)
        inputs = tokenizer(text, return_tensors="pt")
        inputs = {key: value.to("cpu") for key, value in inputs.items()}
        temperature = float(options.get("temperature", 0.0))
        generation_args: Dict[str, Any] = {
            **inputs,
            "max_new_tokens": int(options.get("max_new_tokens", self.max_new_tokens)),
            "do_sample": temperature > 0,
        }
        pad_token_id = tokenizer.pad_token_id if tokenizer.pad_token_id is not None else tokenizer.eos_token_id
        if pad_token_id is not None:
            generation_args["pad_token_id"] = pad_token_id
        if temperature > 0:
            generation_args["temperature"] = temperature
        with torch.no_grad():
            output = loaded_model.generate(**generation_args)
        prompt_length = inputs["input_ids"].shape[-1]
        generated = output[0][prompt_length:]
        return tokenizer.decode(generated, skip_special_tokens=True).strip()

    def _load(self, model: str) -> Tuple[Any, Any, Any]:
        if model in self._cache:
            return self._cache[model]
        try:
            import torch
            from transformers import AutoModelForCausalLM, AutoTokenizer
        except ImportError as exc:
            raise LlmParserError(
                "transformers provider requires torch and transformers; run python3 -m pip install -e ."
            ) from exc
        if self.threads is not None:
            torch.set_num_threads(self.threads)
        tokenizer = AutoTokenizer.from_pretrained(model, local_files_only=self.local_files_only)
        loaded_model = _load_causal_lm(AutoModelForCausalLM, model, self.local_files_only, torch)
        loaded_model.to("cpu")
        loaded_model.eval()
        self._cache[model] = (tokenizer, loaded_model, torch)
        return self._cache[model]


class LlmParser(Parser):
    def __init__(
        self,
        model: Optional[str] = None,
        provider: str = "transformers",
        endpoint: Optional[str] = None,
        temperature: float = 0.0,
        seed: Optional[int] = None,
        max_new_tokens: int = DEFAULT_MAX_NEW_TOKENS,
        threads: Optional[int] = None,
        local_files_only: bool = True,
        client: Optional[Any] = None,
    ):
        if provider not in {"transformers", "ollama"}:
            raise LlmParserError(f"unsupported LLM provider: {provider}")
        self.provider = provider
        self.model = model or resolve_default_model() or os.environ.get("OLLAMA_MODEL")
        self.temperature = temperature
        self.seed = seed
        self.max_new_tokens = max_new_tokens
        if client is not None:
            self.client = client
        elif provider == "ollama":
            self.client = OllamaClient(
                endpoint=endpoint or os.environ.get("FABLE_OLLAMA_ENDPOINT", "http://localhost:11434")
            )
        else:
            self.client = TransformersClient(
                max_new_tokens=max_new_tokens,
                threads=threads,
                local_files_only=local_files_only,
            )

    def parse(self, source: str) -> ParseResult:
        if not self.model:
            raise LlmParserError("LLM model is required: pass --model, --model-path, or set FABLE_MODEL")
        prompt = build_strict_ir_prompt(source)
        response = self.client.generate(self.model, prompt, self._options())
        data = _load_json_object(response)
        program = Program.from_dict(data)
        warnings = []
        if source.strip() and not program.statements:
            warnings.append("llm:non-empty-source -> empty IR")
        return ParseResult(
            ir=program,
            logs=[f"llm:{self.provider}:{self.model} -> IR"],
            warnings=warnings,
        )

    def _options(self) -> Dict[str, Any]:
        options: Dict[str, Any] = {
            "temperature": self.temperature,
            "max_new_tokens": self.max_new_tokens,
        }
        if self.seed is not None:
            options["seed"] = self.seed
        return options


def _load_json_object(value: str) -> Dict[str, Any]:
    text = value.strip()
    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        start = text.find("{")
        end = text.rfind("}")
        if start < 0 or end < start:
            raise LlmParserError(_json_error_message("LLM did not return a JSON object", text))
        try:
            data = json.loads(text[start : end + 1])
        except json.JSONDecodeError as exc:
            raise LlmParserError(_json_error_message(f"LLM returned malformed JSON at char {exc.pos}", text)) from exc
    if not isinstance(data, dict):
        raise LlmParserError("LLM JSON output must be an object")
    return data


def _load_causal_lm(AutoModelForCausalLM: Any, model: str, local_files_only: bool, torch: Any) -> Any:
    try:
        return AutoModelForCausalLM.from_pretrained(
            model,
            local_files_only=local_files_only,
            dtype=torch.float32,
        )
    except TypeError:
        return AutoModelForCausalLM.from_pretrained(
            model,
            local_files_only=local_files_only,
            torch_dtype=torch.float32,
        )


def _json_error_message(message: str, response: str) -> str:
    tail = response[-500:] if len(response) > 500 else response
    return f"{message}; try --max-new-tokens {DEFAULT_MAX_NEW_TOKENS} or higher. response tail: {tail!r}"


def _apply_chat_template(tokenizer: Any, prompt: str) -> str:
    if hasattr(tokenizer, "apply_chat_template"):
        try:
            return tokenizer.apply_chat_template(
                [{"role": "user", "content": prompt}],
                tokenize=False,
                add_generation_prompt=True,
            )
        except Exception:
            return prompt
    return prompt
