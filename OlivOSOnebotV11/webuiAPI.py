# -*- encoding: utf-8 -*-
'''
@File      :   webuiAPI.py
@Author    :   lunzhiPenxil仑质
@Contact   :   lunzhipenxil@gmail.com
@License   :   AGPL
@Copyright :   (C) 2020-2026, lunzhiPenxil仑质
@Desc      :   OlivOS WebUI 插件页面的事件后端
'''

import ipaddress
import json
import math
import os
import re
import traceback
from urllib.parse import urlsplit

import OlivOSOnebotV11

NAMESPACE = 'OlivOSOnebotV11'
EVENT_STATE = 'OlivOSOnebotV11_WebUI_State'
EVENT_SAVE = 'OlivOSOnebotV11_WebUI_Save'

SECTIONS = ('forward_ws', 'reverse_ws', 'forward_http', 'reverse_http')
FORWARD_WS_DEFAULT_PORT = 55009
MAX_PATHS = 64
MAX_PATH_LENGTH = 2048
MAX_SECRET_LENGTH = 1024
MAX_TIMEOUT = 3600


class WebUIError(Exception):
    pass


def _load_app_meta():
    try:
        path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'app.json')
        with open(path, 'r', encoding='utf-8') as meta_f:
            meta = json.load(meta_f)
    except Exception:
        return '', None
    if not isinstance(meta, dict):
        return '', None
    version = meta.get('version')
    svn = meta.get('svn')
    if not isinstance(version, str):
        version = ''
    if isinstance(svn, bool) or not isinstance(svn, int):
        svn = None
    return version, svn


APP_VERSION, APP_SVN = _load_app_meta()


def _log(proc, level, message):
    if proc is None:
        proc = OlivOSOnebotV11.main.ProcObj
    log = getattr(proc, 'log', None)
    if not callable(log):
        return
    try:
        log(level, message, [('OlivOSOnebotV11', 'default')])
    except Exception:
        pass


def _account_label(bot_hash):
    bot_info = OlivOSOnebotV11.main.botInfoDict.get(bot_hash)
    if bot_info is None:
        return str(bot_hash)
    platform = getattr(bot_info, 'platform', None)
    if not isinstance(platform, dict):
        platform = {}
    platform_name = platform.get('platform')
    bot_id = getattr(bot_info, 'id', None)
    if platform_name is None or bot_id is None:
        return str(bot_hash)
    return '%s|%s' % (str(platform_name), str(bot_id))


def _account_entry(bot_hash, bot_info):
    platform = getattr(bot_info, 'platform', None)
    if not isinstance(platform, dict):
        platform = {}
    bot_id = getattr(bot_info, 'id', None)
    return {
        'hash': bot_hash,
        'platform': str(platform.get('platform') or ''),
        'model': str(platform.get('model') or ''),
        'sdk': str(platform.get('sdk') or ''),
        'id': '' if bot_id is None else str(bot_id),
        'label': _account_label(bot_hash),
    }


def _port_value(value):
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value
    if isinstance(value, str):
        text = value.strip()
        if re.match(r'^[0-9]+$', text):
            return int(text)
    return None


def _timeout_value(value):
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return value
    if isinstance(value, str):
        text = value.strip()
        if not text:
            return None
        try:
            number = float(text)
        except ValueError:
            return None
        if not math.isfinite(number):
            return None
        if number.is_integer():
            return int(number)
        return number
    return None


def _interval_value(value):
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        number = float(value)
    elif isinstance(value, str):
        text = value.strip()
        if not text:
            return None
        try:
            number = float(text)
        except ValueError:
            return None
    else:
        return None
    if not math.isfinite(number) or number <= 0:
        return None
    if number.is_integer():
        return int(number)
    return number


def _path_list(value):
    if not isinstance(value, list):
        return []
    return [item for item in value if isinstance(item, str) and item]


def _token_value(entry):
    token = entry.get('access_token')
    if token is None or str(token) == '':
        token = entry.get('token')
    if token is None:
        return ''
    return str(token)


