import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from OlivOSOnebotV11 import main, webuiAPI


PLUGIN_ROOT = Path(__file__).resolve().parents[1] / 'OlivOSOnebotV11'
APP_JSON = json.loads((PLUGIN_ROOT / 'app.json').read_text(encoding='utf-8'))
CONFIG_PATH = Path('plugin/data/OlivOSOnebotV11/config.json')


class _Proc(object):
    def __init__(self, restartable=True):
        self.logs = []
        self.restart_count = 0
        if restartable:
            self.set_restart = self._set_restart

    def _set_restart(self):
        self.restart_count += 1

    def log(self, level, message, segment):
        self.logs.append((level, message, segment))


class _Event(object):
    def __init__(self, namespace, event, payload=None, webui=True, request_id='req-1', data_payload=True):
        self.sent = []
        self.data = SimpleNamespace(namespace=namespace, event=event)
        if data_payload:
            self.data.payload = payload
        if webui:
            self.data.webui = {
                'request_id': request_id,
                'session': 'session-1',
                'payload': payload,
            }

    def send(self, target, request_id, payload):
        self.sent.append((target, request_id, payload))
        return True


def _bot(bot_id='123456', platform='qq', model='default'):
    return SimpleNamespace(
        id=bot_id,
        platform={'sdk': 'onebot', 'platform': platform, 'model': model},
    )


def _setup_accounts(proc=None):
    main.ProcObj = proc or _Proc()
    main.botInfoDict['bot-a'] = _bot('10001', 'qq', 'default')
    main.botInfoDict['bot-b'] = _bot('20002', 'telegram', 'bot')
    main.confDict['bot-a'] = {'hash': 'bot-a', 'port': 43000}
    main.confDict['bot-b'] = {'hash': 'bot-b', 'port': 43001}
    main.r_confDict['bot-a'] = {'hash': 'bot-a', 'path': []}
    main.r_confDict['bot-b'] = {'hash': 'bot-b', 'path': ['ws://127.0.0.1:8080/ws']}
    main.httpConfDict['bot-a'] = {'hash': 'bot-a', 'port': 5700, 'token': 'legacy-token'}
    main.httpConfDict['bot-b'] = {'hash': 'bot-b', 'port': None}
    main.r_httpConfDict['bot-a'] = {
        'hash': 'bot-a',
        'path': ['http://127.0.0.1:8081/http'],
        'secret': 'secret-a',
        'timeout': 2.5,
    }
    main.r_httpConfDict['bot-b'] = {'hash': 'bot-b', 'path': []}
    return main.ProcObj


def _state_payload():
    return {
        'routes': {
            'forward_ws': {
                'bot-a': {'port': 45000},
                'bot-b': {'port': None},
            },
            'reverse_ws': {
                'bot-a': {'path': ['ws://127.0.0.1:9000/onebot/v11/ws']},
                'bot-b': {'path': []},
            },
            'forward_http': {
                'bot-a': {'port': 5800, 'access_token': 'token-a'},
                'bot-b': {'port': None, 'access_token': ''},
            },
            'reverse_http': {
                'bot-a': {
                    'path': ['http://127.0.0.1:9001/onebot/v11/http'],
                    'secret': 'secret-new',
                    'timeout': 2.5,
                },
                'bot-b': {'path': [], 'secret': '', 'timeout': None},
            },
        }
    }


def test_app_json_declares_webui_and_resources_exist():
    raw = (PLUGIN_ROOT / 'app.json').read_bytes()
    assert not raw.startswith(b'\xef\xbb\xbf')
    assert APP_JSON['webui_config'] == [
        {
            'title': 'OneBot V11 配置',
            'type': 'iframe',
            'path': 'webui/index.html',
        }
    ]
    page = PLUGIN_ROOT / 'webui' / 'index.html'
    html = page.read_text(encoding='utf-8')
    assert page.is_file()
    assert 'olivos:plugin_event' in html
    assert webuiAPI.EVENT_STATE in html
    assert webuiAPI.EVENT_SAVE in html
    assert '<style>' in html and '<script>' in html

    from OlivOS.webUI import resourceAPI

    resources, pages = resourceAPI.declaration(str(PLUGIN_ROOT), APP_JSON)
    assert resources == ['webui/']
    assert pages == APP_JSON['webui_config']


