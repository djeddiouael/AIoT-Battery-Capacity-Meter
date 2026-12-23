"""Broker MQTT local minimal pour les tests E2E - Equipe 09.

Lance amqtt (broker MQTT 3.1.1 pur Python) avec amqtt_broker.yaml
(anonymous, SANS ACL) quand Docker/Mosquitto n'est pas disponible.
A n'utiliser QUE pour les tests locaux ; la demonstration utilise
fog/mosquitto/config (authentification + ACL + TLS).

Usage : python scripts/validation/local_mqtt_broker.py [--config amqtt_broker.yaml]
"""

from __future__ import annotations

import argparse
import asyncio
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from amqtt.broker import Broker  # noqa: E402
from amqtt.utils import read_yaml_config  # noqa: E402

logging.basicConfig(level=logging.WARNING)


async def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default=str(Path(__file__).with_name("amqtt_broker.yaml")))
    args = ap.parse_args()

    config = read_yaml_config(args.config)
    broker = Broker(config)
    await broker.start()
    print(f"[broker] MQTT demarre (config: {args.config}) - TEST UNIQUEMENT, sans auth")
    try:
        await asyncio.Event().wait()
    except (KeyboardInterrupt, asyncio.CancelledError):
        await broker.shutdown()


if __name__ == "__main__":
    asyncio.run(main())