def _route_entry(source, bot_hash):
    if isinstance(source, dict):
        entry = source.get(bot_hash)
        if isinstance(entry, dict):
            return entry
    return None


def _message_format():
    value = getattr(OlivOSOnebotV11.main, 'messagePostFormat', 'string')
    if isinstance(value, str) and value.strip().lower() == 'array':
        return 'array'
    return 'string'


def _parse_message_format(value):
    if isinstance(value, str):
        text = value.strip().lower()
        if text in ('string', 'array'):
            return text
    raise WebUIError('消息上报格式必须是 string 或 array')


def build_state():
    main = OlivOSOnebotV11.main
    accounts = []
    routes = {
        'forward_ws': {},
        'reverse_ws': {},
        'forward_http': {},
        'reverse_http': {},
    }
    for bot_hash, bot_info in main.botInfoDict.items():
        accounts.append(_account_entry(bot_hash, bot_info))

        ws_entry = _route_entry(main.confDict, bot_hash)
        if ws_entry is None:
            ws_host = ''
            ws_port = FORWARD_WS_DEFAULT_PORT
            ws_token = ''
        else:
            ws_host = ws_entry.get('host')
            ws_host = ws_host if isinstance(ws_host, str) else ''
            ws_port = _port_value(ws_entry.get('port'))
            ws_token = _token_value(ws_entry)
        routes['forward_ws'][bot_hash] = {
            'host': ws_host,
            'port': ws_port,
            'access_token': ws_token,
        }

        rws_entry = _route_entry(main.r_confDict, bot_hash)
        if rws_entry is None:
            rws_path = []
            rws_token = ''
            rws_interval = None
        else:
            rws_path = _path_list(rws_entry.get('path'))
            rws_token = _token_value(rws_entry)
            rws_interval = _interval_value(rws_entry.get('reconnect_interval'))
        routes['reverse_ws'][bot_hash] = {
            'path': rws_path,
            'access_token': rws_token,
            'reconnect_interval': rws_interval,
        }

        http_entry = _route_entry(main.httpConfDict, bot_hash)
        if http_entry is None:
            http_host = ''
            http_port = None
            http_token = ''
        else:
            http_host = http_entry.get('host')
            http_host = http_host if isinstance(http_host, str) else ''
            http_port = _port_value(http_entry.get('port'))
            http_token = _token_value(http_entry)
        routes['forward_http'][bot_hash] = {
            'host': http_host,
            'port': http_port,
            'access_token': http_token,
        }

        rhttp_entry = _route_entry(main.r_httpConfDict, bot_hash)
        if rhttp_entry is None:
            rhttp_path = []
            rhttp_secret = ''
            rhttp_timeout = None
        else:
            rhttp_path = _path_list(rhttp_entry.get('path'))
            rhttp_secret = rhttp_entry.get('secret')
            rhttp_secret = '' if rhttp_secret is None else str(rhttp_secret)
            rhttp_timeout = _timeout_value(rhttp_entry.get('timeout'))
        routes['reverse_http'][bot_hash] = {
            'path': rhttp_path,
            'secret': rhttp_secret,
            'timeout': rhttp_timeout,
        }
    return {
        'version': APP_VERSION,
        'svn': APP_SVN,
        'message_format': _message_format(),
        'accounts': accounts,
        'routes': routes,
    }


def _error(label, message):
    return WebUIError('%s：%s' % (label, message))


def _parse_port(value, label, field_name):
    if value is None or value == '':
        return None
    if isinstance(value, bool):
        raise _error(label, '%s 必须是 1 至 65535 的整数' % field_name)
    if isinstance(value, int):
        port = value
    elif isinstance(value, str):
        text = value.strip()
        if not text:
            return None
        if not re.match(r'^[0-9]+$', text):
            raise _error(label, '%s 必须是 1 至 65535 的整数' % field_name)
        port = int(text)
    else:
        raise _error(label, '%s 必须是 1 至 65535 的整数' % field_name)
    if port < 1 or port > 65535:
        raise _error(label, '%s 必须在 1 至 65535 之间' % field_name)
    return port


