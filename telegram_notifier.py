"""
Módulo de Notificação via Telegram

Envia alertas formatados usando a API sendMessage do Telegram,
com emojis e destaque para preço antigo vs novo e link de compra.
"""

import logging
from typing import Any

import requests

logger = logging.getLogger(__name__)

TELEGRAM_API_URL = "https://api.telegram.org/bot{token}/sendMessage"


def send_alert(
    bot_token: str,
    chat_id: str,
    flight: dict[str, Any],
    previous_price: float | None = None,
) -> bool:
    """
    Envia um alerta de preço promocional no Telegram.

    Args:
        bot_token: Token do bot do Telegram
        chat_id: ID do chat/canal para envio
        flight: Dicionário com dados do voo (airline, origin, destination, etc.)
        previous_price: Preço anterior (opcional) para mostrar a economia

    Returns:
        True se enviado com sucesso, False caso contrário.
    """
    origin = flight.get("origin", "?")
    destination = flight.get("destination", "?")
    airline = flight.get("airline", "N/A")
    departure = flight.get("departure_date", "")
    return_date = flight.get("return_date", "")
    price = flight.get("price", 0)
    link = flight.get("booking_link", "")

    # Monta mensagem em HTML (ParseMode do Telegram)
    lines = [
        "🛫 <b>Alerta de Passagem Promocional!</b>",
        "",
        f"✈️ <b>Companhia:</b> {airline}",
        f"📍 <b>Rota:</b> {origin} → {destination}",
        f"📅 <b>Ida:</b> {departure}",
    ]
    if return_date:
        lines.append(f"📅 <b>Volta:</b> {return_date}")
    lines.append("")
    if previous_price is not None:
        economy = previous_price - price
        lines.append(f"💰 <b>Preço anterior:</b> R$ {previous_price:,.2f}")
        lines.append(f"🔥 <b>Preço novo:</b> R$ {price:,.2f}")
        lines.append(f"📉 <b>Economia:</b> R$ {economy:,.2f}")
    else:
        lines.append(f"💰 <b>Preço:</b> R$ {price:,.2f}")
    if link:
        lines.append("")
        lines.append(f"🔗 <a href=\"{link}\">Comprar agora</a>")

    text = "\n".join(lines)

    url = TELEGRAM_API_URL.format(token=bot_token)
    payload = {
        "chat_id": chat_id,
        "text": text,
        "parse_mode": "HTML",
        "disable_web_page_preview": True,
    }

    try:
        response = requests.post(url, json=payload, timeout=10)
        response.raise_for_status()
        logger.info("Alerta enviado ao Telegram: %s -> %s", origin, destination)
        return True
    except requests.exceptions.RequestException as e:
        logger.exception("Erro ao enviar alerta no Telegram: %s", e)
        return False
