import re
import asyncio
from telethon import TelegramClient, events, functions

API_ID = 36145277
API_HASH = '5c55025bbe54518fe0aef7ee8ec1455a'
BOT_TOKEN = '9122879402:AAEW_PPUCrz15uTGRQcKMZSfF2ZHnG_Re2I'

# Юзербот (для запросов в MTProto) и обычный бот (для интерфейса)
user_client = TelegramClient('user_session', API_ID, API_HASH)
bot_client = TelegramClient('bot_session', API_ID, API_HASH)


@bot_client.on(events.NewMessage)
async def handle_message(event):
    if not event.text:
        return

    # Вытаскиваем slug из ссылки t.me/nft/PlushPepe-148 или из простого текста PlushPepe-148
    match = re.search(r'(?:t\.me/nft/)?([A-Za-z0-9]+-\d+)', event.text.strip())
    if not match:
        await event.reply("Кинь ссылку вида `https://t.me/nft/Название-123`")
        return

    slug = match.group(1)

    try:
        res = await user_client(functions.payments.GetUniqueStarGiftRequest(slug=slug))
        gift = res.gift
        users_map = {u.id: u for u in res.users}

        # Проверяем owner_id или host_id (если подарок открыт в профиле)
        peer = getattr(gift, 'owner_id', None) or getattr(gift, 'host_id', None)

        if peer and hasattr(peer, 'user_id'):
            uid = peer.user_id
            user = users_map.get(uid)
            username = f"@{user.username}" if (user and user.username) else "нет юзернейма"
            name = user.first_name if user else "Неизвестно"
            
            await event.reply(
                f"**Подарок:** `{slug}`\n"
                f"**ID:** `{uid}`\n"
                f"**Юзернейм:** {username}\n"
                f"**Имя:** [{name}](tg://user?id={uid})"
            )
        else:
            # Если подарок полностью скрыт из профиля
            owner_name = getattr(gift, 'owner_name', None) or "Скрыто"
            await event.reply(
                f"**Подарок:** `{slug}`\n"
                f"Владелец скрыл подарок из профиля, ID не отдаётся.\n"
                f"**Отображаемое имя:** `{owner_name}`"
            )

    except Exception as e:
        await event.reply(f"Ошибка при запросе `{slug}`:\n`{e}`")


async def main():
    print("Запуск юзер-сессии (при первом запуске введи номер телефона и код из ТГ)...")
    await user_client.start()
    
    print("Запуск бота @nstiqbfbot...")
    await bot_client.start(bot_token=BOT_TOKEN)
    
    print("Готово! Кидай ссылку боту.")
    await asyncio.gather(
        user_client.run_until_disconnected(),
        bot_client.run_until_disconnected()
    )


if __name__ == '__main__':
    asyncio.run(main())
