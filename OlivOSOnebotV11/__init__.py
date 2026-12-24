# -*- encoding: utf-8 -*-
'''
@File      :   __init__.py
@Author    :   lunzhiPenxil仑质
@Contact   :   lunzhipenxil@gmail.com
@License   :   AGPL
@Copyright :   (C) 2020-2022, lunzhiPenxil仑质
@Desc      :   None
'''
import platform

from . import main
from . import websocketLink
from . import websocketServer
from . import httpServer
from . import httpPost
from . import eventRouter
from . import webuiAPI
if platform.system() == 'Windows':
    from . import GUI
