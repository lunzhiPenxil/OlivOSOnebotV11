# -*- encoding: utf-8 -*-
'''
@File      :   eventRouter.py
@Author    :   lunzhiPenxil仑质
@Contact   :   lunzhipenxil@gmail.com
@License   :   AGPL
@Copyright :   (C) 2020-2022, lunzhiPenxil仑质
@Desc      :   None
'''

import copy
import json
import re
import traceback
import os
import time
import hashlib

import OlivOS
import OlivOSOnebotV11


DEFAULT_MESSAGE_FORMAT = 'string'


def releaseDir(dir_path):
    if not os.path.exists(dir_path):
        os.makedirs(dir_path)


def normalize_message_format(value):
    if isinstance(value, str) and value.strip().lower() == 'array':
        return 'array'
    return DEFAULT_MESSAGE_FORMAT


def current_message_format():
    return normalize_message_format(
        getattr(OlivOSOnebotV11.main, 'messagePostFormat', DEFAULT_MESSAGE_FORMAT)
    )


def initMessageFormat():
    path = './plugin/data/OlivOSOnebotV11/config.json'
    try:
        with open(path, 'r', encoding='utf-8') as conf_f:
            conf_obj = json.loads(conf_f.read())
    except Exception:
        conf_obj = None
    if type(conf_obj) is not dict:
        conf_obj = {}
    return normalize_message_format(conf_obj.get('message_format'))


def initBotInfo(bot_info: dict, default_port=55009):
    tmp_default_port = default_port
    releaseDir('./plugin')
    releaseDir('./plugin/data')
    releaseDir('./plugin/data/OlivOSOnebotV11')
    path = './plugin/data/OlivOSOnebotV11/config.json'

    conf_obj = None
    try:
        conf_obj = None
        with open(path, 'r', encoding='utf-8') as conf_f:
            conf_obj = json.loads(conf_f.read())
    except Exception:
        conf_obj = None
    if type(conf_obj) is not dict:
        conf_obj = {}
    conf_obj.setdefault('route', [])
    conf_obj.setdefault('r-route', [])

    # route
    res_1 = None
    try:
        res_1 = {}
        for route_this in conf_obj['route']:
            if 'port' in route_this \
                    and 'hash' in route_this:
                route_entry = {
                    'hash': route_this['hash'],
                    'port': route_this['port']
                }
                for key in ('host', 'access_token', 'token'):
                    if key in route_this:
                        route_entry[key] = route_this[key]
                res_1[route_this['hash']] = route_entry
    except Exception:
        res_1 = None
    if res_1 is None:
        res_1 = {}
    for bot_info_hash in bot_info:
        if bot_info_hash not in res_1:
            res_1[bot_info_hash] = {
                'hash': bot_info_hash,
                'port': tmp_default_port
            }
    res_new = {}
    for bot_info_hash in res_1:
        if bot_info_hash in bot_info:
            res_new[bot_info_hash] = res_1[bot_info_hash]
    res_1 = res_new

    # r-route
    res_2 = None
    try:
        res_2 = {}
        for route_this in conf_obj['r-route']:
            if 'path' in route_this \
                    and 'hash' in route_this:
                route_entry = {
                    'hash': route_this['hash'],
                    'path': route_this['path']
                }
                for key in ('access_token', 'token', 'reconnect_interval'):
                    if key in route_this:
                        route_entry[key] = route_this[key]
                res_2[route_this['hash']] = route_entry
    except Exception:
        res_2 = None
    if res_2 is None:
        res_2 = {}
    for bot_info_hash in bot_info:
        if bot_info_hash not in res_2 \
            or (bot_info_hash in res_2 and
                'path' in res_2[bot_info_hash] and
                type(res_2[bot_info_hash]['path']) is not list):
            res_2[bot_info_hash] = {
                'hash': bot_info_hash,
                'path': []
            }
    res_new = {}
    for bot_info_hash in res_2:
        if bot_info_hash in bot_info:
            res_new[bot_info_hash] = res_2[bot_info_hash]
    res_2 = res_new

    for bot_info_hash in bot_info:
        OlivOSOnebotV11.main.eventRegDict.setdefault(bot_info_hash, {})

    return res_1, res_2


def initHttpBotInfo(bot_info):
    releaseDir('./plugin')
    releaseDir('./plugin/data')
    releaseDir('./plugin/data/OlivOSOnebotV11')
    path = './plugin/data/OlivOSOnebotV11/config.json'

    conf_obj = None
    try:
        with open(path, 'r', encoding='utf-8') as conf_f:
            conf_obj = json.loads(conf_f.read())
    except Exception:
        conf_obj = None
    if type(conf_obj) is not dict:
        conf_obj = {}
    conf_obj.setdefault('http-route', [])
    conf_obj.setdefault('r-http-route', [])

    res_1 = {}
    try:
        if type(conf_obj['http-route']) is list:
            for route_this in conf_obj['http-route']:
                if type(route_this) is not dict \
                        or 'hash' not in route_this:
                    continue
                res_this = {
                    'hash': route_this['hash'],
                    'port': route_this.get('port', None)
                }
                for key in ('host', 'access_token', 'token'):
                    if key in route_this:
                        res_this[key] = route_this[key]
                res_1[route_this['hash']] = res_this
    except Exception:
        res_1 = {}
    for bot_info_hash in bot_info:
        if bot_info_hash not in res_1:
            res_1[bot_info_hash] = {
                'hash': bot_info_hash,
                'port': None
            }
    res_new = {}
    for bot_info_hash in res_1:
        if bot_info_hash in bot_info:
            res_new[bot_info_hash] = res_1[bot_info_hash]
    res_1 = res_new

    res_2 = {}
    try:
        if type(conf_obj['r-http-route']) is list:
            for route_this in conf_obj['r-http-route']:
                if type(route_this) is not dict \
                        or 'hash' not in route_this:
                    continue
                path_this = route_this.get('path', [])
                if type(path_this) is not list:
                    path_this = []
                res_this = {
                    'hash': route_this['hash'],
                    'path': path_this
                }
                if 'secret' in route_this:
                    res_this['secret'] = route_this['secret']
                if 'timeout' in route_this:
                    res_this['timeout'] = route_this['timeout']
                res_2[route_this['hash']] = res_this
    except Exception:
        res_2 = {}
    for bot_info_hash in bot_info:
        if bot_info_hash not in res_2:
            res_2[bot_info_hash] = {
                'hash': bot_info_hash,
                'path': []
            }
    res_new = {}
    for bot_info_hash in res_2:
        if bot_info_hash in bot_info:
            res_new[bot_info_hash] = res_2[bot_info_hash]
    res_2 = res_new

    return res_1, res_2