def _parse_host(value, label, field_name):
    if value is None:
        return ''
    if not isinstance(value, str):
        raise _error(label, '%s 必须是有效的监听地址' % field_name)
    host = value.strip()
    if not host:
        return ''
    if len(host) > 255:
        raise _error(label, '%s 过长' % field_name)
    if any(ord(char) < 32 or ord(char) == 127 or char.isspace() for char in host):
        raise _error(label, '%s 不能包含空白或控制字符' % field_name)
    if any(token in host for token in ('://', '/', '\\', '@', '?', '#')):
        raise _error(label, '%s 必须是 IP 地址或主机名' % field_name)
    candidate = host
    if candidate.startswith('[') and candidate.endswith(']'):
        candidate = candidate[1:-1]
    try:
        ipaddress.ip_address(candidate)
        return candidate
    except ValueError:
        pass
    if re.match(r'^[0-9.]+$', host):
        raise _error(label, '%s 必须是 IP 地址或主机名' % field_name)
    if host.lower() == 'localhost':
        return host
    hostname_pattern = (
        r'^(?=.{1,253}$)'
        r'(?:[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?)'
        r'(?:\.(?:[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?))*$'
    )
    if re.match(hostname_pattern, host):
        return host
    raise _error(label, '%s 必须是 IP 地址或主机名' % field_name)


def _parse_paths(value, schemes, label, field_name):
    if value is None:
        return []
    if not isinstance(value, list):
        raise _error(label, '%s 必须是地址列表' % field_name)
    scheme_text = ' 或 '.join(scheme + '://' for scheme in schemes)
    if len(value) > MAX_PATHS:
        raise _error(label, '%s 最多 %d 条' % (field_name, MAX_PATHS))
    result = []
    for raw in value:
        if not isinstance(raw, str):
            raise _error(label, '%s 的每一项都必须是文本' % field_name)
        item = raw.strip()
        if not item:
            continue
        if len(item) > MAX_PATH_LENGTH:
            raise _error(label, '%s 过长' % field_name)
        if any(ord(char) < 32 or char.isspace() for char in item):
            raise _error(label, '%s 不能包含空白或控制字符' % field_name)
        try:
            parsed = urlsplit(item)
            hostname = parsed.hostname
        except ValueError:
            raise _error(label, '%s 格式无效：%s' % (field_name, item))
        if parsed.scheme not in schemes or not hostname:
            raise _error(label, '%s 必须是 %s 开头的有效地址' % (field_name, scheme_text))
        result.append(item)
    return result


def _parse_secret(value, label, field_name):
    if value is None:
        return ''
    if not isinstance(value, str):
        raise _error(label, '%s 必须是文本' % field_name)
    text = value.strip()
    if len(text) > MAX_SECRET_LENGTH:
        raise _error(label, '%s 过长' % field_name)
    if any(ord(char) < 32 or ord(char) == 127 for char in text):
        raise _error(label, '%s 不能包含控制字符' % field_name)
    return text


def _parse_timeout(value, label, field_name):
    if value is None or value == '':
        return None
    if isinstance(value, bool):
        raise _error(label, '%s 必须是正数' % field_name)
    if isinstance(value, (int, float)):
        timeout = float(value)
    elif isinstance(value, str):
        text = value.strip()
        if not text:
            return None
        try:
            timeout = float(text)
        except ValueError:
            raise _error(label, '%s 必须是正数' % field_name)
    else:
        raise _error(label, '%s 必须是正数' % field_name)
    if not math.isfinite(timeout) or timeout <= 0:
        raise _error(label, '%s 必须是正数' % field_name)
    if timeout > MAX_TIMEOUT:
        raise _error(label, '%s 不能超过 %d 秒' % (field_name, MAX_TIMEOUT))
    if timeout.is_integer():
        return int(timeout)
    return timeout


