from pyrogram import utils


def fix_pyrogram_peer_validation():
    """
    Исправления ошибки неправильного определения типа чата у `Pyrogram`.
    Должен вызываться перед инициализацией `TelegramBotService`.
    Исправляет `ValueError` на корректный supergroup.chat_id, начинающегося
    с `-100*` (int).
    """

    def get_peer_type_fixed(peer_id: int) -> str:
        peer_id_str = str(peer_id)

        if not peer_id_str.startswith("-"):
            return "user"
        if peer_id_str.startswith("-100"):
            return "channel"
        return "chat"

    utils.get_peer_type = get_peer_type_fixed
