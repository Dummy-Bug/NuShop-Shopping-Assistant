from pathlib import Path

import yaml
from pydantic import BaseModel, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=PROJECT_ROOT / ".env")

    chat_model: str
    chat_api_key: SecretStr


class Config(BaseModel):
    max_results: int
    show_reasoning: bool
    support_article: str


def load_config() -> Config:
    text = (PROJECT_ROOT / "config.yaml").read_text()
    return Config.model_validate(yaml.safe_load(text))
