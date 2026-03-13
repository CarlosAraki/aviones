"""
Módulo de Busca de Voos (Tequila/Kiwi API)

Itera sobre combinações de origem, destino e datas configuradas,
retornando uma lista padronizada de voos. Inclui tratamento de erros
e logging para falhas de rede ou timeout.
"""

import logging
from datetime import datetime
from typing import Any

import requests

logger = logging.getLogger(__name__)

# Formato de data esperado pela Tequila API: DD/MM/YYYY
TEQUILA_DATE_FMT = "%d/%m/%Y"


def _parse_date(date_str: str) -> str:
    """Converte YYYY-MM-DD para DD/MM/YYYY."""
    dt = datetime.strptime(date_str, "%Y-%m-%d")
    return dt.strftime(TEQUILA_DATE_FMT)


def _normalize_flight(item: dict[str, Any]) -> dict[str, Any]:
    """
    Normaliza um item da resposta da Tequila para o formato interno.
    Extrai: companhia, origem, destino, datas, preço, link.
    """
    route = item.get("route", [])
    if not route:
        return {}

    first_seg = route[0]
    # Em round-trip: route[0] = ida, route[1] = volta
    origin = first_seg.get("flyFrom", "")
    destination = first_seg.get("flyTo", "")

    airlines = item.get("airlines", [])
    airline = ", ".join(airlines) if airlines else "N/A"

    return {
        "airline": airline,
        "origin": origin,
        "destination": destination,
        "departure_date": item.get("local_departure", "")[:10]
        if item.get("local_departure")
        else "",
        "return_date": item.get("route", [{}])[1].get("local_departure", "")[:10]
        if len(route) > 1
        else "",
        "price": float(item.get("price", 0)),
        "booking_link": item.get("deep_link", ""),
        "currency": item.get("conversion", {}).get("EUR", item.get("price", 0)),
    }


def search_flights(
    api_key: str,
    base_url: str,
    origins: list[str],
    destinations: list[str],
    date_from: str,
    date_to: str,
    nights_in_dst_from: int = 6,
    nights_in_dst_to: int = 29,
    target_price: float | None = None,
    timeout: int = 30,
    currency: str = "BRL",
) -> list[dict[str, Any]]:
    """
    Busca voos na Tequila API para todas as combinações origem-destino.

    Args:
        api_key: Chave da API Tequila
        base_url: URL base (ex: https://tequila-api.kiwi.com)
        origins: Lista de códigos IATA de origem (ex: ["GRU", "CGH"])
        destinations: Lista de códigos IATA de destino
        date_from: Data inicial (YYYY-MM-DD)
        date_to: Data final (YYYY-MM-DD)
        nights_in_dst_from/to: Intervalo de noites no destino
        target_price: Filtra apenas voos abaixo deste preço (opcional)
        timeout: Timeout da requisição em segundos

    Returns:
        Lista de dicionários normalizados com dados do voo.
    """
    url = f"{base_url.rstrip('/')}/v2/search"
    headers = {"apikey": api_key, "Accept": "application/json"}

    # Tequila aceita múltiplos aeroportos separados por vírgula
    fly_from = ",".join(origins)
    fly_to = ",".join(destinations)
    date_from_tequila = _parse_date(date_from)
    date_to_tequila = _parse_date(date_to)

    params = {
        "fly_from": fly_from,
        "fly_to": fly_to,
        "date_from": date_from_tequila,
        "date_to": date_to_tequila,
        "nights_in_dst_from": nights_in_dst_from,
        "nights_in_dst_to": nights_in_dst_to,
        "flight_type": "round",
        "curr": currency,
        "limit": 50,  # Limita resultados para evitar timeout
    }

    all_flights: list[dict[str, Any]] = []

    try:
        logger.info(
            "Buscando voos: %s -> %s (%s a %s)",
            fly_from,
            fly_to,
            date_from_tequila,
            date_to_tequila,
        )
        response = requests.get(
            url,
            headers=headers,
            params=params,
            timeout=timeout,
        )
        response.raise_for_status()
        data = response.json()
    except requests.exceptions.Timeout:
        logger.error("Timeout ao buscar voos (limite: %ds)", timeout)
        return []
    except requests.exceptions.RequestException as e:
        logger.exception("Erro de rede ao buscar voos: %s", e)
        return []
    except ValueError as e:
        logger.exception("Erro ao decodificar JSON da API: %s", e)
        return []

    items = data.get("data", [])
    logger.info("API retornou %d voos para %s -> %s", len(items), fly_from, fly_to)

    for item in items:
        flight = _normalize_flight(item)
        if not flight:
            continue
        if target_price is not None and flight["price"] > target_price:
            continue
        all_flights.append(flight)

    return all_flights


def search_all_combinations(
    api_key: str,
    base_url: str,
    config: dict[str, Any],
    timeout: int = 30,
) -> list[dict[str, Any]]:
    """
    Executa buscas para cada combinação origem-destino conforme o config.
    Retorna todos os voos encontrados que atendem ao target_price.
    """
    origins = config.get("origins", [])
    destinations = config.get("destinations", [])
    dep_range = config.get("departure_date_range", {})
    ret_range = config.get("return_date_range", dep_range)
    target = config.get("target_price_brl")
    nights_min = config.get("nights_in_destination_min", 6)
    nights_max = config.get("nights_in_destination_max", 29)

    date_from = dep_range.get("start", "")
    date_to = dep_range.get("end", "")
    if not date_from or not date_to:
        logger.warning("Intervalo de datas não configurado em flights_config.json")
        return []

    all_results: list[dict[str, Any]] = []
    for origin in origins:
        for destination in destinations:
            flights = search_flights(
                api_key=api_key,
                base_url=base_url,
                origins=[origin],
                destinations=[destination],
                date_from=date_from,
                date_to=date_to,
                nights_in_dst_from=nights_min,
                nights_in_dst_to=nights_max,
                target_price=target,
                timeout=timeout,
            )
            all_results.extend(flights)

    return all_results
