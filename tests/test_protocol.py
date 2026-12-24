import asyncio
import json
from types import SimpleNamespace

import pytest
import websockets

from OlivOSOnebotV11 import (
    eventRouter,
    httpPost,
    httpServer,
    main,
    protocolAPI,
    websocketLink,
    websocketServer,
)


class _Proc(object):
    def __init__(self):
        self.logs = []

    def log(self, level, message, segment):
        self.logs.append((level, message, segment))


class _Sink(object):
    def __init__(self, accept_events=True):
        self.messages = []
        if not accept_events:
            self.accept_events = False

    def sendMessage(self, message):
        self.messages.append(message)

    def send(self, message):
        self.messages.append(message)


class _LoginEvent(object):
    def __init__(self, sdk_event, log):
        self.bot_info = sdk_event.bot_info

    def get_login_info(self):
        return {
            'active': True,
            'data': {'id': '42', 'name': 'Alice'},
        }


def _setup_bot(proc=None):
    proc = proc or _Proc()
    main.ProcObj = proc
    main.botInfoDict['bot-a'] = SimpleNamespace(
        hash='bot-a',
        id=42,
        platform={'sdk': 'onebot', 'platform': 'qq', 'model': 'default'},
    )
    main.confDict['bot-a'] = {'hash': 'bot-a', 'port': 43000}
    return proc


async def _wait_until(predicate, timeout=2.0):
    loop = asyncio.get_running_loop()
    deadline = loop.time() + timeout
    while not predicate():
        if loop.time() >= deadline:
            raise AssertionError('condition was not met before timeout')
        await asyncio.sleep(0.01)


def _handshake_status(error):
    response = getattr(error, 'response', None)
    status = getattr(response, 'status_code', None)
    if status is None:
        status = getattr(error, 'status_code', None)
    return status


def _emit_heartbeat(proc):
    plugin_event = SimpleNamespace(
        bot_info=SimpleNamespace(hash='bot-a'),
        base_info={'self_id': '42', 'time': 1700000000},
        data=None,
    )
    eventRouter.rxEvent('heartbeat', plugin_event, proc).doRouter()


def test_protocol_helpers_cover_host_token_path_and_interval():
    assert protocolAPI.get_host({}) == '0.0.0.0'
    assert protocolAPI.get_host({'host': ' 127.0.0.1 '}) == '127.0.0.1'
    assert protocolAPI.get_host({'host': '[::1]'}) == '::1'
    assert protocolAPI.get_host({'host': ''}) == '0.0.0.0'
    assert protocolAPI.get_host({'host': 123}) == '0.0.0.0'
    assert protocolAPI.display_host('0.0.0.0') == 'localhost'
    assert protocolAPI.display_host('127.0.0.1') == '127.0.0.1'
    assert protocolAPI.display_host('::1') == '[::1]'

    assert protocolAPI.get_access_token({}) == ''
    assert protocolAPI.get_access_token({'access_token': 'a'}) == 'a'
    assert protocolAPI.get_access_token({'token': 'legacy'}) == 'legacy'
    assert protocolAPI.get_access_token({'access_token': '', 'token': 'legacy'}) == 'legacy'

    assert protocolAPI.extract_header_token({'Authorization': 'Bearer token-a'}) == 'token-a'
    assert protocolAPI.extract_header_token({'authorization': 'bearer   token-a'}) == 'token-a'
    assert protocolAPI.extract_header_token({'Authorization': 'Basic abc'}) is None
    assert protocolAPI.extract_header_token(None) is None
    assert protocolAPI.extract_query_token({'access_token': ['token-a']}) == 'token-a'
    assert protocolAPI.extract_query_token({'access_token': 'token-a'}) == 'token-a'
    assert protocolAPI.extract_query_token({}) is None
    assert protocolAPI.extract_request_token(path='/?access_token=token-a') == 'token-a'

    assert protocolAPI.check_token('', None) is None
    assert int(protocolAPI.check_token('token-a', None)) == 401
    assert int(protocolAPI.check_token('token-a', 'wrong')) == 403
    assert protocolAPI.check_token('token-a', 'token-a') is None
    assert int(protocolAPI.check_request_auth(
        {'access_token': 'token-a'},
        headers={'Authorization': 'Bearer wrong'}
    )) == 403
    assert protocolAPI.check_request_auth(
        {'access_token': 'token-a'},
        headers={'Authorization': 'Bearer token-a'}
    ) is None

    assert protocolAPI.ws_role('/') == 'universal'
    assert protocolAPI.ws_role('/api') == 'api'
    assert protocolAPI.ws_role('/api/') == 'api'
    assert protocolAPI.ws_role('/event?x=1') == 'event'
    assert protocolAPI.ws_role('/event/') == 'event'
    assert protocolAPI.ws_role('/other') is None
    assert protocolAPI.ws_role('') == 'universal'

    assert protocolAPI.reconnect_interval({}) == 2.0
    assert protocolAPI.reconnect_interval({'reconnect_interval': 1}) == 1.0
    assert protocolAPI.reconnect_interval({'reconnect_interval': '1.5'}) == 1.5
    assert protocolAPI.reconnect_interval({'reconnect_interval': 0}) == 2.0
    assert protocolAPI.reconnect_interval({'reconnect_interval': 'bad'}) == 2.0

    status, headers, body = protocolAPI.rejection_response(401, 'Unauthorized')
    assert status == 401
    assert body == b'Unauthorized'
    assert ('Content-Length', '12') in headers