def saveBotInfo(data, r_data, http_data=None, r_http_data=None):
    releaseDir('./plugin')
    releaseDir('./plugin/data')
    releaseDir('./plugin/data/OlivOSOnebotV11')
    path = './plugin/data/OlivOSOnebotV11/config.json'
    try:
        conf_old = None
        try:
            with open(path, 'r', encoding='utf-8') as conf_f:
                conf_old = json.loads(conf_f.read())
        except Exception:
            conf_old = None
        res = {
            'route': [],
            'r-route': []
        }
        for route_this in data:
            res['route'].append(data[route_this])
        for r_route_this in r_data:
            res['r-route'].append(r_data[r_route_this])
        if http_data is None:
            if type(conf_old) is dict and type(conf_old.get('http-route')) is list:
                res['http-route'] = conf_old['http-route']
        else:
            res['http-route'] = []
            for route_this in http_data:
                conf_this = http_data[route_this]
                res_this = {}
                for key in ('hash', 'port', 'host', 'access_token', 'token'):
                    if key in conf_this:
                        res_this[key] = conf_this[key]
                res['http-route'].append(res_this)
        if r_http_data is None:
            if type(conf_old) is dict and type(conf_old.get('r-http-route')) is list:
                res['r-http-route'] = conf_old['r-http-route']
        else:
            res['r-http-route'] = []
            for r_route_this in r_http_data:
                conf_this = r_http_data[r_route_this]
                res_this = {}
                for key in ('hash', 'path', 'secret', 'timeout'):
                    if key in conf_this:
                        res_this[key] = conf_this[key]
                res['r-http-route'].append(res_this)
        if current_message_format() == 'array':
            res['message_format'] = 'array'
        with open(path, 'w', encoding='utf-8') as conf_f:
            conf_f.write(
                json.dumps(
                    obj=res,
                    ensure_ascii=False,
                    indent=4
                )
            )
    except Exception:
        pass


HEARTBEAT_INTERVAL_MS = 5000


def as_bool(value):
    if isinstance(value, str):
        return value.strip().lower() in ('1', 'true', 'yes', 'on')
    return bool(value)


def is_known_bot(bot_hash):
    main = OlivOSOnebotV11.main
    return (
        bot_hash in main.botInfoDict
        or bot_hash in main.confDict
        or bot_hash in main.r_confDict
        or bot_hash in main.httpConfDict
        or bot_hash in main.r_httpConfDict
    )


def mapped_self_id(bot_hash, plugin_event=None):
    raw_id = None
    if plugin_event is not None:
        base_info = getattr(plugin_event, 'base_info', None)
        if isinstance(base_info, dict):
            raw_id = base_info.get('self_id')
        if raw_id is None:
            raw_id = getattr(getattr(plugin_event, 'bot_info', None), 'id', None)
    else:
        bot_info = OlivOSOnebotV11.main.botInfoDict.get(bot_hash)
        raw_id = getattr(bot_info, 'id', None)
    return setMappingIdDict(bot_hash, backport_int(raw_id))


def _host_self_open_id(bot_hash):
    procs = []
    proc = getattr(OlivOSOnebotV11.main, 'ProcObj', None)
    if proc is not None:
        procs.append(proc)
    gproc = getattr(getattr(OlivOS, 'pluginAPI', None), 'gProc', None)
    if gproc is not None and gproc not in procs:
        procs.append(gproc)
    for proc_this in procs:
        proc_data = getattr(proc_this, 'Proc_data', None)
        if isinstance(proc_data, dict):
            mapping = proc_data.get('qqGuildv2_self_openid')
            if isinstance(mapping, dict):
                value = mapping.get(bot_hash)
                if value is not None and str(value) != '':
                    return str(value)
    return None


def _ensure_self_alias_entry(bot_hash, plugin_event=None):
    mapped = mapped_self_id(bot_hash, plugin_event)
    entry = OlivOSOnebotV11.main.selfIdDict.get(bot_hash)
    if not isinstance(entry, dict):
        entry = {'raw': [], 'send': None, 'mapped': mapped}
        OlivOSOnebotV11.main.selfIdDict[bot_hash] = entry
    else:
        entry['mapped'] = mapped
    if entry.get('send') is None:
        openid = _host_self_open_id(bot_hash)
        if openid is not None:
            if openid not in entry['raw']:
                entry['raw'].append(openid)
            entry['send'] = openid
    return entry


def _register_self_aliases(bot_hash, plugin_event, event_data=None):
    entry = _ensure_self_alias_entry(bot_hash, plugin_event)
    extend = getattr(event_data, 'extend', None)
    if not isinstance(extend, dict):
        return entry
    for key in ('sub_self_open_id', 'sub_self_id'):
        value = extend.get(key)
        if value is None or str(value) == '':
            continue
        text = str(value)
        if text not in entry['raw']:
            entry['raw'].append(text)
        if key == 'sub_self_open_id' or entry.get('send') is None:
            entry['send'] = text
    return entry


def build_event_base(bot_hash, plugin_event, post_type):
    base_info = getattr(plugin_event, 'base_info', None)
    if not isinstance(base_info, dict):
        base_info = {}
    event_time = base_info.get('time')
    if event_time is None:
        event_time = backport_int(time.time())
    _register_self_aliases(bot_hash, plugin_event, getattr(plugin_event, 'data', None))
    return {
        'time': event_time,
        'self_id': mapped_self_id(bot_hash, plugin_event),
        'post_type': post_type,
    }


def build_lifecycle_event(bot_hash, sub_type='connect'):
    return {
        'time': backport_int(time.time()),
        'self_id': mapped_self_id(bot_hash),
        'post_type': 'meta_event',
        'meta_event_type': 'lifecycle',
        'sub_type': sub_type,
    }


def fakeHeartbeatGen():
    while True:
        try:
            ProcObj = OlivOSOnebotV11.main.ProcObj
            if ProcObj is not None:
                for botHash, bot_info in list(OlivOSOnebotV11.main.botInfoDict.items()):
                    fake_plugin_event = OlivOS.API.Event(
                        OlivOS.contentAPI.fake_sdk_event(
                            bot_info=bot_info,
                            fakename=OlivOSOnebotV11.main.pluginName
                        ),
                        ProcObj.log
                    )
                    rxEvent = OlivOSOnebotV11.eventRouter.rxEvent(
                        'heartbeat',
                        fake_plugin_event,
                        ProcObj
                    )
                    rxEvent.doRouter()
        except Exception as e:
            ProcObj = OlivOSOnebotV11.main.ProcObj
            if ProcObj is not None:
                skip_result = '%s\n%s' % (
                    str(e),
                    traceback.format_exc()
                )
                ProcObj.log(3, skip_result, [
                    ('OlivOSOnebotV11', 'default')
                ])
        time.sleep(HEARTBEAT_INTERVAL_MS / 1000.0)


