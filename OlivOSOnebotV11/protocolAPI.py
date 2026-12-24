# -*- encoding: utf-8 -*-
'''
@File      :   protocolAPI.py
@Author    :   lunzhiPenxil仑质
@Contact   :   lunzhipenxil@gmail.com
@License   :   AGPL
@Copyright :   (C) 2020-2026, lunzhiPenxil仑质
@Desc      :   OneBot V11 通信共用的监听地址、鉴权与路径辅助
'''

import hmac
import http
from urllib.parse import parse_qs, urlsplit

DEFAULT_HOST = '0.0.0.0'
DEFAULT_RECONNECT_INTERVAL = 2.0
WS_PATH_ROLES = {
    '/': 'universal',
    '/api': 'api',
    '/event': 'event',
}


def get_host(conf):
    if not isinstance(conf, dict):
        return DEFAULT_HOST
    host = conf.get('host')
    if not isinstance(host, str):
        return DEFAULT_HOST
    text = host.strip()
    if not text:
        return DEFAULT_HOST
    if text.startswith('[') and text.endswith(']'):
        text = text[1:-1]
    return text or DEFAULT_HOST


def display_host(host):
    host = host if isinstance(host, str) and host.strip() else DEFAULT_HOST
    host = host.strip()
    if host in ('0.0.0.0', '::'):
        return 'localhost'
    if ':' in host and not host.startswith('['):
        return '[%s]' % host
    return host


def get_access_token(conf):
    if not isinstance(conf, dict):
        return ''
    token = conf.get('access_token')
    if token is None or str(token) == '':
        token = conf.get('token')
    if token is None:
        return ''
    return str(token)


def _header_value(headers, name):
    if headers is None:
        return None
    getter = getattr(headers, 'get', None)
    if callable(getter):
        try:
            value = getter(name)
        except (KeyError, TypeError):
            value = None
        if value is not None:
            return value
        try:
            value = getter(name.lower())
        except (KeyError, TypeError):
            value = None
        if value is not None:
            return value
    try:
        items = headers.items()
    except AttributeError:
        return None
    for key, value in items:
        if str(key).lower() == name.lower():
            return value
    return None


def extract_header_token(headers):
    auth = _header_value(headers, 'Authorization')
    if not isinstance(auth, str):
        return None
    value = auth.strip()
    if not value:
        return None
    parts = value.split(None, 1)
    if len(parts) == 2 and parts[0].lower() == 'bearer':
        return parts[1].strip()
    return None


def extract_query_token(query_data):
    if not isinstance(query_data, dict):
        return None
    values = query_data.get('access_token')
    if isinstance(values, list) and values:
        value = values[-1]
    else:
        value = values
    if value is None:
        return None
    text = str(value)
    return text if text else None


def extract_request_token(headers=None, query_data=None, path=None):
    token = extract_header_token(headers)
    if token is not None:
        return token
    if query_data is None and path:
        try:
            query_data = parse_qs(urlsplit(path).query, keep_blank_values=True)
        except ValueError:
            query_data = {}
    return extract_query_token(query_data)


def check_token(expected, provided):
    if not expected:
        return None
    if provided is None:
        return http.HTTPStatus.UNAUTHORIZED
    if not hmac.compare_digest(
        str(expected).encode('utf-8'),
        str(provided).encode('utf-8')
    ):
        return http.HTTPStatus.FORBIDDEN
    return None


def check_request_auth(conf, headers=None, query_data=None, path=None):
    return check_token(
        get_access_token(conf),
        extract_request_token(headers, query_data, path)
    )


def rejection_response(status, message):
    body = str(message).encode('utf-8')
    headers = [
        ('Content-Type', 'text/plain; charset=utf-8'),
        ('Content-Length', str(len(body))),
    ]
    return int(status), headers, body


def ws_role(path):
    if not isinstance(path, str) or not path:
        path = '/'
    try:
        raw_path = urlsplit(path).path or '/'
    except ValueError:
        return None
    if len(raw_path) > 1 and raw_path.endswith('/'):
        raw_path = raw_path[:-1]
    return WS_PATH_ROLES.get(raw_path)


def reconnect_interval(conf, default=DEFAULT_RECONNECT_INTERVAL):
    if not isinstance(conf, dict):
        return default
    value = conf.get('reconnect_interval')
    if value is None or isinstance(value, bool):
        return default
    try:
        number = float(value)
    except (TypeError, ValueError):
        return default
    if number <= 0:
        return default
    return number