def _clone_config(source, bot_info_dict, defaults):
    result = {}
    for bot_hash in bot_info_dict:
        entry = _route_entry(source, bot_hash)
        if entry is None:
            copied = {'hash': bot_hash}
        else:
            copied = dict(entry)
        copied['hash'] = bot_hash
        for key, value in defaults.items():
            if key not in copied:
                copied[key] = list(value) if isinstance(value, list) else value
        result[bot_hash] = copied
    return result


def _section_entries(routes, section, bot_info_dict):
    if section not in routes:
        return []
    data = routes.get(section)
    if not isinstance(data, dict):
        raise WebUIError('配置数据格式错误：%s 必须是对象' % section)
    result = []
    for bot_hash, entry in data.items():
        if not isinstance(bot_hash, str) or bot_hash not in bot_info_dict:
            raise WebUIError('未知账号：%s' % str(bot_hash))
        if not isinstance(entry, dict):
            raise WebUIError('%s：配置数据格式错误' % _account_label(bot_hash))
        result.append((bot_hash, entry))
    return result


def _check_duplicate_ports(new_ws, new_http, bot_info_dict):
    used = {}
    for section_name, mapping in (('正向 WS', new_ws), ('正向 HTTP', new_http)):
        for bot_hash in bot_info_dict:
            port = _port_value(mapping[bot_hash].get('port'))
            if port is None:
                continue
            owner = '%s的%s' % (_account_label(bot_hash), section_name)
            if port in used:
                raise WebUIError('端口 %d 重复：%s 与 %s' % (port, used[port], owner))
            used[port] = owner


def _request_restart(proc):
    if proc is None:
        proc = OlivOSOnebotV11.main.ProcObj
    if proc is None:
        return False
    set_restart = getattr(proc, 'set_restart', None)
    if not callable(set_restart):
        return False
    try:
        set_restart()
        return True
    except Exception as exc:
        _log(proc, 3, 'WebUI 请求重载插件失败：%s' % str(exc))
        return False


