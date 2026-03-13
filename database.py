"""
Módulo de Banco de Dados Local (SQLite)

Armazena o menor preço histórico para cada rota (origem-destino-data),
evitando alertas duplicados no Telegram. Só envia alerta quando o novo
preço for menor que o último registrado.
"""

import logging
import sqlite3
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)


def ensure_data_dir(db_path: Path) -> None:
    """Garante que o diretório do banco existe."""
    db_path.parent.mkdir(parents=True, exist_ok=True)


def get_connection(db_path: Path) -> sqlite3.Connection:
    """Retorna uma conexão SQLite."""
    ensure_data_dir(db_path)
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row  # Permite acesso por nome de coluna
    return conn


def init_db(db_path: Path) -> None:
    """
    Cria as tabelas necessárias se não existirem.
    
    A chave única é (origin, destination, departure_date) para identificar
    cada rota específica.
    """
    conn = get_connection(db_path)
    try:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS lowest_prices (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                origin TEXT NOT NULL,
                destination TEXT NOT NULL,
                departure_date TEXT NOT NULL,
                return_date TEXT,
                price REAL NOT NULL,
                airline TEXT,
                booking_link TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(origin, destination, departure_date, return_date)
            )
        """)
        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_route 
            ON lowest_prices(origin, destination, departure_date, return_date)
        """)
        conn.commit()
        logger.info("Banco de dados inicializado com sucesso")
    finally:
        conn.close()


def get_lowest_price(
    db_path: Path,
    origin: str,
    destination: str,
    departure_date: str,
    return_date: str | None,
) -> Optional[float]:
    """
    Retorna o menor preço salvo para a rota, ou None se nunca houve registro.
    """
    conn = get_connection(db_path)
    try:
        ret = return_date or ""
        cursor = conn.execute(
            """
            SELECT price FROM lowest_prices
            WHERE origin = ? AND destination = ? AND departure_date = ? AND return_date = ?
            ORDER BY created_at DESC LIMIT 1
            """,
            (origin, destination, departure_date, ret),
        )
        row = cursor.fetchone()
        return float(row["price"]) if row else None
    finally:
        conn.close()


def save_lowest_price(
    db_path: Path,
    origin: str,
    destination: str,
    departure_date: str,
    return_date: str | None,
    price: float,
    airline: str = "",
    booking_link: str = "",
) -> None:
    """
    Salva o menor preço para a rota. Só deve ser chamado quando
    is_new_lowest_price retornar True (o chamador garante isso).
    """
    conn = get_connection(db_path)
    try:
        conn.execute(
            """
            INSERT OR REPLACE INTO lowest_prices 
                (origin, destination, departure_date, return_date, price, airline, booking_link)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                origin,
                destination,
                departure_date,
                return_date or "",
                price,
                airline,
                booking_link,
            ),
        )
        conn.commit()
    finally:
        conn.close()


def is_new_lowest_price(
    db_path: Path,
    origin: str,
    destination: str,
    departure_date: str,
    return_date: str | None,
    new_price: float,
) -> bool:
    """
    Verifica se o novo preço é o menor já visto para esta rota.
    Retorna True se deve enviar alerta (primeiro registro ou novo mínimo).
    """
    previous = get_lowest_price(db_path, origin, destination, departure_date, return_date)
    if previous is None:
        return True  # Primeiro preço visto para esta rota
    return new_price < previous
