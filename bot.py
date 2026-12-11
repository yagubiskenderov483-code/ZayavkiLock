import os
import re
import asyncio
from telethon import TelegramClient, events, functions
from telethon.errors import SessionPasswordNeededError

API_ID = 36145277
API_HASH = '5c55025bbe54518fe0aef7ee8ec1455a'
BOT_TOKEN = '9122879402:AAEW_PPUCrz15uTGRQcKMZSfF2ZHnG_Re2I'

user_client = TelegramClient('user_session', API_ID, API_HASH)
bot_client = TelegramClient('bot_session', API_ID, API_HASH)

auth_state = {'step': 'idle', 'phone': None}


@bot_client.on(events.NewMessage)
async def handle_message(event):
    if not event.text:
        return
    text = event.text.strip()

    # 1. Процесс авторизации юзер-аккаунта через бота
    if text == '/login':
        auth_state['step'] = 'phone'
        await event.reply("Отправь свой номер телефона в формате `+79991234567` (или `+994...`):")
        return

    if auth_state['step'] == 'phone':
        auth_state['phone'] = text
        try:
            await user_client.send_code_request(text)
            auth_state['step'] = 'code'
            await event.reply("Код отправлен в Telegram! Напиши его сюда (если боишься, что ТГ заблокирует вход, введи с пробелами, например: `1 2 3 4 5`):")
        except Exception as e:
            auth_state['step'] = 'idle'
            await event.reply(f"Ошибка отправки кода: `{e}`")
        return

    if auth_state['step'] == 'code':
        code = text.replace(' ', '')
        try:
            await user_client.sign_in(auth_state['phone'], code)
            auth_state['step'] = 'idle'
            await event.reply("✅ Успешный вход! Теперь можешь кидать ссылки `t.me/nft/...`")
        except SessionPasswordNeededError:
            auth_state['step'] = 'password'
            await event.reply("У тебя включён облачный пароль (2FA). Отправь его сюда:")
        except Exception as e:
            auth_state['step'] = 'idle'
            await event.reply(f"Ошибка входа: `{e}`")
        return

    if auth_state['step'] == 'password':
        try:
            await user_client.sign_in(password=text)
            auth_state['step'] = 'idle'
            await event.reply("✅ Успешный вход с паролем! Кидай ссылки `t.me/nft/...`")
        except Exception as e:
            auth_state['step'] = 'idle'
            await event.reply(f"Ошибка пароля: `{e}`")
        return

    # 2. Основная работа: проверка ссылки на подарок
    if not await user_client.is_user_authorized():
        await event.reply("⚠️ Юзер-аккаунт ещё не авторизован. Напиши `/login`, чтобы войти.")
        return

    match = re.search(r'(?:t\.me/nft/)?([A-Za-z0-9]+-\d+)', text)
    if not match:
        await event.reply("Кинь ссылку вида `https://t.me/nft/Название-123`")
        return

    slug = match.group(1)

    try:
        res = await user_client(functions.payments.GetUniqueStarGiftRequest(slug=slug))
        gift = res.gift
        users_map = {u.id: u for u in res.users}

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
            owner_name = getattr(gift, 'owner_name', None) or "Скрыто"
            await event.reply(
                f"**Подарок:** `{slug}`\n"
                f"Владелец скрыл подарок из профиля, ID не отдаётся.\n"
                f"**Отображаемое имя:** `{owner_name}`"
            )

    except Exception as e:
        await event.reply(f"Ошибка при запросе `{slug}`:\n`{e}`")


async def main():
    await user_client.connect()
    await bot_client.start(bot_token=BOT_TOKEN)
    print("Бот запущен! Напиши /login боту в Telegram.")
    await bot_client.run_until_disconnected()


if __name__ == '__main__':
    asyncio.run(main())