def test_state_returns_accounts_and_all_routes():
    proc = _setup_accounts()
    event = _Event('OlivOSOnebotV11', webuiAPI.EVENT_STATE)

    assert webuiAPI.handle(event, proc) is True

    assert len(event.sent) == 1
    target, request_id, response = event.sent[0]
    assert target == 'webui' and request_id == 'req-1'
    assert response['ok'] is True
    result = response['result']
    assert result['version'] == APP_JSON['version']
    assert result['svn'] == APP_JSON['svn']
    assert result['accounts'] == [
        {
            'hash': 'bot-a',
            'platform': 'qq',
            'model': 'default',
            'sdk': 'onebot',
            'id': '10001',
            'label': 'qq|10001',
        },
        {
            'hash': 'bot-b',
            'platform': 'telegram',
            'model': 'bot',
            'sdk': 'onebot',
            'id': '20002',
            'label': 'telegram|20002',
        },
    ]
    assert result['routes'] == {
        'forward_ws': {
            'bot-a': {'port': 43000},
            'bot-b': {'port': 43001},
        },
        'reverse_ws': {
            'bot-a': {'path': []},
            'bot-b': {'path': ['ws://127.0.0.1:8080/ws']},
        },
        'forward_http': {
            'bot-a': {'port': 5700, 'access_token': 'legacy-token'},
            'bot-b': {'port': None, 'access_token': ''},
        },
        'reverse_http': {
            'bot-a': {
                'path': ['http://127.0.0.1:8081/http'],
                'secret': 'secret-a',
                'timeout': 2.5,
            },
            'bot-b': {'path': [], 'secret': '', 'timeout': None},
        },
    }


def test_state_falls_back_to_defaults_for_missing_route_entries():
    proc = _Proc()
    main.ProcObj = proc
    main.botInfoDict['bot-a'] = _bot()

    result = webuiAPI.build_state()

    assert result['routes']['forward_ws']['bot-a'] == {'port': 55009}
    assert result['routes']['reverse_ws']['bot-a'] == {'path': []}
    assert result['routes']['forward_http']['bot-a'] == {'port': None, 'access_token': ''}
    assert result['routes']['reverse_http']['bot-a'] == {
        'path': [],
        'secret': '',
        'timeout': None,
    }


def test_state_handles_incomplete_bot_info():
    proc = _Proc()
    main.ProcObj = proc
    main.botInfoDict['bot-z'] = SimpleNamespace()

    result = webuiAPI.build_state()

    assert result['accounts'] == [
        {
            'hash': 'bot-z',
            'platform': '',
            'model': '',
            'sdk': '',
            'id': '',
            'label': 'bot-z',
        }
    ]


