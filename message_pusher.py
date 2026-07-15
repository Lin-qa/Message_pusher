from config_manager import load_config
from message_sender import send_default_messages


def main() -> None:
    config = load_config()
    send_default_messages(config)


if __name__ == "__main__":
    main()