class rxEvent(object):
    def __init__(self, funcType, plugin_event, Proc):
        self.funcType = funcType
        self.plugin_event = plugin_event
        self.Proc = Proc
        self.rvData = None
        self.rvMsg = None

    def doRouter(self):
        bot_hash = getattr(getattr(self.plugin_event, 'bot_info', None), 'hash', None)
        try:
            if is_known_bot(bot_hash) and hasattr(eventRouter, self.funcType):
                getattr(eventRouter, self.funcType)(self, msgType='msg')
            if self.rvData is not None:
                self.rvMsg = json.dumps(self.rvData)
        except Exception as e:
            skip_result = '%s\n%s' % (
                str(e),
                traceback.format_exc()
            )
            self.Proc.log(3, skip_result, [
                ('OlivOSOnebotV11', 'default')
            ])
        if self.rvMsg is None:
            return
        try:
            if bot_hash in OlivOSOnebotV11.main.r_httpConfDict:
                OlivOSOnebotV11.httpPost.send(bot_hash, self.rvMsg, self.plugin_event)
        except Exception as e:
            skip_result = '%s\n%s' % (
                str(e),
                traceback.format_exc()
            )
            self.Proc.log(3, skip_result, [
                ('OlivOSOnebotV11', 'default')
            ])
        try:
            client_map = OlivOSOnebotV11.websocketServer.clientMapDict
            client_dict = OlivOSOnebotV11.websocketServer.clientDict
            if bot_hash in client_map and client_map[bot_hash] in client_dict:
                for client in client_dict[client_map[bot_hash]]:
                    if getattr(client.get('obj'), 'accept_events', True):
                        client['obj'].sendMessage(self.rvMsg)
        except Exception as e:
            skip_result = '%s\n%s' % (
                str(e),
                traceback.format_exc()
            )
            self.Proc.log(3, skip_result, [
                ('OlivOSOnebotV11', 'default')
            ])
        try:
            if bot_hash in OlivOSOnebotV11.websocketLink.clientDict:
                OlivOSOnebotV11.websocketLink.send(bot_hash, self.rvMsg)
        except Exception as e:
            skip_result = '%s\n%s' % (
                str(e),
                traceback.format_exc()
            )
            self.Proc.log(3, skip_result, [
                ('OlivOSOnebotV11', 'default')
            ])


SEGMENT_ID_FIELDS = {
    'at': ('qq', 'id'),
    'reply': ('id',),
    'forward': ('id',),
    'node': ('id', 'user_id'),
    'poke': ('id', 'qq', 'user_id', 'target_id'),
    'contact': ('id',),
}

CQ_CODE_PATTERN = re.compile(r'\[CQ:([A-Za-z0-9_]+)(,[^\]]*)?\]')


def _map_id_outgoing(bot_hash, value):
    if bot_hash is None or value is None:
        return value
    if isinstance(value, str) and value.strip() == 'all':
        return 'all'
    entry = _ensure_self_alias_entry(bot_hash)
    if str(value) in entry['raw']:
        return entry['mapped']
    return setMappingIdDict(bot_hash, backport_int(value))


def _map_id_incoming(bot_hash, value):
    if bot_hash is None or value is None:
        return value
    if isinstance(value, str) and value.strip() == 'all':
        return 'all'
    entry = _ensure_self_alias_entry(bot_hash)
    if entry.get('send') is not None and str(value) == str(entry['mapped']):
        return entry['send']
    return getMappingIdDict(bot_hash, value)


def _map_para_data_outgoing(bot_hash, para_type, data):
    if not isinstance(data, dict):
        return data
    mapped = dict(data)
    if bot_hash is None:
        return mapped
    fields = SEGMENT_ID_FIELDS.get(para_type, ())
    for field in fields:
        if field in mapped and mapped[field] is not None:
            mapped[field] = _map_id_outgoing(bot_hash, mapped[field])
    return mapped


def _map_cq_string_outgoing(bot_hash, text):
    if bot_hash is None or not isinstance(text, str) or '[CQ:' not in text:
        return text

    def replace(match):
        cq_type = match.group(1)
        params = match.group(2) or ''
        fields = SEGMENT_ID_FIELDS.get(cq_type, ())
        if not fields or not params:
            return match.group(0)
        parts = params.split(',')
        changed = False
        new_parts = []
        for part in parts:
            if '=' in part:
                key, value = part.split('=', 1)
                if key in fields and value and value.strip() != 'all':
                    mapped = _map_id_outgoing(bot_hash, value)
                    if str(mapped) != value:
                        value = str(mapped)
                        changed = True
                part = key + '=' + value
            new_parts.append(part)
        if not changed:
            return match.group(0)
        return '[CQ:' + cq_type + ','.join(new_parts) + ']'

    return CQ_CODE_PATTERN.sub(replace, text)


def _map_cq_string_incoming(bot_hash, text):
    if bot_hash is None or not isinstance(text, str) or '[CQ:' not in text:
        return text

    def replace(match):
        cq_type = match.group(1)
        params = match.group(2) or ''
        fields = SEGMENT_ID_FIELDS.get(cq_type, ())
        if not fields or not params:
            return match.group(0)
        parts = params.split(',')
        changed = False
        new_parts = []
        for part in parts:
            if '=' in part:
                key, value = part.split('=', 1)
                if key in fields and value and value.strip() != 'all':
                    unmapped = _map_id_incoming(bot_hash, value)
                    if str(unmapped) != value:
                        value = str(unmapped)
                        changed = True
                part = key + '=' + value
            new_parts.append(part)
        if not changed:
            return match.group(0)
        return '[CQ:' + cq_type + ','.join(new_parts) + ']'

    return CQ_CODE_PATTERN.sub(replace, text)


def paraMapper(paraList, msgType='para', botHash=None):
    res = []
    if 'para' == msgType:
        for para in paraList:
            para_type = getattr(para, 'type', None)
            data = _map_para_data_outgoing(botHash, para_type, getattr(para, 'data', None))
            if para_type == 'at':
                tmp_para = {'type': 'at', 'data': {}}
                tmp_para['data']['qq'] = data.get('id') if isinstance(data, dict) else None
                res.append(tmp_para)
            else:
                res.append({'type': para_type, 'data': data})
    elif 'msg' == msgType:
        res = ''
        for para in paraList:
            para_type = getattr(para, 'type', None)
            data = _map_para_data_outgoing(botHash, para_type, getattr(para, 'data', None))
            if botHash is None:
                res += para.CQ()
                continue
            copied = copy.copy(para)
            copied.data = data
            res += copied.CQ()
    return res


def _map_segment_incoming(bot_hash, segment):
    if not isinstance(segment, dict):
        return segment
    segment_type = segment.get('type')
    data = segment.get('data')
    if not isinstance(data, dict):
        return segment
    mapped = dict(data)
    if bot_hash is not None:
        fields = SEGMENT_ID_FIELDS.get(segment_type, ())
        for field in fields:
            if field in mapped and mapped[field] is not None:
                mapped[field] = _map_id_incoming(bot_hash, mapped[field])
    if segment_type == 'at':
        at_data = {'id': mapped.get('qq')}
        if mapped.get('name') is not None:
            at_data['name'] = mapped.get('name')
        return {'type': 'at', 'data': at_data}
    return {'type': segment_type, 'data': mapped}


def paraRvMapper(paraList, botHash=None):
    res = None
    res_list = []
    if type(paraList) is list:
        for para in paraList:
            tmp_para = _map_segment_incoming(botHash, para)
            tmp_para_this = None
            if hasattr(OlivOS.messageAPI.PARA, tmp_para['type']):
                tmp_para_this = getattr(OlivOS.messageAPI.PARA, tmp_para['type'])(**tmp_para['data'])
            res_list.append(tmp_para_this)
        res = OlivOS.messageAPI.Message_templet(
            'olivos_para',
            res_list
        )
    else:
        res = OlivOS.messageAPI.Message_templet(
            'old_string',
            _map_cq_string_incoming(botHash, str(paraList))
        )
    return res