def test_save_updates_runtime_configs_writes_file_and_restarts():
    proc = _setup_accounts()
    event = _Event('OlivOSOnebotV11', webuiAPI.EVENT_SAVE, _state_payload())

    assert webuiAPI.handle(event, proc) is True

    target, request_id, response = event.sent[0]
    assert target == 'webui' and request_id == 'req-1'
    assert response['ok'] is True
    result = response['result']
    assert result['restart_requested'] is True
    assert '重载' in result['message']
    assert proc.restart_count == 1

    assert main.confDict == {
        'bot-a': {'hash': 'bot-a', 'port': 45000},
        'bot-b': {'hash': 'bot-b', 'port': None},
    }
    assert main.r_confDict == {
        'bot-a': {'hash': 'bot-a', 'path': ['ws://127.0.0.1:9000/onebot/v11/ws']},
        'bot-b': {'hash': 'bot-b', 'path': []},
    }
    assert main.httpConfDict == {
        'bot-a': {'hash': 'bot-a', 'port': 5800, 'access_token': 'token-a'},
        'bot-b': {'hash': 'bot-b', 'port': None},
    }
    assert main.r_httpConfDict == {
        'bot-a': {
            'hash': 'bot-a',
            'path': ['http://127.0.0.1:9001/onebot/v11/http'],
            'secret': 'secret-new',
            'timeout': 2.5,
        },
        'bot-b': {'hash': 'bot-b', 'path': []},
    }

    saved = json.loads(CONFIG_PATH.read_text(encoding='utf-8'))
    assert saved == {
        'route': [
            {'hash': 'bot-a', 'port': 45000},
            {'hash': 'bot-b', 'port': None},
        ],
        'r-route': [
            {'hash': 'bot-a', 'path': ['ws://127.0.0.1:9000/onebot/v11/ws']},
            {'hash': 'bot-b', 'path': []},
        ],
        'http-route': [
            {'hash': 'bot-a', 'port': 5800, 'access_token': 'token-a'},
            {'hash': 'bot-b', 'port': None},
        ],
        'r-http-route': [
            {
                'hash': 'bot-a',
                'path': ['http://127.0.0.1:9001/onebot/v11/http'],
                'secret': 'secret-new',
                'timeout': 2.5,
            },
            {'hash': 'bot-b', 'path': []},
        ],
    }
    assert result['routes']['forward_http']['bot-a'] == {
        'port': 5800,
        'access_token': 'token-a',
    }


def test_save_partial_section_preserves_other_values():
    proc = _setup_accounts()

    result = webuiAPI.save_state(
        {'routes': {'forward_ws': {'bot-a': {'port': 45001}}}},
        proc,
    )

    assert result['restart_requested'] is True
    assert main.confDict['bot-a']['port'] == 45001
    assert main.confDict['bot-b']['port'] == 43001
    assert main.r_confDict['bot-b']['path'] == ['ws://127.0.0.1:8080/ws']
    assert main.httpConfDict['bot-a'] == {
        'hash': 'bot-a',
        'port': 5700,
        'token': 'legacy-token',
    }
    assert main.r_httpConfDict['bot-a']['secret'] == 'secret-a'


def test_save_migrates_legacy_token_when_forward_http_saved():
    proc = _setup_accounts()

    webuiAPI.save_state(
        {'routes': {'forward_http': {'bot-a': {'port': 5701}}}},
        proc,
    )

    assert main.httpConfDict['bot-a'] == {
        'hash': 'bot-a',
        'port': 5701,
        'access_token': 'legacy-token',
    }
    saved = json.loads(CONFIG_PATH.read_text(encoding='utf-8'))
    assert saved['http-route'][0] == {
        'hash': 'bot-a',
        'port': 5701,
        'access_token': 'legacy-token',
    }


def test_save_normalizes_paths_secrets_and_timeouts():
    proc = _setup_accounts()

    result = webuiAPI.save_state(
        {
            'routes': {
                'forward_ws': {'bot-a': {'port': '45002'}},
                'reverse_ws': {
                    'bot-a': {
                        'path': [' ws://127.0.0.1:9000/a ', '', '   ', 'wss://example.com/ws'],
                    }
                },
                'forward_http': {
                    'bot-a': {'port': '5801', 'access_token': '  token-b  '},
                },
                'reverse_http': {
                    'bot-a': {
                        'path': [' https://example.com/onebot ', ''],
                        'secret': '  secret-b  ',
                        'timeout': '3',
                    }
                },
            }
        },
        proc,
    )

    assert main.confDict['bot-a']['port'] == 45002
    assert main.r_confDict['bot-a']['path'] == [
        'ws://127.0.0.1:9000/a',
        'wss://example.com/ws',
    ]
    assert main.httpConfDict['bot-a'] == {
        'hash': 'bot-a',
        'port': 5801,
        'access_token': 'token-b',
    }
    assert main.r_httpConfDict['bot-a'] == {
        'hash': 'bot-a',
        'path': ['https://example.com/onebot'],
        'secret': 'secret-b',
        'timeout': 3,
    }
    assert result['routes']['reverse_http']['bot-a']['timeout'] == 3

    webuiAPI.save_state(
        {
            'routes': {
                'forward_http': {'bot-a': {'access_token': ''}},
                'reverse_http': {
                    'bot-a': {'secret': '', 'timeout': ''},
                },
            }
        },
        proc,
    )
    assert main.httpConfDict['bot-a'] == {'hash': 'bot-a', 'port': 5801}
    assert main.r_httpConfDict['bot-a'] == {
        'hash': 'bot-a',
        'path': ['https://example.com/onebot'],
    }


