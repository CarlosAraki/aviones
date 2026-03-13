"""
Módulo de Configuração da Aplicação

Carrega variáveis de ambiente e o arquivo flights_config.json para
centralizar toda a configuração necessária para o monitor de voos.
"""

import json
import os
from pathlib import Path
from typing import Any

from dotenv import load_dotenv

# Carrega variáveis do .env para variáveis de ambiente
load_dotenv()

# Diretório base do projeto
BASE_DIR = Path(__file__).resolve().parent

# Caminho padrão do arquivo de configuração de voos
FLIGHTS_CONFIG_PATH = BASE_DIR / "flights_config.json"


def load_flights_config(config_path: Path | str | None = None) -> dict[str, Any]:
    """
    Carrega o arquivo JSON de configuração de voos.
    
    Contém: origens, destinos, intervalos de data e preço alvo.
    """
    path = Path(config_path) if config_path else FLIGHTS_CONFIG_PATH
    
    if not path.exists():
        raise FileNotFoundError(
            f"Arquivo de configuração não encontrado: {path}. "
            "Crie o flights_config.json baseado no exemplo."
        )
    
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def get_env(key: str, default: str | None = None, required: bool = True) -> str:
    """
    Obtém variável de ambiente, com suporte a valor padrão e obrigatoriedade.
    """
    value = os.getenv(key, default)
    if required and not value:
        raise ValueError(
            f"Variável de ambiente obrigatória não definida: {key}. "
            "Verifique seu arquivo .env"
        )
    return value or ""


# --- Configurações carregadas ---

# Telegram
TELEGRAM_BOT_TOKEN = get_env("TELEGRAM_BOT_TOKEN", required=True)
TELEGRAM_CHAT_ID = get_env("TELEGRAM_CHAT_ID", required=True)

# API de Voos (Tequila/Kiwi)
FLIGHT_API_KEY = get_env("FLIGHT_API_KEY", required=True)
FLIGHT_API_TIMEOUT = int(get_env("FLIGHT_API_TIMEOUT", "30", required=False))
TEQUILA_BASE_URL = "https://tequila-api.kiwi.com"

# Banco de dados (caminho para SQLite)
DATABASE_PATH = BASE_DIR / "data" / "flights.db"
