# -*- encoding: utf-8 -*-
'''
@File      :   main.py
@Author    :   lunzhiPenxil仑质
@Contact   :   lunzhipenxil@gmail.com
@License   :   AGPL
@Copyright :   (C) 2020-2022, lunzhiPenxil仑质
@Desc      :   None
'''

import OlivOS
import OlivOSOnebotV11

ProcObj = None
botInfoDict = {}

confDict = {}
r_confDict = {}
httpConfDict = {}
r_httpConfDict = {}

hostIdDict = {}

mappingIdDict = {}

eventRegDict = {}

selfIdDict = {}

messagePostFormat = 'string'

pluginName = 'OlivOSOnebotV11协议端'


class Event(object):
    def init(plugin_event: OlivOS.API.Event, Proc: OlivOS.pluginAPI.shallow):
        pass

    def init_after(plugin_event: OlivOS.API.Event, Proc: OlivOS.pluginAPI.shallow):
        global ProcObj
        global confDict, r_confDict
        global httpConfDict, r_httpConfDict
        global messagePostFormat
        ProcObj = Proc
        for bot_info_hash in ProcObj.Proc_data['bot_info_dict']:
            botInfoDict[bot_info_hash] = ProcObj.Proc_data['bot_info_dict'][bot_info_hash]
        confDict, r_confDict = OlivOSOnebotV11.eventRouter.initBotInfo(ProcObj.Proc_data['bot_info_dict'], None)
        httpConfDict, r_httpConfDict = OlivOSOnebotV11.eventRouter.initHttpBotInfo(
            ProcObj.Proc_data['bot_info_dict']
        )
        messagePostFormat = OlivOSOnebotV11.eventRouter.initMessageFormat()
        OlivOSOnebotV11.websocketServer.start_websocket(confDict)
        OlivOSOnebotV11.websocketLink.start_websocket(r_confDict)
        OlivOSOnebotV11.httpServer.start_http(httpConfDict)
        OlivOSOnebotV11.httpPost.start_http_post(r_httpConfDict)
        OlivOSOnebotV11.eventRouter.saveBotInfo(confDict, r_confDict, httpConfDict, r_httpConfDict)

    def save(plugin_event: OlivOS.API.Event, Proc: OlivOS.pluginAPI.shallow):
        OlivOSOnebotV11.eventRouter.saveBotInfo(confDict, r_confDict, httpConfDict, r_httpConfDict)

    def private_message(plugin_event: OlivOS.API.Event, Proc: OlivOS.pluginAPI.shallow):
        rxEvent = OlivOSOnebotV11.eventRouter.rxEvent('private_message', plugin_event, Proc)
        rxEvent.doRouter()
        pass

    def group_message(plugin_event: OlivOS.API.Event, Proc: OlivOS.pluginAPI.shallow):
        rxEvent = OlivOSOnebotV11.eventRouter.rxEvent('group_message', plugin_event, Proc)
        rxEvent.doRouter()
        pass

    def group_file_upload(plugin_event: OlivOS.API.Event, Proc: OlivOS.pluginAPI.shallow):
        OlivOSOnebotV11.eventRouter.rxEvent('group_file_upload', plugin_event, Proc).doRouter()

    def group_admin(plugin_event: OlivOS.API.Event, Proc: OlivOS.pluginAPI.shallow):
        OlivOSOnebotV11.eventRouter.rxEvent('group_admin', plugin_event, Proc).doRouter()

    def group_member_decrease(plugin_event: OlivOS.API.Event, Proc: OlivOS.pluginAPI.shallow):
        OlivOSOnebotV11.eventRouter.rxEvent('group_member_decrease', plugin_event, Proc).doRouter()

    def group_member_increase(plugin_event: OlivOS.API.Event, Proc: OlivOS.pluginAPI.shallow):
        OlivOSOnebotV11.eventRouter.rxEvent('group_member_increase', plugin_event, Proc).doRouter()

    def group_ban(plugin_event: OlivOS.API.Event, Proc: OlivOS.pluginAPI.shallow):
        OlivOSOnebotV11.eventRouter.rxEvent('group_ban', plugin_event, Proc).doRouter()

    def friend_add(plugin_event: OlivOS.API.Event, Proc: OlivOS.pluginAPI.shallow):
        OlivOSOnebotV11.eventRouter.rxEvent('friend_add', plugin_event, Proc).doRouter()

    def group_message_recall(plugin_event: OlivOS.API.Event, Proc: OlivOS.pluginAPI.shallow):
        OlivOSOnebotV11.eventRouter.rxEvent('group_message_recall', plugin_event, Proc).doRouter()

    def private_message_recall(plugin_event: OlivOS.API.Event, Proc: OlivOS.pluginAPI.shallow):
        OlivOSOnebotV11.eventRouter.rxEvent('private_message_recall', plugin_event, Proc).doRouter()

    def poke(plugin_event: OlivOS.API.Event, Proc: OlivOS.pluginAPI.shallow):
        OlivOSOnebotV11.eventRouter.rxEvent('poke', plugin_event, Proc).doRouter()

    def group_lucky_king(plugin_event: OlivOS.API.Event, Proc: OlivOS.pluginAPI.shallow):
        OlivOSOnebotV11.eventRouter.rxEvent('group_lucky_king', plugin_event, Proc).doRouter()

    def group_honor(plugin_event: OlivOS.API.Event, Proc: OlivOS.pluginAPI.shallow):
        OlivOSOnebotV11.eventRouter.rxEvent('group_honor', plugin_event, Proc).doRouter()

    def friend_add_request(plugin_event: OlivOS.API.Event, Proc: OlivOS.pluginAPI.shallow):
        OlivOSOnebotV11.eventRouter.rxEvent('friend_add_request', plugin_event, Proc).doRouter()

    def group_add_request(plugin_event: OlivOS.API.Event, Proc: OlivOS.pluginAPI.shallow):
        OlivOSOnebotV11.eventRouter.rxEvent('group_add_request', plugin_event, Proc).doRouter()

    def group_invite_request(plugin_event: OlivOS.API.Event, Proc: OlivOS.pluginAPI.shallow):
        OlivOSOnebotV11.eventRouter.rxEvent('group_invite_request', plugin_event, Proc).doRouter()

    def menu(plugin_event: OlivOS.API.Event, Proc: OlivOS.pluginAPI.shallow):
        webui_context = getattr(plugin_event.data, 'webui', None)
        if (
            isinstance(webui_context, dict)
            and getattr(plugin_event.data, 'namespace', None) == 'OlivOSOnebotV11'
        ):
            OlivOSOnebotV11.webuiAPI.handle(plugin_event, Proc)