@pytest.mark.parametrize('payload', [
    None,
    [],
    {},
    {'routes': {}},
    {'routes': []},
    {'routes': {'unknown': {}}},
    {'routes': {'forward_ws': []}},
])
def test_save_rejects_malformed_payload(payload):
    proc = _setup_accounts()

    with pytest.raises(webuiAPI.WebUIError):
        webuiAPI.save_state(payload, proc)

    assert proc.restart_count == 0
    assert main.confDict['bot-a']['port'] == 43000
    assert not CONFIG_PATH.exists()


def test_save_without_accounts_is_rejected():
    proc = _Proc()
    main.ProcObj = proc

    with pytest.raises(webuiAPI.WebUIError, match='当前没有可用账号'):
        webuiAPI.save_state({'routes': {'forward_ws': {}}}, proc)

    assert not CONFIG_PATH.exists()


@pytest.mark.parametrize('port', [0, 65536, -1, 'abc', '1.5', True, 1.5, [], {}])
def test_save_rejects_invalid_ports(port):
    proc = _setup_accounts()

    with pytest.raises(webuiAPI.WebUIError, match='正向 WS 端口'):
        webuiAPI.save_state(
            {'routes': {'forward_ws': {'bot-a': {'port': port}}}},
            proc,
        )

    assert main.confDict['bot-a']['port'] == 43000
    assert proc.restart_count == 0
    assert not CONFIG_PATH.exists()


@pytest.mark.parametrize('port', [0, 65536, 'abc'])
def test_save_rejects_invalid_http_ports(port):
    proc = _setup_accounts()

    with pytest.raises(webuiAPI.WebUIError, match='正向 HTTP 端口'):
        webuiAPI.save_state(
            {'routes': {'forward_http': {'bot-a': {'port': port}}}},
            proc,
        )

    assert main.httpConfDict['bot-a']['port'] == 5700
    assert proc.restart_count == 0


def test_save_rejects_duplicate_ports_across_ws_and_http():
    proc = _setup_accounts()

    with pytest.raises(webuiAPI.WebUIError, match='端口 45000 重复'):
        webuiAPI.save_state(
            {
                'routes': {
                    'forward_ws': {'bot-a': {'port': 45000}},
                    'forward_http': {'bot-b': {'port': 45000}},
                }
            },
            proc,
        )

    assert main.confDict['bot-a']['port'] == 43000
    assert main.httpConfDict['bot-b']['port'] is None
    assert proc.restart_count == 0
    assert not CONFIG_PATH.exists()


@pytest.mark.parametrize('paths', [
    'ws://127.0.0.1:8080/ws',
    ['http://127.0.0.1:8080/ws'],
    ['ws://'],
    ['ws:///no-host'],
    ['ws://127.0.0.1:8080/has space'],
    ['ws://127.0.0.1:8080/a\nb'],
    [123],
    [None],
    ['ws://' + 'a' * 2100],
])
def test_save_rejects_invalid_reverse_ws_paths(paths):
    proc = _setup_accounts()

    with pytest.raises(webuiAPI.WebUIError, match='反向 WS 地址'):
        webuiAPI.save_state(
            {'routes': {'reverse_ws': {'bot-a': {'path': paths}}}},
            proc,
        )

    assert main.r_confDict['bot-a']['path'] == []
    assert proc.restart_count == 0