def test_http_server_binds_configured_host():
    default_server = httpServer.create_server({
        'hash': 'bot-a',
        'port': httpServer.get_free_port(),
    })
    try:
        assert default_server.server_address[0] == '0.0.0.0'
    finally:
        default_server.server_close()
    local_server = httpServer.create_server({
        'hash': 'bot-a',
        'port': httpServer.get_free_port(),
        'host': '127.0.0.1',
    })
    try:
        assert local_server.server_address[0] == '127.0.0.1'
    finally:
        local_server.server_close()


def test_init_bot_info_preserves_host_tokens_and_reconnect_interval(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    config_path = tmp_path / 'plugin/data/OlivOSOnebotV11/config.json'
    config_path.parent.mkdir(parents=True)
    config_path.write_text(
        json.dumps({
            'route': [
                {
                    'hash': 'bot-a',
                    'host': '127.0.0.1',
                    'port': 43000,
                    'access_token': 'ws-token',
                }
            ],
            'r-route': [
                {
                    'hash': 'bot-a',
                    'path': ['ws://127.0.0.1:8080/ws'],
                    'access_token': 'rws-token',
                    'reconnect_interval': 1.5,
                }
            ],
            'http-route': [
                {
                    'hash': 'bot-a',
                    'host': 'localhost',
                    'port': 5700,
                    'access_token': 'http-token',
                }
            ],
        }),
        encoding='utf-8',
    )

    route, reverse_route = eventRouter.initBotInfo({'bot-a': object()})
    http_route, _ = eventRouter.initHttpBotInfo({'bot-a': object()})

    assert route == {
        'bot-a': {
            'hash': 'bot-a',
            'host': '127.0.0.1',
            'port': 43000,
            'access_token': 'ws-token',
        }
    }
    assert reverse_route == {
        'bot-a': {
            'hash': 'bot-a',
            'path': ['ws://127.0.0.1:8080/ws'],
            'access_token': 'rws-token',
            'reconnect_interval': 1.5,
        }
    }
    assert http_route == {
        'bot-a': {
            'hash': 'bot-a',
            'host': 'localhost',
            'port': 5700,
            'access_token': 'http-token',
        }
    }


def test_save_bot_info_round_trips_host_for_http_route(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    route = {'bot-a': {'hash': 'bot-a', 'host': '127.0.0.1', 'port': 43000, 'access_token': 'ws'}}
    reverse_route = {
        'bot-a': {
            'hash': 'bot-a',
            'path': [],
            'access_token': 'rws',
            'reconnect_interval': 3,
        }
    }
    http_route = {'bot-a': {'hash': 'bot-a', 'host': '127.0.0.1', 'port': 5700, 'access_token': 'http'}}
    reverse_http_route = {'bot-a': {'hash': 'bot-a', 'path': []}}

    eventRouter.saveBotInfo(route, reverse_route, http_route, reverse_http_route)
    saved = json.loads(
        (tmp_path / 'plugin/data/OlivOSOnebotV11/config.json').read_text(encoding='utf-8')
    )

    assert saved['route'] == [route['bot-a']]
    assert saved['r-route'] == [reverse_route['bot-a']]
    assert saved['http-route'] == [http_route['bot-a']]
    assert saved['r-http-route'] == [reverse_http_route['bot-a']]


def test_websocket_server_enforces_paths_and_access_token(monkeypatch):
    _setup_bot()
    monkeypatch.setattr(eventRouter.OlivOS.API, 'Event', _LoginEvent)
    port = websocketServer.get_free_port()
    server_this = {
        'hash': 'bot-a',
        'host': '127.0.0.1',
        'port': port,
        'access_token': 'token-a',
    }
    main.confDict['bot-a'] = server_this

    async def scenario():
        serve_task = asyncio.create_task(websocketServer.serve(server_this))
        try:
            await _wait_until(lambda: websocketServer.server is not None)

            async def rejected(path, headers=None):
                try:
                    async with websockets.connect(
                        'ws://127.0.0.1:%d%s' % (port, path),
                        additional_headers=headers,
                    ):
                        return None
                except Exception as exc:
                    return _handshake_status(exc)

            assert await rejected('/', None) == 401
            assert await rejected('/', {'Authorization': 'Bearer wrong'}) == 403
            assert await rejected('/', {'Authorization': 'Bearer token-a'}) is None
            assert await rejected('/unknown', {'Authorization': 'Bearer token-a'}) == 404

            query_url = 'ws://127.0.0.1:%d/?access_token=token-a' % port
            async with websockets.connect(query_url) as connection:
                lifecycle = json.loads(await asyncio.wait_for(connection.recv(), timeout=2))
                assert lifecycle['meta_event_type'] == 'lifecycle'

            api_url = 'ws://127.0.0.1:%d/api' % port
            headers = {'Authorization': 'Bearer token-a'}
            async with websockets.connect(api_url, additional_headers=headers) as connection:
                await connection.send(json.dumps({
                    'action': 'get_login_info',
                    'echo': 'api-1',
                    'params': {},
                }))
                response = json.loads(await asyncio.wait_for(connection.recv(), timeout=2))
                assert response == {
                    'status': 'ok',
                    'retcode': 0,
                    'data': {'user_id': 42, 'nickname': 'Alice'},
                    'echo': 'api-1',
                }
        finally:
            serve_task.cancel()
            await asyncio.gather(serve_task, return_exceptions=True)

    asyncio.run(scenario())


def test_websocket_roles_separate_api_and_event_streams(monkeypatch):
    proc = _setup_bot()
    monkeypatch.setattr(eventRouter.OlivOS.API, 'Event', _LoginEvent)
    port = websocketServer.get_free_port()
    server_this = {'hash': 'bot-a', 'host': '127.0.0.1', 'port': port}
    main.confDict['bot-a'] = server_this

    async def scenario():
        serve_task = asyncio.create_task(websocketServer.serve(server_this))
        try:
            await _wait_until(lambda: websocketServer.server is not None)

            async with websockets.connect('ws://127.0.0.1:%d/api' % port) as api_conn:
                await _wait_until(lambda: len(websocketServer.clientList) == 1)
                adapter = websocketServer.clientList[0]
                assert adapter.role == 'api'
                assert adapter.accept_actions is True
                assert adapter.accept_events is False
                await api_conn.send(json.dumps({
                    'action': 'get_login_info',
                    'echo': 'ignored-nothing',
                    'params': {},
                }))
                response = json.loads(await asyncio.wait_for(api_conn.recv(), timeout=2))
                assert response['status'] == 'ok'
                _emit_heartbeat(proc)
                with pytest.raises(asyncio.TimeoutError):
                    await asyncio.wait_for(api_conn.recv(), timeout=0.2)
            await _wait_until(lambda: len(websocketServer.clientList) == 0)

            async with websockets.connect('ws://127.0.0.1:%d/event' % port) as event_conn:
                await _wait_until(lambda: len(websocketServer.clientList) == 1)
                adapter = websocketServer.clientList[0]
                assert adapter.role == 'event'
                assert adapter.accept_actions is False
                assert adapter.accept_events is True
                lifecycle = json.loads(await asyncio.wait_for(event_conn.recv(), timeout=2))
                assert lifecycle['meta_event_type'] == 'lifecycle'
                assert lifecycle['sub_type'] == 'connect'
                await event_conn.send(json.dumps({
                    'action': 'get_login_info',
                    'echo': 'should-not-reply',
                    'params': {},
                }))
                with pytest.raises(asyncio.TimeoutError):
                    await asyncio.wait_for(event_conn.recv(), timeout=0.2)
                _emit_heartbeat(proc)
                pushed = json.loads(await asyncio.wait_for(event_conn.recv(), timeout=2))
                assert pushed['post_type'] == 'meta_event'
                assert pushed['meta_event_type'] == 'heartbeat'
                assert pushed['status'] == {'online': True, 'good': True}
                assert pushed['interval'] == 5000
        finally:
            serve_task.cancel()
            await asyncio.gather(serve_task, return_exceptions=True)

    asyncio.run(scenario())


def test_rx_event_filters_clients_without_event_role():
    proc = _setup_bot()
    main.r_httpConfDict['bot-a'] = {'hash': 'bot-a', 'path': []}
    event_sink = _Sink()
    api_sink = _Sink(accept_events=False)
    websocketServer.clientMapDict['bot-a'] = '43000'
    websocketServer.clientDict['43000'] = [
        {'obj': event_sink},
        {'obj': api_sink},
    ]
    link_sink = _Sink()
    websocketLink.clientDict['bot-a'] = [link_sink]

    plugin_event = SimpleNamespace(
        bot_info=SimpleNamespace(hash='bot-a'),
        base_info={'self_id': '42', 'time': 1700000000},
        data=None,
    )
    eventRouter.rxEvent('heartbeat', plugin_event, proc).doRouter()

    assert len(event_sink.messages) == 1
    assert api_sink.messages == []
    assert len(link_sink.messages) == 1
    payload = json.loads(event_sink.messages[0])
    assert payload['status'] == {'online': True, 'good': True}
    assert payload['interval'] == 5000


def test_websocket_link_sends_handshake_headers_and_lifecycle(monkeypatch):
    proc = _setup_bot()
    conf = {
        'hash': 'bot-a',
        'path': ['ws://127.0.0.1:8080/ws'],
        'access_token': 'token-a',
        'reconnect_interval': 1.5,
    }
    server_obj = websocketLink.server(conf, conf['path'][0])

    assert server_obj.Proc_config['reconnect_interval'] == 1.5
    assert server_obj.build_headers() == {
        'X-Client-Role': 'Universal',
        'X-Self-ID': '42',
        'Authorization': 'Bearer token-a',
    }

    opened = _Sink()
    server_obj.on_open(opened)
    lifecycle = json.loads(opened.messages[0])
    assert lifecycle['post_type'] == 'meta_event'
    assert lifecycle['meta_event_type'] == 'lifecycle'
    assert lifecycle['sub_type'] == 'connect'
    assert lifecycle['self_id'] == 42

    created = {}

    class _FakeApp(object):
        def __init__(self, url, header=None, on_open=None, on_message=None, on_error=None, on_close=None):
            created['url'] = url
            created['header'] = header

        def run_forever(self):
            return None

    monkeypatch.setattr(websocketLink.websocket, 'WebSocketApp', _FakeApp)
    websocketLink.clientDict['bot-a'] = []
    server_obj.run_websocket_rx_connect_start()
    assert created == {
        'url': 'ws://127.0.0.1:8080/ws',
        'header': server_obj.build_headers(),
    }
    assert websocketLink.clientDict['bot-a'] == []
    assert proc.logs


def test_websocket_link_without_token_or_bot_info():
    main.ProcObj = _Proc()
    conf = {'hash': 'bot-a', 'path': [], 'token': 'legacy'}
    server_obj = websocketLink.server(conf, 'ws://127.0.0.1:8080/ws')
    assert server_obj.build_headers() == {
        'X-Client-Role': 'Universal',
        'Authorization': 'Bearer legacy',
    }


def _event_payload(func_name, data):
    proc = _Proc()
    main.ProcObj = proc
    bot_info = SimpleNamespace(hash='bot-a', id=42)
    main.botInfoDict['bot-a'] = bot_info
    plugin_event = SimpleNamespace(
        bot_info=bot_info,
        base_info={'self_id': '42', 'time': 1700000000},
        data=data,
    )
    rx_event = eventRouter.rxEvent(func_name, plugin_event, proc)
    getattr(eventRouter.eventRouter, func_name)(rx_event, msgType='msg')
    return rx_event.rvData


def test_heartbeat_and_lifecycle_payload_shapes():
    _setup_bot()
    data = _event_payload('heartbeat', SimpleNamespace())
    assert data == {
        'time': data['time'],
        'self_id': 42,
        'post_type': 'meta_event',
        'meta_event_type': 'heartbeat',
        'status': {'online': True, 'good': True},
        'interval': 5000,
    }
    lifecycle = eventRouter.build_lifecycle_event('bot-a')
    assert lifecycle == {
        'time': lifecycle['time'],
        'self_id': 42,
        'post_type': 'meta_event',
        'meta_event_type': 'lifecycle',
        'sub_type': 'connect',
    }


def test_message_events_fill_sender_and_raw_message():
    group_data = SimpleNamespace(
        group_id=100,
        host_id=200,
        user_id=42,
        message_id=9,
        sub_type='normal',
        message=SimpleNamespace(data=[SimpleNamespace(CQ=lambda: 'hello')]),
        sender={'name': 'Alice', 'card': 'Ali', 'role': 'admin', 'sex': 'female', 'age': 18},
        host_id_value=200,
    )
    payload = _event_payload('group_message', group_data)
    assert payload['post_type'] == 'message'
    assert payload['message_type'] == 'group'
    assert payload['message'] == 'hello'
    assert payload['raw_message'] == 'hello'
    assert payload['sender'] == {
        'user_id': 42,
        'nickname': 'Alice',
        'card': 'Ali',
        'role': 'admin',
        'sex': 'female',
        'age': 18,
    }
    assert eventRouter.getHostIdDict('bot-a', 100) == '200'

    private_data = SimpleNamespace(
        user_id=42,
        message_id=10,
        sub_type=None,
        message=SimpleNamespace(data=[SimpleNamespace(CQ=lambda: '[CQ:face,id=1]')]),
        sender={'nickname': 'Bob'},
    )
    payload = _event_payload('private_message', private_data)
    assert payload['sub_type'] == 'friend'
    assert payload['raw_message'] == '[CQ:face,id=1]'
    assert payload['sender'] == {
        'user_id': 42,
        'nickname': 'Bob',
        'sex': 'unknown',
        'age': 0,
    }


@pytest.mark.parametrize('func_name,data,expected', [
    (
        'group_file_upload',
        SimpleNamespace(group_id=100, user_id=42, file={'id': 'f1', 'name': 'a.txt', 'size': 12, 'busid': 7}),
        {
            'notice_type': 'group_upload',
            'group_id': 100,
            'user_id': 42,
            'file': {'id': 'f1', 'name': 'a.txt', 'size': 12, 'busid': 7},
        },
    ),
    (
        'group_admin',
        SimpleNamespace(group_id=100, user_id=42, action='set'),
        {
            'notice_type': 'group_admin',
            'sub_type': 'set',
            'group_id': 100,
            'user_id': 42,
        },
    ),
    (
        'group_member_decrease',
        SimpleNamespace(group_id=100, user_id=42, operator_id=7, action='kick'),
        {
            'notice_type': 'group_decrease',
            'sub_type': 'kick',
            'group_id': 100,
            'operator_id': 7,
            'user_id': 42,
        },
    ),
    (
        'group_member_increase',
        SimpleNamespace(group_id=100, user_id=42, operator_id=7, action='invite'),
        {
            'notice_type': 'group_increase',
            'sub_type': 'invite',
            'group_id': 100,
            'operator_id': 7,
            'user_id': 42,
        },
    ),
    (
        'group_ban',
        SimpleNamespace(group_id=100, user_id=42, operator_id=7, action='unban', duration=60),
        {
            'notice_type': 'group_ban',
            'sub_type': 'lift_ban',
            'group_id': 100,
            'operator_id': 7,
            'user_id': 42,
            'duration': 60,
        },
    ),
    (
        'friend_add',
        SimpleNamespace(user_id=42),
        {'notice_type': 'friend_add', 'user_id': 42},
    ),
    (
        'group_message_recall',
        SimpleNamespace(group_id=100, user_id=42, operator_id=7, message_id=9),
        {
            'notice_type': 'group_recall',
            'group_id': 100,
            'user_id': 42,
            'operator_id': 7,
            'message_id': 9,
        },
    ),
    (
        'private_message_recall',
        SimpleNamespace(user_id=42, message_id=9),
        {'notice_type': 'friend_recall', 'user_id': 42, 'message_id': 9},
    ),
    (
        'poke',
        SimpleNamespace(group_id='-1', user_id=42, target_id=7),
        {'notice_type': 'notify', 'sub_type': 'poke', 'user_id': 42, 'target_id': 7},
    ),
    (
        'poke',
        SimpleNamespace(group_id=100, user_id=42, target_id=7),
        {'notice_type': 'notify', 'sub_type': 'poke', 'group_id': 100, 'user_id': 42, 'target_id': 7},
    ),
    (
        'group_lucky_king',
        SimpleNamespace(group_id=100, user_id=42, target_id=7),
        {
            'notice_type': 'notify',
            'sub_type': 'lucky_king',
            'group_id': 100,
            'user_id': 42,
            'target_id': 7,
        },
    ),
    (
        'group_honor',
        SimpleNamespace(group_id=100, user_id=42, type='performer'),
        {
            'notice_type': 'notify',
            'sub_type': 'honor',
            'group_id': 100,
            'user_id': 42,
            'honor_type': 'performer',
        },
    ),
    (
        'friend_add_request',
        SimpleNamespace(user_id=42, comment='hi', flag='flag-a'),
        {'request_type': 'friend', 'user_id': 42, 'comment': 'hi', 'flag': 'flag-a'},
    ),
    (
        'group_add_request',
        SimpleNamespace(group_id=100, user_id=42, comment='hi', flag='flag-b'),
        {
            'request_type': 'group',
            'sub_type': 'add',
            'group_id': 100,
            'user_id': 42,
            'comment': 'hi',
            'flag': 'flag-b',
        },
    ),
    (
        'group_invite_request',
        SimpleNamespace(group_id=100, user_id=42, comment='come', flag='flag-c'),
        {
            'request_type': 'group',
            'sub_type': 'invite',
            'group_id': 100,
            'user_id': 42,
            'comment': 'come',
            'flag': 'flag-c',
        },
    ),
])
def test_notice_and_request_event_mappings(func_name, data, expected):
    payload = _event_payload(func_name, data)
    assert payload['time'] == 1700000000
    assert payload['self_id'] == 42
    assert payload['post_type'] in ('notice', 'request')
    if func_name.endswith('_request'):
        assert payload['post_type'] == 'request'
    else:
        assert payload['post_type'] == 'notice'
    for key, value in expected.items():
        assert payload[key] == value


def test_action_auto_escape_and_get_status_version_mapping():
    recorder = SimpleNamespace(bot_info=SimpleNamespace(hash='bot-a'), calls=[])

    def record_send(**kwargs):
        recorder.calls.append(kwargs)

    recorder.send = record_send
    event = SimpleNamespace(
        plugin_event=recorder,
        params={'user_id': '42', 'message': '[CQ:face,id=1]', 'auto_escape': True},
        active=True,
        rvData=None,
    )
    eventRouter.actionRouter.send_private_msg(event)
    assert recorder.calls[0]['message'].mode_rx == 'olivos_para'
    assert recorder.calls[0]['message'].data[0].type == 'text'
    assert recorder.calls[0]['message'].data[0].data == {'text': '[CQ:face,id=1]'}

    getter = SimpleNamespace(
        get_status=lambda: {'active': True, 'data': {'online': True, 'status': {}}},
        get_version_info=lambda: {
            'active': True,
            'data': {
                'name': 'OlivOS',
                'version_full': 'OlivOS 1.0.9',
                'version': '1.0.9',
                'path': '/tmp',
                'os': 'linux',
            },
        },
    )
    status_event = SimpleNamespace(plugin_event=getter, params={}, active=True, rvData=None)
    eventRouter.actionRouter.get_status(status_event)
    assert status_event.rvData == {'online': True, 'good': True}
    version_event = SimpleNamespace(plugin_event=getter, params={}, active=True, rvData=None)
    eventRouter.actionRouter.get_version_info(version_event)
    assert version_event.rvData == {
        'app_name': 'OlivOS',
        'app_full_name': 'OlivOS 1.0.9',
        'app_version': '1.0.9',
        'protocol_version': 'v11',
        'coolq_directory': '/tmp',
        'runtime_os': 'linux',
    }


def test_tx_event_returns_failed_responses_and_data_null():
    proc = _setup_bot()
    main.confDict['bot-a'] = {'hash': 'bot-a', 'port': 43000}

    class _WS(object):
        def __init__(self, payload):
            self.data = json.dumps(payload)
            self.messages = []
            self.bot_hash = 'bot-a'

        def sendMessage(self, message):
            self.messages.append(message)

        def send(self, message):
            self.messages.append(message)

    unknown = _WS({'action': 'not_an_action', 'echo': 'e-1', 'params': {}})
    event = eventRouter.txEvent(unknown, hostType='ws')
    event.doRouter()
    assert json.loads(unknown.messages[0]) == {
        'status': 'failed',
        'retcode': 1404,
        'data': None,
        'echo': 'e-1',
    }

    missing = _WS({'action': 'send_like', 'echo': 'e-2', 'params': {}})
    event = eventRouter.txEvent(missing, hostType='ws')
    event.doRouter()
    assert json.loads(missing.messages[0]) == {
        'status': 'failed',
        'retcode': 1400,
        'data': None,
        'echo': 'e-2',
    }

    void = _WS({'action': 'set_group_whole_ban', 'echo': None, 'params': {'group_id': 100}})
    event = eventRouter.txEvent(void, hostType='ws')
    event.plugin_event = SimpleNamespace(
        bot_info=SimpleNamespace(hash='bot-a'),
        set_group_whole_ban=lambda **kwargs: None,
    )
    event.doRouter()
    assert json.loads(void.messages[0]) == {
        'status': 'ok',
        'retcode': 0,
        'data': None,
        'echo': None,
    }

    class _InactiveEvent(object):
        def __init__(self, sdk_event, log):
            self.bot_info = sdk_event.bot_info

        def get_login_info(self):
            return {'active': False}

    original = eventRouter.OlivOS.API.Event
    eventRouter.OlivOS.API.Event = _InactiveEvent
    try:
        inactive = _WS({'action': 'get_login_info', 'echo': 'e-3', 'params': {}})
        event = eventRouter.txEvent(inactive, hostType='ws')
        event.doRouter()
    finally:
        eventRouter.OlivOS.API.Event = original
    assert json.loads(inactive.messages[0]) == {
        'status': 'failed',
        'retcode': 1500,
        'data': None,
        'echo': 'e-3',
    }
    assert proc.logs


def test_http_post_request_quick_actions():
    class _RequestEvent(object):
        def __init__(self, func_type, data):
            self.plugin_info = {'func_type': func_type}
            self.data = data
            self.calls = []

        def set_friend_add_request(self, **kwargs):
            self.calls.append(('set_friend_add_request', kwargs))

        def set_group_add_request(self, **kwargs):
            self.calls.append(('set_group_add_request', kwargs))

    friend = _RequestEvent('friend_add_request', SimpleNamespace(flag='flag-a'))
    httpPost.handle_quick_actions(friend, {'approve': True, 'remark': 'new-friend'})
    assert friend.calls == [
        (
            'set_friend_add_request',
            {'flag': 'flag-a', 'approve': True, 'remark': 'new-friend'},
        )
    ]

    group_add = _RequestEvent('group_add_request', SimpleNamespace(flag='flag-b'))
    httpPost.handle_quick_actions(group_add, {'approve': False, 'reason': 'no'})
    assert group_add.calls == [
        (
            'set_group_add_request',
            {'flag': 'flag-b', 'sub_type': 'add', 'approve': False, 'reason': 'no'},
        )
    ]

    group_invite = _RequestEvent('group_invite_request', SimpleNamespace(flag='flag-c'))
    httpPost.handle_quick_actions(group_invite, {'approve': 'true'})
    assert group_invite.calls == [
        (
            'set_group_add_request',
            {'flag': 'flag-c', 'sub_type': 'invite', 'approve': True, 'reason': ''},
        )
    ]

    untouched = _RequestEvent('friend_add_request', SimpleNamespace(flag='flag-d'))
    httpPost.handle_quick_actions(untouched, {'reply': 'hello'})
    assert untouched.calls == []


@pytest.mark.parametrize('name', [
    'group_file_upload',
    'group_admin',
    'group_member_decrease',
    'group_member_increase',
    'group_ban',
    'friend_add',
    'group_message_recall',
    'private_message_recall',
    'poke',
    'group_lucky_king',
    'group_honor',
    'friend_add_request',
    'group_add_request',
    'group_invite_request',
])
def test_main_event_exposes_protocol_callbacks(name):
    assert callable(getattr(main.Event, name))


def test_main_event_dispatches_notice_event(monkeypatch):
    calls = []
    monkeypatch.setattr(
        eventRouter,
        'rxEvent',
        lambda func_type, plugin_event, Proc: SimpleNamespace(
            doRouter=lambda: calls.append((func_type, plugin_event, Proc))
        )
    )
    event = object()
    proc = object()
    main.Event.poke(event, proc)
    assert calls == [('poke', event, proc)]


def test_websocket_link_prunes_closed_connection_before_send():
    proc = _setup_bot()
    alive = _Sink()

    class _ClosedClient(object):
        def send(self, message):
            raise RuntimeError('Connection is already closed.')

    closed = _ClosedClient()
    websocketLink.clientDict['bot-a'] = [closed, alive]
    websocketLink.send('bot-a', '{"post_type": "meta_event"}')

    assert alive.messages == ['{"post_type": "meta_event"}']
    assert closed not in websocketLink.clientDict['bot-a']
    assert alive in websocketLink.clientDict['bot-a']

    websocketLink.clientDict['bot-a'] = [closed, alive]
    main.r_httpConfDict['bot-a'] = {'hash': 'bot-a', 'path': []}
    plugin_event = SimpleNamespace(
        bot_info=SimpleNamespace(hash='bot-a'),
        base_info={'self_id': '42', 'time': 1700000000},
        data=None,
    )
    eventRouter.rxEvent('heartbeat', plugin_event, proc).doRouter()
    assert closed not in websocketLink.clientDict['bot-a']
    assert len(alive.messages) == 2
    assert all('Traceback' not in message for _, message, _ in proc.logs)


def test_websocket_link_on_close_removes_client():
    _setup_bot()
    conf = {'hash': 'bot-a', 'path': ['ws://127.0.0.1:8080/ws']}
    server_obj = websocketLink.server(conf, conf['path'][0])
    ws = object()
    websocketLink.clientDict['bot-a'] = [ws]
    server_obj.on_close(ws, 1000, '')
    assert websocketLink.clientDict['bot-a'] == []


def test_message_event_can_use_array_format():
    class _ArrayPara(object):
        def __init__(self, para_type, data):
            self.type = para_type
            self.data = data

        def CQ(self):
            if self.type == 'at':
                return '[CQ:at,qq=%s]' % self.data['id']
            return str(self.data['text'])

    main.messagePostFormat = 'array'
    data = SimpleNamespace(
        group_id=100,
        host_id=200,
        user_id=42,
        message_id=9,
        sub_type='normal',
        message=SimpleNamespace(data=[
            _ArrayPara('text', {'text': 'hello'}),
            _ArrayPara('at', {'id': '42'}),
        ]),
        sender={'name': 'Alice'},
    )
    payload = _event_payload('group_message', data)
    assert payload['message'] == [
        {'type': 'text', 'data': {'text': 'hello'}},
        {'type': 'at', 'data': {'qq': 42}},
    ]
    assert payload['raw_message'] == 'hello[CQ:at,qq=42]'


def test_message_format_init_and_persistence(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    assert eventRouter.initMessageFormat() == 'string'
    main.messagePostFormat = 'array'
    eventRouter.saveBotInfo({}, {}, {}, {})
    config_path = tmp_path / 'plugin/data/OlivOSOnebotV11/config.json'
    saved = json.loads(config_path.read_text(encoding='utf-8'))
    assert saved['message_format'] == 'array'
    assert eventRouter.initMessageFormat() == 'array'
    main.messagePostFormat = 'string'
    eventRouter.saveBotInfo({}, {}, {}, {})
    saved = json.loads(config_path.read_text(encoding='utf-8'))
    assert 'message_format' not in saved
    assert eventRouter.initMessageFormat() == 'string'
    assert eventRouter.normalize_message_format(' ARRAY ') == 'array'
    assert eventRouter.normalize_message_format('invalid') == 'string'


@pytest.mark.parametrize('raw_sub_type,expected', [
    ('normal', 'normal'),
    ('anonymous', 'anonymous'),
    ('notice', 'notice'),
    ('group', 'normal'),
    ('unknown', 'normal'),
    (None, 'normal'),
])
def test_group_message_sub_type_is_normalized_for_onebot(raw_sub_type, expected):
    data = SimpleNamespace(
        group_id=100,
        host_id=200,
        user_id=42,
        message_id=9,
        sub_type=raw_sub_type,
        message=SimpleNamespace(data=[SimpleNamespace(CQ=lambda: 'hello')]),
        sender={'name': 'Alice'},
    )
    payload = _event_payload('group_message', data)
    assert payload['sub_type'] == expected


@pytest.mark.parametrize('raw_sub_type,expected', [
    ('friend', 'friend'),
    ('group', 'group'),
    ('other', 'other'),
    ('private', 'friend'),
    (None, 'friend'),
])
def test_private_message_sub_type_is_normalized_for_onebot(raw_sub_type, expected):
    data = SimpleNamespace(
        user_id=42,
        message_id=10,
        sub_type=raw_sub_type,
        message=SimpleNamespace(data=[SimpleNamespace(CQ=lambda: 'hello')]),
        sender={'nickname': 'Bob'},
    )
    payload = _event_payload('private_message', data)
    assert payload['sub_type'] == expected


def test_message_segment_ids_are_mapped_for_events_and_actions():
    _setup_bot()
    raw_at = '3CF645D21848832C2285266BE8970AA1'
    raw_reply = 'raw-message-id'
    mapped_at = eventRouter.setMappingIdDict('bot-a', raw_at)
    mapped_reply = eventRouter.setMappingIdDict('bot-a', raw_reply)
    assert mapped_at != raw_at
    assert mapped_reply != raw_reply

    para_api = eventRouter.OlivOS.messageAPI.PARA
    paras = [
        para_api.text(text='hi '),
        para_api.at(id=raw_at, name='Bot'),
        para_api.reply(id=raw_reply),
    ]
    data = SimpleNamespace(
        group_id=100,
        host_id=200,
        user_id=42,
        message_id=9,
        sub_type='normal',
        message=SimpleNamespace(data=paras),
        sender={'name': 'Alice'},
    )

    main.messagePostFormat = 'string'
    payload = _event_payload('group_message', data)
    expected_cq = 'hi [CQ:at,qq=%s,name=Bot][CQ:reply,id=%s]' % (mapped_at, mapped_reply)
    assert payload['message'] == expected_cq
    assert payload['raw_message'] == expected_cq
    assert paras[1].data['id'] == raw_at
    assert paras[2].data['id'] == raw_reply

    main.messagePostFormat = 'array'
    payload = _event_payload('group_message', data)
    assert payload['message'] == [
        {'type': 'text', 'data': {'text': 'hi '}},
        {'type': 'at', 'data': {'qq': mapped_at}},
        {'type': 'reply', 'data': {'id': mapped_reply}},
    ]
    assert payload['raw_message'] == expected_cq

    built = eventRouter.build_send_message(
        {
            'message': [
                {'type': 'at', 'data': {'qq': mapped_at}},
                {'type': 'reply', 'data': {'id': mapped_reply}},
                {'type': 'text', 'data': {'text': 'hi'}},
            ]
        },
        'bot-a',
    )
    assert built.mode_rx == 'olivos_para'
    assert built.data[0].type == 'at' and built.data[0].data['id'] == raw_at
    assert built.data[1].type == 'reply' and built.data[1].data['id'] == raw_reply

    fallback = eventRouter.paraRvMapper(
        '[CQ:at,qq=%s] [CQ:reply,id=%s]' % (mapped_at, mapped_reply),
        'bot-a',
    )
    assert fallback.mode_rx == 'old_string'
    assert fallback.get('old_string') == '[CQ:at,qq=%s] [CQ:reply,id=%s]' % (raw_at, raw_reply)


def test_get_msg_and_delete_msg_map_message_ids_and_content():
    _setup_bot()
    raw_at = '3CF645D21848832C2285266BE8970AA1'
    raw_reply = 'raw-message-id'
    mapped_at = eventRouter.setMappingIdDict('bot-a', raw_at)
    mapped_reply = eventRouter.setMappingIdDict('bot-a', raw_reply)
    calls = []

    class _PluginEvent(object):
        bot_info = SimpleNamespace(hash='bot-a')

        def delete_msg(self, message_id):
            calls.append(('delete_msg', message_id))

        def get_msg(self, message_id):
            calls.append(('get_msg', message_id))
            return {
                'active': True,
                'data': {
                    'message_id': mapped_reply,
                    'id': mapped_reply,
                    'sender': {'id': mapped_at, 'name': 'Alice'},
                    'time': 1700000000,
                    'message': '[CQ:at,qq=%s]' % raw_at,
                    'raw_message': '[CQ:at,qq=%s]' % raw_at,
                },
            }

    delete_event = SimpleNamespace(
        plugin_event=_PluginEvent(),
        params={'message_id': mapped_reply},
        active=True,
        rvData=None,
    )
    eventRouter.actionRouter.delete_msg(delete_event)
    assert calls[-1] == ('delete_msg', raw_reply)

    get_event = SimpleNamespace(
        plugin_event=_PluginEvent(),
        params={'message_id': mapped_reply},
        active=True,
        rvData=None,
    )
    eventRouter.actionRouter.get_msg(get_event)
    assert calls[-1] == ('get_msg', str(raw_reply))
    assert get_event.rvData['message'] == '[CQ:at,qq=%s]' % mapped_at
    assert get_event.rvData['raw_message'] == '[CQ:at,qq=%s]' % mapped_at


def test_self_openid_mention_maps_to_self_id():
    _setup_bot()
    raw_self = '3CF645D21848832C2285266BE8970AA1'
    para_api = eventRouter.OlivOS.messageAPI.PARA
    paras = [
        para_api.at(id=raw_self, name='Bot'),
        para_api.text(text=' hi'),
    ]
    data = SimpleNamespace(
        group_id=100,
        host_id=200,
        user_id=7,
        message_id=9,
        sub_type='normal',
        message=SimpleNamespace(data=paras),
        sender={'name': 'Alice'},
        extend={
            'sub_self_open_id': raw_self,
            'sub_self_id': '6097069013434874784',
        },
    )

    payload = _event_payload('group_message', data)

    assert payload['self_id'] == 42
    assert payload['message'] == '[CQ:at,qq=42,name=Bot] hi'
    assert payload['raw_message'] == '[CQ:at,qq=42,name=Bot] hi'

    built = eventRouter.build_send_message(
        {'message': [{'type': 'at', 'data': {'qq': 42}}]},
        'bot-a',
    )
    assert built.data[0].type == 'at'
    assert built.data[0].data['id'] == raw_self
    fallback = eventRouter.paraRvMapper('[CQ:at,qq=42]', 'bot-a')
    assert fallback.get('old_string') == '[CQ:at,qq=%s]' % raw_self


def test_host_qqguild_self_openid_fallback_maps_mentions():
    proc = _setup_bot()
    raw_self = '3CF645D21848832C2285266BE8970AA1'
    proc.Proc_data = {'qqGuildv2_self_openid': {'bot-a': raw_self}}

    message = eventRouter.paraRvMapper(
        [{'type': 'at', 'data': {'qq': 42}}],
        'bot-a',
    )
    assert message.data[0].data['id'] == raw_self

    para = eventRouter.OlivOS.messageAPI.PARA.at(id=raw_self, name='Bot')
    assert eventRouter.paraMapper([para], msgType='msg', botHash='bot-a') == '[CQ:at,qq=42,name=Bot]'
