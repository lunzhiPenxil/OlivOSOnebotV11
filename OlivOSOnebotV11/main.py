# -*- encoding: utf-8 -*-
'''
@File      :   main.py
@Author    :   lunzhiPenxil仑质
@Contact   :   lunzhipenxil@gmail.com
@License   :   AGPL
@Copyright :   (C) 2020-2022, lunzhiPenxil仑质
@Desc      :   None
'''

import platform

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

pluginName = 'OlivOSOnebotV11协议端'


class Event(object):
    def init(plugin_event: OlivOS.API.Event, Proc: OlivOS.pluginAPI.shallow):
        pass

    def init_after(plugin_event: OlivOS.API.Event, Proc: OlivOS.pluginAPI.shallow):
        global ProcObj
        global confDict, r_confDict
        global httpConfDict, r_httpConfDict
        ProcObj = Proc
        for bot_info_hash in ProcObj.Proc_data['bot_info_dict']:
            botInfoDict[bot_info_hash] = ProcObj.Proc_data['bot_info_dict'][bot_info_hash]
        confDict, r_confDict = OlivOSOnebotV11.eventRouter.initBotInfo(ProcObj.Proc_data['bot_info_dict'], None)
        httpConfDict, r_httpConfDict = OlivOSOnebotV11.eventRouter.initHttpBotInfo(
            ProcObj.Proc_data['bot_info_dict']
        )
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

    def menu(plugin_event: OlivOS.API.Event, Proc: OlivOS.pluginAPI.shallow):
        webui_context = getattr(plugin_event.data, 'webui', None)
        if (
            isinstance(webui_context, dict)
            and getattr(plugin_event.data, 'namespace', None) == 'OlivOSOnebotV11'
        ):
            OlivOSOnebotV11.webuiAPI.handle(plugin_event, Proc)
            return
        if (platform.system() == 'Windows'):
            if plugin_event.data.namespace == 'OlivOSOnebotV11':
                if plugin_event.data.event == 'OlivOSOnebotV11_001':
                    if True or not OlivOSOnebotV11.GUI.flag_open:
                        OlivOSOnebotV11.GUI.flag_open = True
                        OlivOSOnebotV11.GUI.ConfigUI(
                            Model_name='shallow_menu_plugin_manage',
                            logger_proc=Proc.Proc_info.logger_proc.log
                        ).start()
                if plugin_event.data.event == 'OlivOSOnebotV11_002':
                    if True or not OlivOSOnebotV11.GUI.flag_open:
                        OlivOSOnebotV11.GUI.flag_open = True
                        OlivOSOnebotV11.GUI.ConfigRUI(
                            Model_name='shallow_menu_plugin_manage',
                            logger_proc=Proc.Proc_info.logger_proc.log
                        ).start()
                if plugin_event.data.event == 'OlivOSOnebotV11_003':
                    if True or not OlivOSOnebotV11.GUI.flag_open:
                        OlivOSOnebotV11.GUI.flag_open = True
                        OlivOSOnebotV11.GUI.ConfigHTTPUI(
                            Model_name='shallow_menu_plugin_manage',
                            logger_proc=Proc.Proc_info.logger_proc.log
                        ).start()
                if plugin_event.data.event == 'OlivOSOnebotV11_004':
                    if True or not OlivOSOnebotV11.GUI.flag_open:
                        OlivOSOnebotV11.GUI.flag_open = True
                        OlivOSOnebotV11.GUI.ConfigRHTTPUI(
                            Model_name='shallow_menu_plugin_manage',
                            logger_proc=Proc.Proc_info.logger_proc.log
                        ).start()