@pytest.mark.parametrize('paths', [
    ['ws://127.0.0.1:8080/http'],
    ['ftp://example.com/http'],
    ['http://'],
    'http://127.0.0.1:8080/http',
])
def test_save_rejects_invalid_reverse_http_paths(paths):
    proc = _setup_accounts()

    with pytest.raises(webuiAPI.WebUIError, match='反向 HTTP 地址'):
        webuiAPI.save_state(
            {'routes': {'reverse_http': {'bot-a': {'path': paths}}}},
            proc,
        )

    assert main.r_httpConfDict['bot-a']['path'] == ['http://127.0.0.1:8081/http']
    assert proc.restart_count == 0


def test_save_rejects_too_many_paths():
    proc = _setup_accounts()
    paths = ['ws://127.0.0.1:8080/%d' % index for index in range(webuiAPI.MAX_PATHS + 1)]

    with pytest.raises(webuiAPI.WebUIError, match='最多 64 条'):
        webuiAPI.save_state(
            {'routes': {'reverse_ws': {'bot-a': {'path': paths}}}},
            proc,
        )


@pytest.mark.parametrize('timeout', [0, -1, '0', '-2', 'abc', 'nan', 'inf', 3601, True, [], {}])
def test_save_rejects_invalid_timeouts(timeout):
    proc = _setup_accounts()

    with pytest.raises(webuiAPI.WebUIError, match='超时'):
        webuiAPI.save_state(
            {'routes': {'reverse_http': {'bot-a': {'timeout': timeout}}}},
            proc,
        )

    assert main.r_httpConfDict['bot-a']['timeout'] == 2.5
    assert proc.restart_count == 0


@pytest.mark.parametrize('secret', [
    123,
    ['secret'],
    'a' * (webuiAPI.MAX_SECRET_LENGTH + 1),
    'line\nbreak',
])
def test_save_rejects_invalid_secrets(secret):
    proc = _setup_accounts()

    with pytest.raises(webuiAPI.WebUIError, match='密钥'):
        webuiAPI.save_state(
            {'routes': {'reverse_http': {'bot-a': {'secret': secret}}}},
            proc,
        )

    assert main.r_httpConfDict['bot-a']['secret'] == 'secret-a'
    assert proc.restart_count == 0


def test_save_rejects_invalid_access_token():
    proc = _setup_accounts()

    with pytest.raises(webuiAPI.WebUIError, match='访问令牌'):
        webuiAPI.save_state(
            {'routes': {'forward_http': {'bot-a': {'access_token': 123}}}},
            proc,
        )

    assert main.httpConfDict['bot-a']['token'] == 'legacy-token'
    assert proc.restart_count == 0


@pytest.mark.parametrize('section,entry', [
    ('forward_ws', {'port': 45000}),
    ('reverse_ws', {'path': []}),
    ('forward_http', {'port': 5800}),
    ('reverse_http', {'path': [], 'secret': '', 'timeout': None}),
])
def test_save_rejects_unknown_accounts_and_non_object_entries(section, entry):
    proc = _setup_accounts()

    with pytest.raises(webuiAPI.WebUIError, match='未知账号'):
        webuiAPI.save_state({'routes': {section: {'missing': entry}}}, proc)

    with pytest.raises(webuiAPI.WebUIError, match='配置数据格式错误'):
        webuiAPI.save_state({'routes': {section: {'bot-a': []}}}, proc)

    assert proc.restart_count == 0
    assert not CONFIG_PATH.exists()


def test_save_without_restart_capability_reports_saved():
    proc = _setup_accounts(_Proc(restartable=False))

    result = webuiAPI.save_state(_state_payload(), proc)

    assert result['restart_requested'] is False
    assert result['message'] == '配置已保存。'
    assert len(proc.logs) == 1
    assert CONFIG_PATH.exists()