def build_send_message(params, botHash=None):
    message = params['message']
    if as_bool(params.get('auto_escape', False)) and isinstance(message, str):
        return OlivOS.messageAPI.Message_templet(
            'olivos_para',
            [OlivOS.messageAPI.PARA.text(text=message)]
        )
    return paraRvMapper(message, botHash)


def updateHostIdDict(botHash, hostId, groupId):
    if hostId is not None:
        if botHash not in OlivOSOnebotV11.main.hostIdDict:
            OlivOSOnebotV11.main.hostIdDict[botHash] = {}
        OlivOSOnebotV11.main.hostIdDict[botHash][str(groupId)] = str(hostId)


def getHostIdDict(botHash, groupId):
    res = None
    if botHash in OlivOSOnebotV11.main.hostIdDict:
        if str(groupId) in OlivOSOnebotV11.main.hostIdDict[botHash]:
            res = OlivOSOnebotV11.main.hostIdDict[botHash][str(groupId)]
    if res == 'None':
        res = None
    return res


def setMappingIdDict(botHash: str, id):
    try:
        targetId = int(id)
    except (TypeError, ValueError, OverflowError):
        targetId = None
    if targetId is None:
        targetId_hash = hashlib.new('md5')
        targetId_hash.update(str(id).encode(encoding='UTF-8'))
        targetId = int(int(targetId_hash.hexdigest(), 16) % 1000000000)
    OlivOSOnebotV11.main.mappingIdDict.setdefault(botHash, {})
    if str(targetId) != str(id):
        OlivOSOnebotV11.main.mappingIdDict[botHash][str(targetId)] = id
    return targetId


def getMappingIdDict(botHash: str, id):
    res = OlivOSOnebotV11.main.mappingIdDict.get(botHash, {}).get(str(id), id)
    if res == 'None':
        res = None
    return res


def updateEventRegDict(botHash: str, key: str, event):
    OlivOSOnebotV11.main.eventRegDict.setdefault(botHash, {})
    OlivOSOnebotV11.main.eventRegDict[botHash][key] = event


def getEventRegDict(botHash: str, key: str):
    res = OlivOSOnebotV11.main.eventRegDict.get(botHash, {}).get(key, None)
    return res


