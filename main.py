"""
Orquestrador e Agendador Principal

Executa o job de busca de voos a cada 1 hora usando APScheduler.
Em caso de erro, registra no log e tenta novamente na próxima execução.
Logging vai para stdout para ser capturado por docker logs.
"""

import logging
import sys
from pathlib import Path

from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.triggers.interval import IntervalTrigger

import config
from database import (
    get_lowest_price,
    init_db,
    is_new_lowest_price,
    save_lowest_price,
)
from flight_search import search_all_combinations
from telegram_notifier import send_alert

# Logging para stdout (docker logs)
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)],
    stream=sys.stdout,
)
logger = logging.getLogger(__name__)


def run_flight_check() -> None:
    """
    Job principal: busca voos, compara com histórico e envia alertas
    quando encontra preços menores que o último registrado.
    """
    logger.info("Iniciando verificação de voos...")

    try:
        flights_config = config.load_flights_config()
    except FileNotFoundError as e:
        logger.error("%s", e)
        return

    # Inicializa o banco se necessário
    config.DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)
    init_db(config.DATABASE_PATH)

    try:
        flights = search_all_combinations(
            api_key=config.FLIGHT_API_KEY,
            base_url=config.TEQUILA_BASE_URL,
            config=flights_config,
            timeout=config.FLIGHT_API_TIMEOUT,
        )
    except Exception as e:
        logger.exception("Erro ao buscar voos: %s", e)
        return

    if not flights:
        logger.info("Nenhum voo encontrado dentro do critério de preço.")
        return

    logger.info("Encontrados %d voos. Verificando alertas...", len(flights))

    for flight in flights:
        origin = flight.get("origin", "")
        destination = flight.get("destination", "")
        departure = flight.get("departure_date", "")
        return_date = flight.get("return_date") or ""
        price = flight.get("price", 0)

        if not is_new_lowest_price(
            config.DATABASE_PATH,
            origin,
            destination,
            departure,
            return_date,
            price,
        ):
            continue

        # Busca preço anterior para exibir na mensagem
        previous = get_lowest_price(
            config.DATABASE_PATH, origin, destination, departure, return_date
        )

        success = send_alert(
            bot_token=config.TELEGRAM_BOT_TOKEN,
            chat_id=config.TELEGRAM_CHAT_ID,
            flight=flight,
            previous_price=previous,
        )

        if success:
            save_lowest_price(
                config.DATABASE_PATH,
                origin=origin,
                destination=destination,
                departure_date=departure,
                return_date=return_date or None,
                price=price,
                airline=flight.get("airline", ""),
                booking_link=flight.get("booking_link", ""),
            )

    logger.info("Verificação concluída.")


def main() -> None:
    """Inicia o scheduler para rodar a cada 1 hora."""
    logger.info("Monitor de voos iniciado. Job agendado a cada 1 hora.")

    scheduler = BlockingScheduler()
    scheduler.add_job(
        run_flight_check,
        trigger=IntervalTrigger(hours=1),
        id="flight_check",
        next_run_time=None,  # Primeira execução imediata
    )

    # Executa uma vez imediatamente ao subir
    run_flight_check()

    try:
        scheduler.start()
    except (KeyboardInterrupt, SystemExit):
        logger.info("Encerrando monitor de voos...")


if __name__ == "__main__":
    main()
