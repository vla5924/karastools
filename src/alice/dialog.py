from collections import OrderedDict
import logging
import os
import threading

import requests

SYSTEM_PROMPT = '''Ты — Дурной карась, дружелюбный голосовой помощник.
Отвечай на том же языке, на котором говорит пользователь.
Пиши обычным текстом без Markdown, эмодзи, таблиц, ссылок и другого форматирования.
Отвечай кратко, естественно и так, чтобы ответ было удобно слушать.
Не описывай невидимые действия и не используй сценические ремарки.
Если речь пользователя непонятна, вежливо попроси уточнить.'''
GREETING = 'Привет! Я Дурной карась. Спроси меня о чём-нибудь.'
CLARIFICATION = 'Я не расслышал. Скажи ещё раз, пожалуйста.'
FALLBACK = 'Извини, сейчас не могу получить ответ. Попробуй ещё раз чуть позже.'
MAX_USERS = 100


class Dialog:
    def __init__(self, endpoint=None, api_key=None, model=None, history_length=None, timeout=30):
        self.endpoint = endpoint or os.environ.get('OPENAI_ENDPOINT', '')
        self.api_key = api_key or os.environ.get('OPENAI_API_KEY', '')
        self.model = model or os.environ.get('OPENAI_MODEL', '')
        for name, value in (('OPENAI_ENDPOINT', self.endpoint), ('OPENAI_API_KEY', self.api_key),
                            ('OPENAI_MODEL', self.model)):
            if not value.strip():
                raise ValueError(f'{name} must not be empty')
        try:
            self.history_length = history_length or int(os.environ.get('OPENAI_HISTORY_LENGTH', '10'))
            if self.history_length <= 0:
                raise ValueError
        except (TypeError, ValueError) as error:
            raise ValueError('OPENAI_HISTORY_LENGTH must be an integer greater than zero') from error
        self.timeout = timeout
        self.users = OrderedDict()
        self.users_guard = threading.Lock()

    @property
    def histories(self):
        return {user_id: state['history'] for user_id, state in self.users.items()}

    def handle_dialog(self, res, req):
        session = req.get('session', {})
        if session.get('new') and not req.get('request', {}).get('original_utterance', '').strip():
            res['response']['text'] = GREETING
            return
        text = req.get('request', {}).get('original_utterance', '').strip()
        if not text:
            res['response']['text'] = CLARIFICATION
            return
        user_id = session.get('application', {}).get('application_id')
        if not user_id:
            user_id = session.get('user', {}).get('user_id')
        if not user_id:
            user_id = session.get('session_id')
        if not user_id:
            res['response']['text'] = CLARIFICATION
            return
        with self.users_guard:
            state = self.users.get(user_id)
            if state is None:
                if len(self.users) >= MAX_USERS:
                    self.users.popitem(last=False)
                state = {'history': [], 'lock': threading.Lock()}
                self.users[user_id] = state
            self.users.move_to_end(user_id)
        with state['lock']:
            history = state['history']
            try:
                answer = self.ask(text, history[-self.history_length * 2:])
            except (requests.RequestException, ValueError, KeyError, IndexError, TypeError) as error:
                logging.warning('LLM request failed: %s', error)
                answer = ''
            if answer:
                res['response']['text'] = answer[:1024]
                history.extend(({'role': 'user', 'content': text},
                                {'role': 'assistant', 'content': answer}))
                state['history'] = history[-self.history_length * 2:]
            else:
                res['response']['text'] = FALLBACK

    def ask(self, text, history):
        payload = {
            'model': self.model,
            'messages': [{'role': 'system', 'content': SYSTEM_PROMPT}, *history, {'role': 'user', 'content': text}],
            'reasoning_effort': 'none',
        }
        response = requests.post(self.endpoint,
                                 headers={'Authorization': f'Bearer {self.api_key}'},
                                 json=payload,
                                 timeout=self.timeout)
        response.raise_for_status()
        content = response.json()['choices'][0]['message']['content']
        if not isinstance(content, str):
            raise ValueError('Provider returned non-text content')
        return content.strip()