class eventRouter(object):
    def heartbeat(eventObj: rxEvent, **kwargs):
        botHash = eventObj.plugin_event.bot_info.hash
        eventObj.rvData = {
            'time': backport_int(time.time()),
            'self_id': mapped_self_id(botHash, eventObj.plugin_event),
            'post_type': 'meta_event',
            'meta_event_type': 'heartbeat',
            'status': {
                'online': True,
                'good': True,
            },
            'interval': HEARTBEAT_INTERVAL_MS,
        }

    def group_message(eventObj: rxEvent, **kwargs):
        botHash = eventObj.plugin_event.bot_info.hash
        eventData = eventObj.plugin_event.data
        message_paras = eventData.message.data
        sender_data = getattr(eventData, 'sender', None)
        if not isinstance(sender_data, dict):
            sender_data = {}
        eventObj.rvData = build_event_base(botHash, eventObj.plugin_event, 'message')
        eventObj.rvData['message_type'] = 'group'
        sub_type = getattr(eventData, 'sub_type', None)
        if sub_type not in ('normal', 'anonymous', 'notice'):
            sub_type = 'normal'
        eventObj.rvData['sub_type'] = sub_type
        eventObj.rvData['message_id'] = setMappingIdDict(botHash, backport_int(eventData.message_id))
        eventObj.rvData['user_id'] = setMappingIdDict(botHash, backport_int(eventData.user_id))
        eventObj.rvData['group_id'] = setMappingIdDict(botHash, backport_int(eventData.group_id))
        eventObj.rvData['message'] = paraMapper(
            message_paras,
            msgType='para' if current_message_format() == 'array' else 'msg',
            botHash=botHash
        )
        eventObj.rvData['raw_message'] = paraMapper(message_paras, msgType='msg', botHash=botHash)
        eventObj.rvData['anonymous'] = None
        eventObj.rvData['font'] = backport_int(getattr(eventData, 'font', None) or 1)
        sender = {
            'user_id': eventObj.rvData['user_id'],
            'nickname': str(sender_data.get('name', sender_data.get('nickname', ''))),
            'role': sender_data.get('role', 'member'),
            'sex': sender_data.get('sex', 'unknown'),
            'age': backport_int(sender_data.get('age', 0)),
        }
        for key in ('card', 'area', 'level', 'title'):
            if key in sender_data and sender_data[key] is not None:
                sender[key] = sender_data[key]
        eventObj.rvData['sender'] = sender
        updateHostIdDict(
            botHash=botHash,
            hostId=str(getattr(eventData, 'host_id', None)),
            groupId=str(eventData.group_id)
        )
        updateEventRegDict(
            botHash=botHash,
            key=f'group_message/{eventObj.rvData["group_id"]}',
            event=eventObj.plugin_event
        )

    def private_message(eventObj: rxEvent, **kwargs):
        botHash = eventObj.plugin_event.bot_info.hash
        eventData = eventObj.plugin_event.data
        message_paras = eventData.message.data
        sender_data = getattr(eventData, 'sender', None)
        if not isinstance(sender_data, dict):
            sender_data = {}
        eventObj.rvData = build_event_base(botHash, eventObj.plugin_event, 'message')
        eventObj.rvData['message_type'] = 'private'
        sub_type = getattr(eventData, 'sub_type', None)
        if sub_type not in ('friend', 'group', 'other'):
            sub_type = 'friend'
        eventObj.rvData['sub_type'] = sub_type
        eventObj.rvData['message_id'] = setMappingIdDict(botHash, backport_int(eventData.message_id))
        eventObj.rvData['user_id'] = setMappingIdDict(botHash, backport_int(eventData.user_id))
        eventObj.rvData['message'] = paraMapper(
            message_paras,
            msgType='para' if current_message_format() == 'array' else 'msg',
            botHash=botHash
        )
        eventObj.rvData['raw_message'] = paraMapper(message_paras, msgType='msg', botHash=botHash)
        eventObj.rvData['font'] = backport_int(getattr(eventData, 'font', None) or 1)
        eventObj.rvData['sender'] = {
            'user_id': eventObj.rvData['user_id'],
            'nickname': str(sender_data.get('name', sender_data.get('nickname', ''))),
            'sex': sender_data.get('sex', 'unknown'),
            'age': backport_int(sender_data.get('age', 0)),
        }
        updateEventRegDict(
            botHash=botHash,
            key=f'private_message/{eventObj.rvData["user_id"]}',
            event=eventObj.plugin_event
        )

    def group_file_upload(eventObj: rxEvent, **kwargs):
        botHash = eventObj.plugin_event.bot_info.hash
        eventData = eventObj.plugin_event.data
        eventObj.rvData = build_event_base(botHash, eventObj.plugin_event, 'notice')
        eventObj.rvData['notice_type'] = 'group_upload'
        eventObj.rvData['group_id'] = setMappingIdDict(botHash, backport_int(eventData.group_id))
        eventObj.rvData['user_id'] = setMappingIdDict(botHash, backport_int(eventData.user_id))
        file_data = getattr(eventData, 'file', None)
        if not isinstance(file_data, dict):
            file_data = {}
        eventObj.rvData['file'] = {
            'id': str(file_data.get('id', '')),
            'name': str(file_data.get('name', '')),
            'size': backport_int(file_data.get('size', 0)),
            'busid': backport_int(file_data.get('busid', 0)),
        }

    def group_admin(eventObj: rxEvent, **kwargs):
        botHash = eventObj.plugin_event.bot_info.hash
        eventData = eventObj.plugin_event.data
        sub_type = getattr(eventData, 'action', None)
        if sub_type not in ('set', 'unset'):
            sub_type = 'unset'
        eventObj.rvData = build_event_base(botHash, eventObj.plugin_event, 'notice')
        eventObj.rvData['notice_type'] = 'group_admin'
        eventObj.rvData['sub_type'] = sub_type
        eventObj.rvData['group_id'] = setMappingIdDict(botHash, backport_int(eventData.group_id))
        eventObj.rvData['user_id'] = setMappingIdDict(botHash, backport_int(eventData.user_id))

    def group_member_decrease(eventObj: rxEvent, **kwargs):
        botHash = eventObj.plugin_event.bot_info.hash
        eventData = eventObj.plugin_event.data
        sub_type = getattr(eventData, 'action', None)
        if sub_type not in ('leave', 'kick', 'kick_me'):
            sub_type = 'leave'
        operator_id = getattr(eventData, 'operator_id', None)
        if operator_id is None:
            operator_id = eventData.user_id
        eventObj.rvData = build_event_base(botHash, eventObj.plugin_event, 'notice')
        eventObj.rvData['notice_type'] = 'group_decrease'
        eventObj.rvData['sub_type'] = sub_type
        eventObj.rvData['group_id'] = setMappingIdDict(botHash, backport_int(eventData.group_id))
        eventObj.rvData['operator_id'] = setMappingIdDict(botHash, backport_int(operator_id))
        eventObj.rvData['user_id'] = setMappingIdDict(botHash, backport_int(eventData.user_id))

    def group_member_increase(eventObj: rxEvent, **kwargs):
        botHash = eventObj.plugin_event.bot_info.hash
        eventData = eventObj.plugin_event.data
        sub_type = getattr(eventData, 'action', None)
        if sub_type not in ('approve', 'invite'):
            sub_type = 'approve'
        operator_id = getattr(eventData, 'operator_id', None)
        if operator_id is None:
            operator_id = eventData.user_id
        eventObj.rvData = build_event_base(botHash, eventObj.plugin_event, 'notice')
        eventObj.rvData['notice_type'] = 'group_increase'
        eventObj.rvData['sub_type'] = sub_type
        eventObj.rvData['group_id'] = setMappingIdDict(botHash, backport_int(eventData.group_id))
        eventObj.rvData['operator_id'] = setMappingIdDict(botHash, backport_int(operator_id))
        eventObj.rvData['user_id'] = setMappingIdDict(botHash, backport_int(eventData.user_id))

    def group_ban(eventObj: rxEvent, **kwargs):
        botHash = eventObj.plugin_event.bot_info.hash
        eventData = eventObj.plugin_event.data
        action = getattr(eventData, 'action', None)
        sub_type = 'ban' if action in ('ban', 'enable') else 'lift_ban'
        eventObj.rvData = build_event_base(botHash, eventObj.plugin_event, 'notice')
        eventObj.rvData['notice_type'] = 'group_ban'
        eventObj.rvData['sub_type'] = sub_type
        operator_id = getattr(eventData, 'operator_id', None)
        if operator_id is None:
            operator_id = eventData.user_id
        eventObj.rvData['group_id'] = setMappingIdDict(botHash, backport_int(eventData.group_id))
        eventObj.rvData['operator_id'] = setMappingIdDict(botHash, backport_int(operator_id))
        eventObj.rvData['user_id'] = setMappingIdDict(botHash, backport_int(eventData.user_id))
        eventObj.rvData['duration'] = backport_int(getattr(eventData, 'duration', 0) or 0)

    def friend_add(eventObj: rxEvent, **kwargs):
        botHash = eventObj.plugin_event.bot_info.hash
        eventObj.rvData = build_event_base(botHash, eventObj.plugin_event, 'notice')
        eventObj.rvData['notice_type'] = 'friend_add'
        eventObj.rvData['user_id'] = setMappingIdDict(
            botHash,
            backport_int(eventObj.plugin_event.data.user_id)
        )

    def group_message_recall(eventObj: rxEvent, **kwargs):
        botHash = eventObj.plugin_event.bot_info.hash
        eventData = eventObj.plugin_event.data
        eventObj.rvData = build_event_base(botHash, eventObj.plugin_event, 'notice')
        eventObj.rvData['notice_type'] = 'group_recall'
        eventObj.rvData['group_id'] = setMappingIdDict(botHash, backport_int(eventData.group_id))
        eventObj.rvData['user_id'] = setMappingIdDict(botHash, backport_int(eventData.user_id))
        eventObj.rvData['operator_id'] = setMappingIdDict(botHash, backport_int(eventData.operator_id))
        eventObj.rvData['message_id'] = setMappingIdDict(botHash, backport_int(eventData.message_id))

    def private_message_recall(eventObj: rxEvent, **kwargs):
        botHash = eventObj.plugin_event.bot_info.hash
        eventData = eventObj.plugin_event.data
        eventObj.rvData = build_event_base(botHash, eventObj.plugin_event, 'notice')
        eventObj.rvData['notice_type'] = 'friend_recall'
        eventObj.rvData['user_id'] = setMappingIdDict(botHash, backport_int(eventData.user_id))
        eventObj.rvData['message_id'] = setMappingIdDict(botHash, backport_int(eventData.message_id))

    def poke(eventObj: rxEvent, **kwargs):
        botHash = eventObj.plugin_event.bot_info.hash
        eventData = eventObj.plugin_event.data
        eventObj.rvData = build_event_base(botHash, eventObj.plugin_event, 'notice')
        eventObj.rvData['notice_type'] = 'notify'
        eventObj.rvData['sub_type'] = 'poke'
        raw_group_id = getattr(eventData, 'group_id', None)
        if raw_group_id not in (None, '', '-1', -1, 'None'):
            eventObj.rvData['group_id'] = setMappingIdDict(botHash, backport_int(raw_group_id))
        eventObj.rvData['user_id'] = setMappingIdDict(botHash, backport_int(eventData.user_id))
        eventObj.rvData['target_id'] = setMappingIdDict(botHash, backport_int(eventData.target_id))

    def group_lucky_king(eventObj: rxEvent, **kwargs):
        botHash = eventObj.plugin_event.bot_info.hash
        eventData = eventObj.plugin_event.data
        eventObj.rvData = build_event_base(botHash, eventObj.plugin_event, 'notice')
        eventObj.rvData['notice_type'] = 'notify'
        eventObj.rvData['sub_type'] = 'lucky_king'
        eventObj.rvData['group_id'] = setMappingIdDict(botHash, backport_int(eventData.group_id))
        eventObj.rvData['user_id'] = setMappingIdDict(botHash, backport_int(eventData.user_id))
        eventObj.rvData['target_id'] = setMappingIdDict(botHash, backport_int(eventData.target_id))

    def group_honor(eventObj: rxEvent, **kwargs):
        botHash = eventObj.plugin_event.bot_info.hash
        eventData = eventObj.plugin_event.data
        eventObj.rvData = build_event_base(botHash, eventObj.plugin_event, 'notice')
        eventObj.rvData['notice_type'] = 'notify'
        eventObj.rvData['sub_type'] = 'honor'
        eventObj.rvData['group_id'] = setMappingIdDict(botHash, backport_int(eventData.group_id))
        eventObj.rvData['user_id'] = setMappingIdDict(botHash, backport_int(eventData.user_id))
        eventObj.rvData['honor_type'] = str(getattr(eventData, 'type', None) or 'talkative')

    def friend_add_request(eventObj: rxEvent, **kwargs):
        botHash = eventObj.plugin_event.bot_info.hash
        eventData = eventObj.plugin_event.data
        eventObj.rvData = build_event_base(botHash, eventObj.plugin_event, 'request')
        eventObj.rvData['request_type'] = 'friend'
        eventObj.rvData['user_id'] = setMappingIdDict(botHash, backport_int(eventData.user_id))
        eventObj.rvData['comment'] = str(getattr(eventData, 'comment', '') or '')
        eventObj.rvData['flag'] = str(getattr(eventData, 'flag', '') or '')

    def group_add_request(eventObj: rxEvent, **kwargs):
        eventObj.rvData = _group_request_event(eventObj, 'add')

    def group_invite_request(eventObj: rxEvent, **kwargs):
        eventObj.rvData = _group_request_event(eventObj, 'invite')


