import json
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, Optional


MODEL_CHOICES = {
    "tiny": "Qwen/Qwen2.5-Coder-0.5B-Instruct",
    "default": "Qwen/Qwen2.5-Coder-1.5B-Instruct",
    "stable": "Qwen/Qwen2.5-Coder-3B-Instruct",
}
MODEL_SIZE_ALIASES = {
    "0.5b": "tiny",
    "1.5b": "default",
    "3b": "stable",
}
DEFAULT_MODEL_SIZE = "default"
DEFAULT_MODEL_ID = MODEL_CHOICES[DEFAULT_MODEL_SIZE]
DEFAULT_MAX_NEW_TOKENS = 2048
CONFIG_FILE = "config.json"


@dataclass(frozen=True)
class FableConfig:
    home: Path
    provider: str
    model: str
    model_path: Optional[Path]
    model_size: str = DEFAULT_MODEL_SIZE
    endpoint: Optional[str] = None
    temperature: float = 0.0
    seed: Optional[int] = None
    max_new_tokens: int = DEFAULT_MAX_NEW_TOKENS
    threads: Optional[int] = None
    allow_download: bool = False

    def to_dict(self) -> Dict[str, Any]:
        data: Dict[str, Any] = {
            "provider": self.provider,
            "model_size": self.model_size,
            "model": self.model,
            "endpoint": self.endpoint,
            "temperature": self.temperature,
            "seed": self.seed,
            "max_new_tokens": self.max_new_tokens,
            "threads": self.threads,
            "allow_download": self.allow_download,
        }
        if self.model_path is not None:
            data["model_path"] = str(self.model_path)
        else:
            data["model_path"] = None
        return data


def fable_home() -> Path:
    value = os.environ.get("FABLE_HOME")
    if value:
        return Path(value).expanduser()
    return Path.home() / ".fable"


def config_path() -> Path:
    return fable_home() / CONFIG_FILE


def models_dir() -> Path:
    return fable_home() / "models"


def default_model_dir(model_size: str = DEFAULT_MODEL_SIZE) -> Path:
    return models_dir() / model_size


def default_config() -> FableConfig:
    return FableConfig(
        home=fable_home(),
        provider="transformers",
        model_size=DEFAULT_MODEL_SIZE,
        model=DEFAULT_MODEL_ID,
        model_path=default_model_dir(DEFAULT_MODEL_SIZE),
    )


def load_config() -> FableConfig:
    path = config_path()
    if not path.exists():
        return default_config()
    data = json.loads(path.read_text(encoding="utf-8"))
    provider = _string_or_default(data.get("provider"), "transformers")
    model_value = _string_or_default(data.get("model"), "")
    model_size = _model_size_or_default(data.get("model_size"), _model_size_for_model(model_value) or DEFAULT_MODEL_SIZE)
    model = model_value or MODEL_CHOICES[model_size]
    model_path_value = data.get("model_path")
    model_path = Path(model_path_value).expanduser() if isinstance(model_path_value, str) and model_path_value else None
    endpoint = _optional_string(data.get("endpoint"))
    return FableConfig(
        home=fable_home(),
        provider=provider,
        model_size=model_size,
        model=model,
        model_path=model_path,
        endpoint=endpoint,
        temperature=_float_or_default(data.get("temperature"), 0.0),
        seed=_optional_int(data.get("seed")),
        max_new_tokens=_int_or_default(data.get("max_new_tokens"), DEFAULT_MAX_NEW_TOKENS),
        threads=_optional_int(data.get("threads")),
        allow_download=_bool_or_default(data.get("allow_download"), False),
    )