def save_state(payload, Proc=None):
    main = OlivOSOnebotV11.main
    if not isinstance(payload, dict):
        raise WebUIError('请求数据格式错误')
    routes = payload.get('routes')
    if not isinstance(routes, dict) or not routes:
        raise WebUIError('缺少配置数据')
    unknown = [name for name in routes if name not in SECTIONS]
    if unknown:
        raise WebUIError('未知的配置项：%s' % str(unknown[0]))
    message_format = None
    if 'message_format' in payload:
        message_format = _parse_message_format(payload.get('message_format'))
    bot_info_dict = main.botInfoDict
    if not bot_info_dict:
        raise WebUIError('当前没有可用账号，无法保存配置')

    new_ws = _clone_config(main.confDict, bot_info_dict, {'port': FORWARD_WS_DEFAULT_PORT})
    new_rws = _clone_config(main.r_confDict, bot_info_dict, {'path': []})
    new_http = _clone_config(main.httpConfDict, bot_info_dict, {'port': None})
    new_rhttp = _clone_config(main.r_httpConfDict, bot_info_dict, {'path': []})

    for bot_hash, entry in _section_entries(routes, 'forward_ws', bot_info_dict):
        label = _account_label(bot_hash)
        target = new_ws[bot_hash]
        if 'host' in entry:
            host = _parse_host(entry.get('host'), label, '正向 WS 监听地址')
            if host:
                target['host'] = host
            else:
                target.pop('host', None)
        if 'port' in entry:
            target['port'] = _parse_port(entry.get('port'), label, '正向 WS 端口')
        if 'access_token' in entry:
            token = _parse_secret(entry.get('access_token'), label, '正向 WS 访问令牌')
        else:
            token = _token_value(target)
        target.pop('token', None)
        if token:
            target['access_token'] = token
        else:
            target.pop('access_token', None)

    for bot_hash, entry in _section_entries(routes, 'reverse_ws', bot_info_dict):
        label = _account_label(bot_hash)
        target = new_rws[bot_hash]
        if 'path' in entry:
            target['path'] = _parse_paths(entry.get('path'), ('ws', 'wss'), label, '反向 WS 地址')
        if 'access_token' in entry:
            token = _parse_secret(entry.get('access_token'), label, '反向 WS 访问令牌')
        else:
            token = _token_value(target)
        target.pop('token', None)
        if token:
            target['access_token'] = token
        else:
            target.pop('access_token', None)
        if 'reconnect_interval' in entry:
            interval = _parse_timeout(entry.get('reconnect_interval'), label, '重连间隔')
            if interval is None:
                target.pop('reconnect_interval', None)
            else:
                target['reconnect_interval'] = interval

    for bot_hash, entry in _section_entries(routes, 'forward_http', bot_info_dict):
        label = _account_label(bot_hash)
        target = new_http[bot_hash]
        if 'host' in entry:
            host = _parse_host(entry.get('host'), label, '正向 HTTP 监听地址')
            if host:
                target['host'] = host
            else:
                target.pop('host', None)
        if 'port' in entry:
            target['port'] = _parse_port(entry.get('port'), label, '正向 HTTP 端口')
        if 'access_token' in entry:
            token = _parse_secret(entry.get('access_token'), label, '访问令牌')
        else:
            token = _token_value(target)
        target.pop('token', None)
        if token:
            target['access_token'] = token
        else:
            target.pop('access_token', None)

    for bot_hash, entry in _section_entries(routes, 'reverse_http', bot_info_dict):
        label = _account_label(bot_hash)
        target = new_rhttp[bot_hash]
        if 'path' in entry:
            target['path'] = _parse_paths(entry.get('path'), ('http', 'https'), label, '反向 HTTP 地址')
        if 'secret' in entry:
            secret = _parse_secret(entry.get('secret'), label, '密钥')
            if secret:
                target['secret'] = secret
            else:
                target.pop('secret', None)
        if 'timeout' in entry:
            timeout = _parse_timeout(entry.get('timeout'), label, '超时')
            if timeout is None:
                target.pop('timeout', None)
            else:
                target['timeout'] = timeout

    _check_duplicate_ports(new_ws, new_http, bot_info_dict)

    if message_format is not None:
        main.messagePostFormat = message_format
    OlivOSOnebotV11.eventRouter.saveBotInfo(new_ws, new_rws, new_http, new_rhttp)
    main.confDict = new_ws
    main.r_confDict = new_rws
    main.httpConfDict = new_http
    main.r_httpConfDict = new_rhttp
    restart_requested = _request_restart(Proc)
    _log(
        Proc,
        2,
        'WebUI 已保存配置%s' % ('并请求重载插件' if restart_requested else '')
    )
    result = build_state()
    result['restart_requested'] = restart_requested
    result['message'] = '配置已保存，插件正在重载。' if restart_requested else '配置已保存。'
    return result


def handle(plugin_event, Proc=None):
    data = getattr(plugin_event, 'data', None)
    if getattr(data, 'namespace', None) != NAMESPACE:
        return False
    context = getattr(data, 'webui', None)
    if not isinstance(context, dict):
        return False
    request_id = context.get('request_id')
    if not isinstance(request_id, str) or not request_id or len(request_id) > 128:
        return True
    event = getattr(data, 'event', None)
    payload = getattr(data, 'payload', None)
    if payload is None:
        payload = context.get('payload')
    try:
        if event == EVENT_STATE:
            response = {'ok': True, 'result': build_state()}
        elif event == EVENT_SAVE:
            response = {'ok': True, 'result': save_state(payload, Proc)}
        else:
            response = {'ok': False, 'error': '未知的 WebUI 事件'}
    except WebUIError as exc:
        response = {'ok': False, 'error': str(exc)}
    except Exception as exc:
        _log(
            Proc,
            4,
            'WebUI 请求处理失败：%s\n%s' % (str(exc), traceback.format_exc())
        )
        response = {'ok': False, 'error': '处理失败，请查看 OlivOS 日志'}
    send = getattr(plugin_event, 'send', None)
    if callable(send):
        try:
            send('webui', request_id, response)
        except Exception as exc:
            _log(Proc, 3, 'WebUI 回包发送失败：%s' % str(exc))
    return True
