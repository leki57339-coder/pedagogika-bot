import os
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from main import START_TEXT, button_click, start, start_keyboard


class StartMenuTests(unittest.IsolatedAsyncioTestCase):
    async def test_reply_uses_exact_text_and_five_rows_in_order(self):
        reply = AsyncMock()
        message = SimpleNamespace(chat=SimpleNamespace(type='private'), reply_text=reply)
        with patch.dict(os.environ, {'PEDAGOGIKA_CHANNEL_URL': '', 'PEDAGOGIKA_APP_URL': '', 'PEDAGOGIKA_SUPPORT_URL': ''}):
            await start(SimpleNamespace(message=message), None)
        args = reply.await_args
        self.assertEqual(args.args[0], START_TEXT)
        keys = args.kwargs['reply_markup'].inline_keyboard
        self.assertEqual([len(row) for row in keys], [1] * 5)
        pay, channel, gift, webapp, support = [row[0] for row in keys]
        self.assertEqual([button.text for button in (pay, channel, gift, webapp, support)], [
            '💳 Оплатить доступ', '🧁 Подробнее о канале', '🎁 Купить в подарок',
            '🌐 Перейти в приложение', '👩🏻‍💻 Служба поддержки'])
        self.assertEqual((pay.callback_data, channel.callback_data, gift.callback_data), ('access', 'channel', 'gift'))
        self.assertEqual(webapp.web_app.url, 'https://leki57339-coder.github.io/pedagogika/')
        self.assertEqual(support.url, 'https://t.me/pedagogikasupport_bot')

    def test_group_button_is_link(self):
        with patch.dict(os.environ, {'PEDAGOGIKA_APP_URL': 'https://example.com/app'}):
            button = start_keyboard(private=False).inline_keyboard[3][0]
            self.assertEqual(button.url, 'https://example.com/app')
            self.assertIsNone(button.web_app)

    async def test_purchase_buttons_do_not_charge(self):
        for action in ('access', 'gift'):
            query = SimpleNamespace(answer=AsyncMock(), data=action, message=SimpleNamespace(reply_text=AsyncMock()))
            await button_click(SimpleNamespace(callback_query=query), None)
            query.answer.assert_awaited_once()
            self.assertIn('Никаких списаний не будет.', query.message.reply_text.await_args.args[0])
