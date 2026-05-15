import json
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, Optional


DEFAULT_MODEL_ID = "Qwen/Qwen2.5-Coder-0.5B-Instruct"
CONFIG_FILE = "config.json"


@dataclass(frozen=True)
class FableConfig:
    home: Path
    provider: str
    model: str
    model_path: Optional[Path]

    def to_dict(self) -> Dict[str, Any]:
        data: Dict[str, Any] = {
            "provider": self.provider,
            "model": self.model,
        }
        if self.model_path is not None:
            data["model_path"] = str(self.model_path)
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


def default_model_dir() -> Path:
    return models_dir() / "default"


def default_config() -> FableConfig:
    return FableConfig(
        home=fable_home(),
        provider="transformers",
        model=DEFAULT_MODEL_ID,
        model_path=default_model_dir(),
    )


def load_config() -> FableConfig:
    path = config_path()
    if not path.exists():
        return default_config()
    data = json.loads(path.read_text(encoding="utf-8"))
    provider = _string_or_default(data.get("provider"), "transformers")
    model = _string_or_default(data.get("model"), DEFAULT_MODEL_ID)
    model_path_value = data.get("model_path")
    model_path = Path(model_path_value).expanduser() if isinstance(model_path_value, str) and model_path_value else None
    return FableConfig(home=fable_home(), provider=provider, model=model, model_path=model_path)


def save_config(config: FableConfig) -> Path:
    path = config_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(config.to_dict(), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return path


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
