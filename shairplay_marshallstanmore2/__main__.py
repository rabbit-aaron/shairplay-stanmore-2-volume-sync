import asyncio
import signal

from ragdoll import env
import aiomqtt
import logging.config

logger = logging.getLogger("shairplay_stanmore2")


class Settings(env.EnvSetting):
    MQTT_HOSTNAME = env.StrEnv("127.0.0.1")
    MQTT_PORT = env.IntEnv(1883)
    MQTT_USERNAME = env.StrEnv(None)
    MQTT_PASSWORD = env.StrEnv(None)
    MQTT_RETAIN = env.BoolEnv(False)
    STANMORE2_VOLUME_COMMAND_TOPIC = env.StrEnv("stanmore2/command/set_volume")
    SHAIRPLAY_VOLUME_TOPIC = env.StrEnv()


def db_to_int(db: float, min_db: float = -30.0) -> int:
    if db <= min_db:
        return 0

    return int((db + 30.0) * 32.0 / 30.0)


def msg_to_marshall_volume(msg_str) -> int:
    return db_to_int(float(msg_str.split(",")[0]))


async def ble_volume(message):
    message_body = message.payload.decode()
    logger.info("MQTT volume message: %s", message_body)
    return msg_to_marshall_volume(message_body)


async def main() -> int:
    client = aiomqtt.Client(
        hostname=Settings.MQTT_HOSTNAME,
        port=Settings.MQTT_PORT,
        username=Settings.MQTT_USERNAME,
        password=Settings.MQTT_PASSWORD,
    )
    async with client:
        await client.subscribe(Settings.SHAIRPLAY_VOLUME_TOPIC)
        async for message in client.messages:
            volume = await ble_volume(message)
            logger.info(f"Publishing to {Settings.STANMORE2_VOLUME_COMMAND_TOPIC}: {volume!r}")
            await client.publish(
                Settings.STANMORE2_VOLUME_COMMAND_TOPIC,
                str(volume),
                retain=Settings.MQTT_RETAIN,
            )

    return 0


def on_sigterm_received(signum, frame):
    logger.info("SIGTERM received")
    raise SystemExit(1)


def connect_signals():
    signal.signal(signal.SIGTERM, on_sigterm_received)


def configure_logging():
    logging.config.dictConfig(
        {
            "version": 1,
            "formatters": {
                "default": {
                    "format": "[%(asctime)s.%(msecs)03d][%(name)s][%(levelname)s][%(message)s]",
                    "datefmt": "%Y-%m-%dT%H:%M:%S",
                },
            },
            "handlers": {
                "console": {
                    "class": "logging.StreamHandler",
                    "stream": "ext://sys.stdout",
                    "formatter": "default",
                },
            },
            "loggers": {
                "shairplay_stanmore2": {
                    "level": "INFO",
                    "handlers": ["console"],
                    "propagate": False,
                },
            },
        }
    )


if __name__ == "__main__":
    connect_signals()
    configure_logging()
    raise SystemExit(asyncio.run(main()))
