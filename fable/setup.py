import importlib.util
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import List

from fable.config import MODEL_CHOICES, FableConfig, default_config, default_model_dir, is_model_dir, load_config, save_config


@dataclass(frozen=True)
class SetupResult:
    config_path: Path
    messages: List[str]


@dataclass(frozen=True)
class DoctorResult:
    ok: bool
    lines: List[str]


def setup_environment(
    model: str | None = None,
    model_size: str | None = None,
    model_path: Path | None = None,
    install_deps: bool = False,
    skip_download: bool = False,
) -> SetupResult:
    messages: List[str] = []
    if install_deps:
        _install_llm_dependencies(messages)
    config = _build_config(model, model_size, model_path)
    config_file = save_config(config)
    messages.append(f"config: {config_file}")
    if _llm_dependencies_available():
        messages.append("llm dependencies: ok")
    else:
        messages.append("llm dependencies: missing; run python3 -m pip install -e . or fable setup --install-deps")
    if skip_download:
        messages.append("model download: skipped")
    elif _llm_dependencies_available():
        target = config.model_path or default_model_dir(config.model_size)
        _download_model(config.model, target, messages)
    else:
        messages.append("model download: skipped because llm dependencies are missing")
    return SetupResult(config_path=config_file, messages=messages)


def doctor() -> DoctorResult:
    lines: List[str] = []
    config = load_config()
    config_file = config.home / "config.json"
    lines.append(f"python: {sys.version.split()[0]}")
    deps_ok = _llm_dependencies_available()
    lines.append(f"llm dependencies: {'ok' if deps_ok else 'missing'}")
    lines.append(f"config: {'ok' if config_file.exists() else 'missing'} ({config_file})")
    model_dir = config.model_path or default_model_dir(config.model_size)
    lines.append(f"default model path: {'ok' if is_model_dir(model_dir) else 'missing'} ({model_dir})")
    return DoctorResult(ok=deps_ok and config_file.exists() and is_model_dir(model_dir), lines=lines)


def _build_config(model: str | None, model_size: str | None, model_path: Path | None) -> FableConfig:
    base = default_config()
    selected_size = model_size if model_size in MODEL_CHOICES else base.model_size
    selected_model = model or MODEL_CHOICES[selected_size]
    return FableConfig(
        home=base.home,
        provider="transformers",
        model_size=selected_size,
        model=selected_model,
        model_path=model_path or default_model_dir(selected_size),
    )


def _llm_dependencies_available() -> bool:
    return importlib.util.find_spec("torch") is not None and importlib.util.find_spec("transformers") is not None


def _install_llm_dependencies(messages: List[str]) -> None:
    completed = subprocess.run(
        [sys.executable, "-m", "pip", "install", "torch", "transformers", "accelerate"],
        check=False,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    if completed.returncode != 0:
        raise RuntimeError(completed.stderr.strip() or "failed to install LLM dependencies")
    messages.append("llm dependencies: installed")


def _download_model(model: str, target: Path, messages: List[str]) -> None:
    try:
        from transformers import AutoModelForCausalLM, AutoTokenizer
    except ImportError as exc:
        raise RuntimeError("transformers is required to download the default model") from exc
    target.mkdir(parents=True, exist_ok=True)
    tokenizer = AutoTokenizer.from_pretrained(model)
    loaded_model = AutoModelForCausalLM.from_pretrained(model)
    tokenizer.save_pretrained(target)
    loaded_model.save_pretrained(target)
    messages.append(f"model: {model}")
    messages.append(f"model path: {target}")