def _group_request_event(eventObj, sub_type):
    botHash = eventObj.plugin_event.bot_info.hash
    eventData = eventObj.plugin_event.data
    data = build_event_base(botHash, eventObj.plugin_event, 'request')
    data['request_type'] = 'group'
    data['sub_type'] = sub_type
    data['group_id'] = setMappingIdDict(botHash, backport_int(eventData.group_id))
    data['user_id'] = setMappingIdDict(botHash, backport_int(eventData.user_id))
    data['comment'] = str(getattr(eventData, 'comment', '') or '')
    data['flag'] = str(getattr(eventData, 'flag', '') or '')
    return data


class txEvent(object):
    def __init__(self, ws, hostType='ws', msg: 'str|None' = None, hash=None):
        self.active = True
        self.hostType = hostType
        self.ws = ws
        self.hash = hash
        self.raw = msg
        if self.hostType in ('ws', 'http'):
            self.raw = ws.data
        self.json = None
        self.funcType = None
        self.echo = None
        self.has_echo = False
        self.params = None
        self.plugin_event = None
        self.Proc = OlivOSOnebotV11.main.ProcObj
        self.rvData = None
        self.rvMsg = None
        self.doInit()

    def doInit(self):
        try:
            self.json = json.loads(self.raw)
            if isinstance(self.json, dict):
                self.echo = self.json.get('echo')
                self.has_echo = 'echo' in self.json
            self.funcType = self.json['action']
            if not isinstance(self.funcType, str) or len(self.funcType) <= 0 \
                    or self.funcType.startswith('_'):
                raise ValueError('invalid action')
            self.params = self.json.get('params', {})
            if not isinstance(self.params, dict):
                raise ValueError('invalid params')
        except (TypeError, ValueError, KeyError):
            self.active = False
        if self.active:
            self.Proc.log(1, 'websocket receive action [%s]' % self.funcType, [
                ('OlivOSOnebotV11', 'default')
            ])
        botInfoDict_key = None
        if self.hostType in ('ws', 'http'):
            if self.active:
                server_port = getattr(self.ws, 'server_port', None)
                if server_port is None:
                    try:
                        server_port = list(self.ws.server.serversocket.getsockname())[1]
                    except Exception:
                        server_port = None
                bot_hash_this = getattr(self.ws, 'bot_hash', None)
                if bot_hash_this in OlivOSOnebotV11.main.botInfoDict:
                    botInfoDict_key = bot_hash_this
                elif server_port is not None:
                    server_port = str(server_port)
                    client_dict = OlivOSOnebotV11.websocketServer.clientDict
                    if server_port in client_dict:
                        if len(client_dict[server_port]) >= 1:
                            botInfoDict_key = client_dict[server_port][0]['info']['hash']
                if botInfoDict_key is None:
                    if len(list(OlivOSOnebotV11.main.confDict)) >= 1:
                        botInfoDict_key = list(OlivOSOnebotV11.main.confDict)[0]
                        pass
        if 'r-ws' == self.hostType:
            if self.hash is not None:
                botInfoDict_key = self.hash
        if botInfoDict_key is not None:
            self.plugin_event = OlivOS.API.Event(
                OlivOS.contentAPI.fake_sdk_event(
                    bot_info=OlivOSOnebotV11.main.botInfoDict[botInfoDict_key],
                    fakename=OlivOSOnebotV11.main.pluginName
                ),
                self.Proc.log
            )

    def build_response(self, status, retcode, data):
        resData = {
            'status': status,
            'retcode': retcode,
            'data': data,
        }
        if self.has_echo:
            resData['echo'] = self.echo
        return json.dumps(resData)

    def doRouter(self):
        try:
            if self.active:
                handler = getattr(actionRouter, self.funcType, None)
                if not callable(handler):
                    self.rvMsg = self.build_response('failed', 1404, None)
                else:
                    failed_code = None
                    try:
                        handler(self)
                    except (KeyError, TypeError, ValueError) as e:
                        skip_result = '%s\n%s' % (
                            str(e),
                            traceback.format_exc()
                        )
                        if self.Proc is not None:
                            self.Proc.log(3, skip_result, [
                                ('OlivOSOnebotV11', 'default')
                            ])
                        failed_code = 1400
                    except Exception as e:
                        skip_result = '%s\n%s' % (
                            str(e),
                            traceback.format_exc()
                        )
                        if self.Proc is not None:
                            self.Proc.log(3, skip_result, [
                                ('OlivOSOnebotV11', 'default')
                            ])
                        failed_code = 1500
                    else:
                        if not self.active:
                            failed_code = 1500
                    if failed_code is None:
                        self.rvMsg = self.build_response('ok', 0, self.rvData)
                    else:
                        self.rvMsg = self.build_response('failed', failed_code, None)
            if self.hostType in ('ws', 'http'):
                if self.rvMsg is not None:
                    self.ws.sendMessage(self.rvMsg)
            if 'r-ws' == self.hostType:
                if self.rvMsg is not None:
                    self.ws.send(self.rvMsg)
        except Exception as e:
            skip_result = '%s\n%s' % (
                str(e),
                traceback.format_exc()
            )
            if self.Proc is not None:
                self.Proc.log(3, skip_result, [
                    ('OlivOSOnebotV11', 'default')
                ])