def save_config(config: FableConfig) -> Path:
    path = config_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(config.to_dict(), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return path


def configure_interactive(input_fn=None, output_fn=None) -> Path:
    if input_fn is None:
        input_fn = input
    if output_fn is None:
        output_fn = print
    current = load_config()
    output_fn("Fable config")
    provider = _ask_choice(input_fn, "provider", current.provider, ("transformers", "ollama"))
    if provider == "transformers":
        model_size = _ask_choice(input_fn, "model_size", current.model_size, tuple(MODEL_CHOICES))
        model = MODEL_CHOICES[model_size]
        default_path = current.model_path if current.model_size == model_size and current.model_path is not None else default_model_dir(model_size)
        model_path = _ask_optional_path(input_fn, "model_path", default_path)
    else:
        model_size = current.model_size
        model = _ask_string(input_fn, "model", current.model)
        model_path = _ask_optional_path(input_fn, "model_path", current.model_path)
    endpoint = _ask_optional_string(input_fn, "endpoint", current.endpoint)
    temperature = _ask_float(input_fn, "temperature", current.temperature)
    seed = _ask_optional_int(input_fn, "seed", current.seed)
    max_new_tokens = _ask_int(input_fn, "max_new_tokens", current.max_new_tokens)
    threads = _ask_optional_int(input_fn, "threads", current.threads)
    allow_download = _ask_bool(input_fn, "allow_download", current.allow_download)
    return save_config(
        FableConfig(
            home=current.home,
            provider=provider,
            model_size=model_size,
            model=model,
            model_path=model_path,
            endpoint=endpoint,
            temperature=temperature,
            seed=seed,
            max_new_tokens=max_new_tokens,
            threads=threads,
            allow_download=allow_download,
        )
    )


def format_config(config: FableConfig) -> str:
    return json.dumps(config.to_dict(), ensure_ascii=False, indent=2) + "\n"


def resolve_default_model() -> Optional[str]:
    if os.environ.get("FABLE_MODEL"):
        return os.environ["FABLE_MODEL"]
    config = load_config()
    if config.model_path is not None and is_model_dir(config.model_path):
        return str(config.model_path)
    if config.model:
        return config.model
    return None


def is_model_dir(path: Path) -> bool:
    return path.exists() and (path / "config.json").exists()


def _string_or_default(value: Any, default: str) -> str:
    if isinstance(value, str) and value:
        return value
    return default


def _optional_string(value: Any) -> Optional[str]:
    if isinstance(value, str) and value:
        return value
    return None


def _int_or_default(value: Any, default: int) -> int:
    if isinstance(value, int):
        return value
    return default


def _optional_int(value: Any) -> Optional[int]:
    if isinstance(value, int):
        return value
    return None


def _float_or_default(value: Any, default: float) -> float:
    if isinstance(value, (float, int)):
        return float(value)
    return default


def _bool_or_default(value: Any, default: bool) -> bool:
    if isinstance(value, bool):
        return value
    return default


def _model_size_for_model(model: str) -> Optional[str]:
    for size, model_id in MODEL_CHOICES.items():
        if model == model_id:
            return size
    return None


def _model_size_or_default(value: Any, default: str) -> str:
    if isinstance(value, str):
        normalized = MODEL_SIZE_ALIASES.get(value, value)
        if normalized in MODEL_CHOICES:
            return normalized
    return default if default in MODEL_CHOICES else DEFAULT_MODEL_SIZE


def _ask_choice(input_fn, label: str, default: str, choices: tuple[str, ...]) -> str:
    while True:
        value = _ask_string(input_fn, label, default)
        if value in choices:
            return value
        print(f"{label} must be one of: {', '.join(choices)}")


def _ask_string(input_fn, label: str, default: str) -> str:
    value = input_fn(f"{label} [{default}]: ").strip()
    return value or default


def _ask_optional_string(input_fn, label: str, default: Optional[str]) -> Optional[str]:
    default_text = default or "none"
    value = input_fn(f"{label} [{default_text}]: ").strip()
    if not value:
        return default
    if value.lower() in {"none", "null", "-"}:
        return None
    return value


def _ask_optional_path(input_fn, label: str, default: Optional[Path]) -> Optional[Path]:
    value = _ask_optional_string(input_fn, label, str(default) if default is not None else None)
    return Path(value).expanduser() if value is not None else None


def _ask_int(input_fn, label: str, default: int) -> int:
    while True:
        value = input_fn(f"{label} [{default}]: ").strip()
        if not value:
            return default
        try:
            return int(value)
        except ValueError:
            print(f"{label} must be an integer")


def _ask_optional_int(input_fn, label: str, default: Optional[int]) -> Optional[int]:
    default_text = str(default) if default is not None else "none"
    while True:
        value = input_fn(f"{label} [{default_text}]: ").strip()
        if not value:
            return default
        if value.lower() in {"none", "null", "-"}:
            return None
        try:
            return int(value)
        except ValueError:
            print(f"{label} must be an integer or none")


def _ask_float(input_fn, label: str, default: float) -> float:
    while True:
        value = input_fn(f"{label} [{default}]: ").strip()
        if not value:
            return default
        try:
            return float(value)
        except ValueError:
            print(f"{label} must be a number")


def _ask_bool(input_fn, label: str, default: bool) -> bool:
    default_text = "y" if default else "n"
    while True:
        value = input_fn(f"{label} [{default_text}]: ").strip().lower()
        if not value:
            return default
        if value in {"y", "yes", "true", "1"}:
            return True
        if value in {"n", "no", "false", "0"}:
            return False
        print(f"{label} must be yes or no")