def test_handle_unknown_event_returns_error():
    proc = _setup_accounts()
    event = _Event('OlivOSOnebotV11', 'OlivOSOnebotV11_WebUI_Unknown', {})

    assert webuiAPI.handle(event, proc) is True

    assert event.sent == [
        ('webui', 'req-1', {'ok': False, 'error': '未知的 WebUI 事件'}),
    ]


def test_handle_validation_error_returns_error_envelope():
    proc = _setup_accounts()
    event = _Event(
        'OlivOSOnebotV11',
        webuiAPI.EVENT_SAVE,
        {'routes': {'forward_ws': {'bot-a': {'port': 0}}}},
    )

    assert webuiAPI.handle(event, proc) is True

    assert len(event.sent) == 1
    assert event.sent[0][2]['ok'] is False
    assert '正向 WS 端口' in event.sent[0][2]['error']
    assert proc.restart_count == 0


def test_handle_unexpected_error_is_logged():
    proc = _setup_accounts()
    event = _Event('OlivOSOnebotV11', webuiAPI.EVENT_STATE)

    def broken_state():
        raise RuntimeError('boom')

    original = webuiAPI.build_state
    webuiAPI.build_state = broken_state
    try:
        assert webuiAPI.handle(event, proc) is True
    finally:
        webuiAPI.build_state = original

    assert event.sent == [
        ('webui', 'req-1', {'ok': False, 'error': '处理失败，请查看 OlivOS 日志'}),
    ]
    assert proc.logs and proc.logs[-1][0] == 4
    assert 'boom' in proc.logs[-1][1]


def test_handle_ignores_other_namespaces_and_plain_menu_events():
    proc = _setup_accounts()
    other = _Event('OtherPlugin', webuiAPI.EVENT_STATE)
    plain = _Event('OlivOSOnebotV11', webuiAPI.EVENT_STATE, webui=False)

    assert webuiAPI.handle(other, proc) is False
    assert webuiAPI.handle(plain, proc) is False
    assert other.sent == [] and plain.sent == []


def test_handle_ignores_invalid_request_id_without_crashing():
    proc = _setup_accounts()
    for request_id in ('', None, 123, 'a' * 129):
        event = _Event('OlivOSOnebotV11', webuiAPI.EVENT_STATE, request_id=request_id)
        assert webuiAPI.handle(event, proc) is True
        assert event.sent == []


def test_handle_reads_payload_from_webui_context_when_shortcut_missing():
    proc = _setup_accounts()
    event = _Event(
        'OlivOSOnebotV11',
        webuiAPI.EVENT_SAVE,
        _state_payload(),
        data_payload=False,
    )

    assert webuiAPI.handle(event, proc) is True
    assert event.sent[0][2]['ok'] is True
    assert main.confDict['bot-a']['port'] == 45000


def test_handle_log_errors_are_tolerated():
    class _BrokenLogger(object):
        def log(self, level, message, segment):
            raise RuntimeError('logger down')

    proc = _BrokenLogger()
    event = _Event('OlivOSOnebotV11', 'OlivOSOnebotV11_WebUI_Unknown', {})

    assert webuiAPI.handle(event, proc) is True
    assert event.sent[0][2]['ok'] is False


def test_menu_event_with_webui_context_uses_webui_handler(monkeypatch):
    proc = _setup_accounts()
    calls = []

    def fake_handle(plugin_event, Proc):
        calls.append((plugin_event, Proc))
        return True

    monkeypatch.setattr(webuiAPI, 'handle', fake_handle)
    event = _Event('OlivOSOnebotV11', webuiAPI.EVENT_STATE, {})

    main.Event.menu(event, proc)

    assert calls == [(event, proc)]


def test_plain_menu_event_does_not_use_webui_handler(monkeypatch):
    proc = _setup_accounts()
    calls = []
    monkeypatch.setattr(webuiAPI, 'handle', lambda event, Proc: calls.append(event))
    monkeypatch.setattr(main.platform, 'system', lambda: 'Linux')
    event = _Event('OlivOSOnebotV11', 'OlivOSOnebotV11_001', webui=False)

    main.Event.menu(event, proc)

    assert calls == []