class actionRouter(object):
    def get_msg(eventObj):
        botHash = getattr(getattr(eventObj.plugin_event, 'bot_info', None), 'hash', None)
        res = eventObj.plugin_event.get_msg(
            message_id=str(getMappingIdDict(botHash, eventObj.params['message_id']))
        )
        if res is None:
            eventObj.rvData = {}
        elif res['active']:
            eventObj.rvData = {}
            eventObj.rvData['message_id'] = res['data']['message_id']
            eventObj.rvData['real_id'] = res['data']['id']
            eventObj.rvData['sender'] = {}
            eventObj.rvData['sender']['user_id'] = backport_int(res['data']['sender']['id'])
            eventObj.rvData['sender']['nickname'] = res['data']['sender']['name']
            eventObj.rvData['time'] = res['data']['time']
            message = res['data']['message']
            raw_message = res['data']['raw_message']
            if isinstance(message, str):
                message = _map_cq_string_outgoing(botHash, message)
            if isinstance(raw_message, str):
                raw_message = _map_cq_string_outgoing(botHash, raw_message)
            eventObj.rvData['message'] = message
            eventObj.rvData['raw_message'] = raw_message
        else:
            eventObj.active = False

    def get_login_info(eventObj):
        res = eventObj.plugin_event.get_login_info()
        if res is None:
            eventObj.active = False
        elif res['active']:
            eventObj.rvData = {}
            eventObj.rvData['user_id'] = backport_int(res['data']['id'])
            eventObj.rvData['nickname'] = res['data']['name']
        else:
            eventObj.active = False

    def get_group_list(eventObj):
        res = eventObj.plugin_event.get_group_list()
        if res is None:
            eventObj.rvData = []
        elif res['active']:
            eventObj.rvData = []
            for data_this in res['data']:
                tmp_data_this = {}
                tmp_data_this['group_id'] = backport_int(data_this['id'])
                tmp_data_this['group_name'] = data_this['name']
                tmp_data_this['group_memo'] = data_this['memo']
                tmp_data_this['member_count'] = data_this['member_count']
                tmp_data_this['max_member_count'] = data_this['max_member_count']
                eventObj.rvData.append(tmp_data_this)
        else:
            eventObj.active = False

    def get_group_info(eventObj):
        res = eventObj.plugin_event.get_group_info(
            group_id=str(eventObj.params['group_id'])
        )
        if res is None:
            eventObj.rvData = {}
        elif res['active']:
            eventObj.rvData = {}
            eventObj.rvData['group_id'] = backport_int(res['data']['id'])
            eventObj.rvData['group_name'] = res['data']['name']
            eventObj.rvData['group_memo'] = res['data']['memo']
            eventObj.rvData['member_count'] = res['data']['member_count']
            eventObj.rvData['max_member_count'] = res['data']['max_member_count']
        else:
            eventObj.active = False

    def get_stranger_info(eventObj):
        res = eventObj.plugin_event.get_stranger_info(
            user_id=str(eventObj.params['user_id'])
        )
        if res is None:
            eventObj.rvData = {}
        elif res['active']:
            eventObj.rvData = {}
            eventObj.rvData['user_id'] = backport_int(res['data']['id'])
            eventObj.rvData['nickname'] = res['data']['name']
        else:
            eventObj.active = False

    def get_friend_list(eventObj):
        res = eventObj.plugin_event.get_friend_list()
        if res is None:
            eventObj.rvData = []
        elif res['active']:
            eventObj.rvData = []
            for data_this in res['data']:
                tmp_data_this = {}
                tmp_data_this['user_id'] = backport_int(data_this['id'])
                tmp_data_this['nickname'] = data_this['name']
                eventObj.rvData.append(tmp_data_this)
        else:
            eventObj.active = False

    def get_group_member_info(eventObj):
        res = eventObj.plugin_event.get_group_member_info(
            group_id=str(eventObj.params['group_id']),
            user_id=str(eventObj.params['user_id'])
        )
        if res is None:
            eventObj.rvData = {}
        elif res['active']:
            eventObj.rvData = {}
            eventObj.rvData['group_id'] = res['data']['group_id']
            eventObj.rvData['user_id'] = backport_int(res['data']['id'])
            eventObj.rvData['join_time'] = res['data']['times']['join_time']
            eventObj.rvData['last_sent_time'] = res['data']['times']['last_sent_time']
            eventObj.rvData['shut_up_timestamp'] = res['data']['times']['shut_up_timestamp']
            eventObj.rvData['role'] = res['data']['role']
            eventObj.rvData['card'] = res['data']['card']
            eventObj.rvData['title'] = res['data']['title']
        else:
            eventObj.active = False

    def get_group_member_list(eventObj):
        res = eventObj.plugin_event.get_group_member_list(
            group_id=str(eventObj.params['group_id'])
        )
        if res is None:
            eventObj.rvData = []
        elif res['active']:
            eventObj.rvData = []
            for data_this in res['data']:
                tmp_data_this = {}
                tmp_data_this['group_id'] = data_this['group_id']
                tmp_data_this['user_id'] = backport_int(data_this['id'])
                tmp_data_this['join_time'] = data_this['times']['join_time']
                tmp_data_this['last_sent_time'] = data_this['times']['last_sent_time']
                tmp_data_this['shut_up_timestamp'] = data_this['times']['shut_up_timestamp']
                tmp_data_this['role'] = data_this['role']
                tmp_data_this['card'] = data_this['card']
                tmp_data_this['title'] = data_this['title']
                eventObj.rvData.append(tmp_data_this)
        else:
            eventObj.active = False

    def can_send_image(eventObj):
        res = eventObj.plugin_event.can_send_image()
        if res is None:
            eventObj.rvData = {}
            eventObj.rvData['yes'] = False
        elif res['active']:
            eventObj.rvData = {}
            eventObj.rvData['yes'] = res['data']['yes']
        else:
            eventObj.active = False

    def can_send_record(eventObj):
        res = eventObj.plugin_event.can_send_record()
        if res is None:
            eventObj.rvData = {}
            eventObj.rvData['yes'] = False
        elif res['active']:
            eventObj.rvData = {}
            eventObj.rvData['yes'] = res['data']['yes']
        else:
            eventObj.active = False

    def get_status(eventObj):
        res = eventObj.plugin_event.get_status()
        if res is None:
            eventObj.active = False
        elif res['active']:
            data = res.get('data') or {}
            online = bool(data.get('online', False))
            good = data.get('good')
            if good is None:
                good = online
            eventObj.rvData = {
                'online': online,
                'good': bool(good),
            }
        else:
            eventObj.active = False

    def get_version_info(eventObj):
        res = eventObj.plugin_event.get_version_info()
        if res is None:
            eventObj.active = False
        elif res['active']:
            data = res.get('data') or {}
            eventObj.rvData = {}
            eventObj.rvData['app_name'] = data.get('name')
            eventObj.rvData['app_full_name'] = data.get('version_full')
            eventObj.rvData['app_version'] = data.get('version')
            eventObj.rvData['protocol_version'] = data.get('protocol_version') or 'v11'
            eventObj.rvData['coolq_directory'] = data.get('path')
            eventObj.rvData['runtime_os'] = data.get('os')
        else:
            eventObj.active = False

    def send_private_msg(eventObj):
        botHash = eventObj.plugin_event.bot_info.hash
        tmp_pluginEvent = getEventRegDict(
            botHash=botHash,
            key=f'private_message/{eventObj.params["user_id"]}'
        )
        if tmp_pluginEvent is not None:
            eventObj.plugin_event = tmp_pluginEvent
        eventObj.plugin_event.send(
            send_type='private',
            target_id=getMappingIdDict(botHash, str(eventObj.params['user_id'])),
            message=build_send_message(eventObj.params, botHash)
        )
        eventObj.rvData = None

    def send_group_msg(eventObj):
        botHash = eventObj.plugin_event.bot_info.hash
        tmp_pluginEvent = getEventRegDict(
            botHash=botHash,
            key=f'group_message/{eventObj.params["group_id"]}'
        )
        if tmp_pluginEvent is not None:
            eventObj.plugin_event = tmp_pluginEvent
        eventObj.plugin_event.send(
            send_type='group',
            target_id=getMappingIdDict(botHash, str(eventObj.params['group_id'])),
            message=build_send_message(eventObj.params, botHash),
            host_id=getMappingIdDict(botHash, getHostIdDict(
                botHash=botHash,
                groupId=str(eventObj.params['group_id'])
            ))
        )
        eventObj.rvData = None

    def send_msg(eventObj):
        botHash = eventObj.plugin_event.bot_info.hash
        tmp_hostId = None
        tmp_targetId = None
        tmp_pluginEvent = None
        if eventObj.params['message_type'] == 'group':
            tmp_targetId = str(eventObj.params['group_id'])
            tmp_hostId = getHostIdDict(
                botHash=botHash,
                groupId=str(eventObj.params['group_id'])
            )
            tmp_pluginEvent = getEventRegDict(
                botHash=botHash,
                key=f'group_message/{eventObj.params["group_id"]}'
            )
        else:
            tmp_targetId = str(eventObj.params['user_id'])
            tmp_pluginEvent = getEventRegDict(
                botHash=botHash,
                key=f'private_message/{eventObj.params["user_id"]}'
            )
        if tmp_pluginEvent is not None:
            eventObj.plugin_event = tmp_pluginEvent
        eventObj.plugin_event.send(
            send_type=eventObj.params['message_type'],
            target_id=getMappingIdDict(botHash, tmp_targetId),
            message=build_send_message(eventObj.params, botHash),
            host_id=getMappingIdDict(botHash, tmp_hostId)
        )
        eventObj.rvData = None

    def delete_msg(eventObj):
        botHash = getattr(getattr(eventObj.plugin_event, 'bot_info', None), 'hash', None)
        eventObj.plugin_event.delete_msg(
            message_id=getMappingIdDict(botHash, eventObj.params['message_id'])
        )
        eventObj.rvData = None

    def send_like(eventObj):
        tmp_val = {
            'user_id': str(eventObj.params['user_id']),
            'times': 1
        }
        if 'times' in eventObj.params:
            tmp_val['times'] = eventObj.params['times']
        eventObj.plugin_event.send_like(**tmp_val)
        eventObj.rvData = None

    def set_group_kick(eventObj):
        tmp_val = {
            'group_id': str(eventObj.params['group_id']),
            'user_id': str(eventObj.params['user_id']),
            'reject_add_request': False
        }
        if 'reject_add_request' in eventObj.params:
            tmp_val['reject_add_request'] = eventObj.params['reject_add_request']
        eventObj.plugin_event.set_group_kick(**tmp_val)
        eventObj.rvData = None

    def set_group_ban(eventObj):
        tmp_val = {
            'group_id': str(eventObj.params['group_id']),
            'user_id': str(eventObj.params['user_id']),
            'duration': 30 * 60
        }
        if 'duration' in eventObj.params:
            tmp_val['duration'] = eventObj.params['duration']
        eventObj.plugin_event.set_group_ban(**tmp_val)
        eventObj.rvData = None

    def set_group_whole_ban(eventObj):
        tmp_val = {
            'group_id': str(eventObj.params['group_id']),
            'enable': as_bool(eventObj.params.get('enable', True))
        }
        eventObj.plugin_event.set_group_whole_ban(**tmp_val)
        eventObj.rvData = None

    def set_group_admin(eventObj):
        tmp_val = {
            'group_id': str(eventObj.params['group_id']),
            'user_id': str(eventObj.params['user_id']),
            'enable': True
        }
        if 'enable' in eventObj.params:
            tmp_val['enable'] = eventObj.params['enable']
        eventObj.plugin_event.set_group_admin(**tmp_val)
        eventObj.rvData = None

    def set_group_anonymous(eventObj):
        tmp_val = {
            'group_id': str(eventObj.params['group_id']),
            'enable': True
        }
        if 'enable' in eventObj.params:
            tmp_val['enable'] = eventObj.params['enable']
        eventObj.plugin_event.set_group_anonymous(**tmp_val)
        eventObj.rvData = None

    def set_group_card(eventObj):
        tmp_val = {
            'group_id': str(eventObj.params['group_id']),
            'user_id': str(eventObj.params['user_id']),
            'card': ''
        }
        if 'card' in eventObj.params:
            tmp_val['card'] = eventObj.params['card']
        eventObj.plugin_event.set_group_card(**tmp_val)
        eventObj.rvData = None

    def set_group_name(eventObj):
        tmp_val = {
            'group_id': str(eventObj.params['group_id']),
            'group_name': eventObj.params['group_name']
        }
        eventObj.plugin_event.set_group_name(**tmp_val)
        eventObj.rvData = None

    def set_group_leave(eventObj):
        tmp_val = {
            'group_id': str(eventObj.params['group_id']),
            'is_dismiss': False
        }
        if 'is_dismiss' in eventObj.params:
            tmp_val['is_dismiss'] = eventObj.params['is_dismiss']
        eventObj.plugin_event.set_group_leave(**tmp_val)
        eventObj.rvData = None

    def set_group_special_title(eventObj):
        tmp_val = {
            'group_id': str(eventObj.params['group_id']),
            'user_id': str(eventObj.params['user_id']),
            'special_title': '',
            'duration': -1
        }
        if 'special_title' in eventObj.params:
            tmp_val['special_title'] = eventObj.params['special_title']
        if 'duration' in eventObj.params:
            tmp_val['duration'] = eventObj.params['duration']
        eventObj.plugin_event.set_group_special_title(**tmp_val)
        eventObj.rvData = None

    def set_friend_add_request(eventObj):
        tmp_val = {
            'flag': str(eventObj.params['flag']),
            'approve': True,
            'remark': ''
        }
        if 'approve' in eventObj.params:
            tmp_val['approve'] = eventObj.params['approve']
        if 'remark' in eventObj.params:
            tmp_val['remark'] = eventObj.params['remark']
        eventObj.plugin_event.set_friend_add_request(**tmp_val)
        eventObj.rvData = None

    def set_group_add_request(eventObj):
        tmp_val = {
            'group_id': str(eventObj.params['group_id']),
            'sub_type': None,
            'approve': True,
            'reason': ''
        }
        if 'sub_type' in eventObj.params:
            tmp_val['sub_type'] = eventObj.params['sub_type']
        if 'type' in eventObj.params:
            tmp_val['sub_type'] = eventObj.params['type']
        if 'approve' in eventObj.params:
            tmp_val['approve'] = eventObj.params['approve']
        if 'reason' in eventObj.params:
            tmp_val['reason'] = eventObj.params['reason']
        eventObj.plugin_event.set_group_add_request(**tmp_val)
        eventObj.rvData = None


def backport_int(src):
    res = src
    try:
        res = int(res)
    except (TypeError, ValueError, OverflowError):
        pass
    return res
