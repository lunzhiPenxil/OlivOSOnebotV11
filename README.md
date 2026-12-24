# OlivOSOnebotV11
OneBot V11 for OlivOS

基于[OlivOS](https://github.com/OlivOS-Team/OlivOS)的[OneBot](https://onebot.dev/)协议端，可以基于OlivOS实现**多后端**对**多账号**、**多平台**的支持。

### 鸣谢
本项目基于以下项目进行开发
- [OlivOS-Team/OlivOS](https://github.com/OlivOS-Team/OlivOS)
- [python-websockets/websockets](https://github.com/python-websockets/websockets)
- [OneBot](https://onebot.dev/)

### 项目特点
+ 采用了无扩展的实现方式，采用分端口的方式完美的实现了对于多账号的支持，可以无修改的支持现存的`OnebotV11`协议应用后端。  
+ 同时支持正向/反向 WebSocket 与正向/反向 HTTP，可按账号配置端口、监听地址与 `access_token` / `secret` 鉴权。  
+ 采用了ID映射机制，可以使CQ时代的后端完全无修改的适配诸如`QQ开放平台`这类ID并非纯数字的平台。  
+ 采用了群组映射机制，可以使CQ时代的后端完全无修改的适配诸如`KOOK`、`Discord`这类存在多层群组的平台。  
+ 提供 OlivOS WebUI 配置界面，支持连接参数与消息上报格式（CQ 码字符串 / 消息段数组）配置。  
+ 多账号，丰富的映射机制，以及完整的交叉支持，基于先进的`OlivOS`对于大量平台的适配使得本项目可以完美的支持多账号，多后端，多平台的组合。  

### 安装
从[Releases](https://github.com/lunzhiPenxil/OlivOSOnebotV11/releases)下载 `OlivOSOnebotV11.opk`，放入 OlivOS 的 `plugin/app/` 目录（或在 OlivOS 插件市场中搜索安装），然后重载插件或重启 OlivOS。

### 开始使用
在不进行任何设置的前提下即可使用本插件，未设置时将在第一次启动时为每个账号生成一个可用端口；可以通过 WebUI 或配置文件查看并修改配置。

### WebUI 配置界面

在支持插件页面的 OlivOS WebUI 中，侧栏「插件页面」的分组里会显示「OneBot V11 配置」入口。页面会列出当前已加载的账号，并集中维护四类配置：

+ 正向 WS：每个账号的监听地址（留空为 `0.0.0.0`）、监听端口（留空时在插件启动时自动分配）与 `access_token`。
+ 反向 WS：每个账号需要连接的 WebSocket 地址列表（逐条添加）、`access_token` 与重连间隔（秒）。
+ 正向 HTTP：每个账号的监听地址、监听端口（留空表示停用）与 `access_token`。
+ 反向 HTTP：每个账号的上报地址列表（逐条添加）、`secret` 与 `timeout`。
+ 通用：消息上报格式，可选字符串（CQ 码）或消息段数组（array）。

修改后点击「保存并重载」，配置会写入 `plugin/data/OlivOSOnebotV11/config.json` 并触发插件重新加载。

#### 界面预览

![WebUI 正向 WS 配置](_static/webui_forward_ws.png)

![WebUI 通用设置](_static/webui_general.png)


### 进阶使用
在`OlivOS`的`0.9.7`版本后的启动流程中你将能直接在日志中看到如下内容，其表明了每个已被加载的账号被分配到的`hash`

```powershell
[2022-03-23 23:06:50] - [INFO] - init account from [./conf/account.json] ... done
[2022-03-23 23:06:50] - [INFO] - generate [qq] account [123456789] as [3cfede0d58a99a0fe71846310e9cac47] ... done
[2022-03-23 23:06:50] - [INFO] - generate [telegram] account [456789123] as [48781dc6c1de335c504572b51420ea52] ... done
[2022-03-23 23:06:50] - [INFO] - generate [kaiheila] account [987654321] as [dea0b0e07ef3728456d4520eedc62fe7] ... done
[2022-03-23 23:06:50] - [INFO] - generate account ... all done
```

你需要创建或编辑`plugin/data/OlivOSOnebotV11/config.json`文件，其结构示例如下

```json
{
    "route": [
        {
            "hash": "3cfede0d58a99a0fe71846310e9cac47",
            "host": "127.0.0.1",
            "port": 44007,
            "access_token": "token-ws"
        },
        {
            "hash": "48781dc6c1de335c504572b51420ea52",
            "port": 44008
        },
        {
            "hash": "dea0b0e07ef3728456d4520eedc62fe7",
            "port": 44009
        }
    ],
    "r-route": [
        {
            "hash": "3cfede0d58a99a0fe71846310e9cac47",
            "path": []
        },
        {
            "hash": "48781dc6c1de335c504572b51420ea52",
            "path": [
                "ws://127.0.0.1:8080/onebot/v11/ws"
            ],
            "access_token": "token-rws",
            "reconnect_interval": 3
        },
        {
            "hash": "dea0b0e07ef3728456d4520eedc62fe7",
            "path": []
        }
    ],
    "http-route": [
        {
            "hash": "3cfede0d58a99a0fe71846310e9cac47",
            "host": "127.0.0.1",
            "port": 5700,
            "access_token": "token-a"
        },
        {
            "hash": "48781dc6c1de335c504572b51420ea52",
            "port": null
        }
    ],
    "r-http-route": [
        {
            "hash": "3cfede0d58a99a0fe71846310e9cac47",
            "path": [
                "http://127.0.0.1:8080/onebot/v11/http"
            ],
            "secret": "secret-a",
            "timeout": 5
        },
        {
            "hash": "48781dc6c1de335c504572b51420ea52",
            "path": []
        }
    ]
}
```

配置还支持顶层字段`message_format`，取值为`string`（默认，消息事件的`message`使用CQ码字符串）或`array`（使用OneBot V11消息段数组），也可以在WebUI的「通用」标签页切换。该设置同时作用于正向/反向WebSocket与HTTP上报；事件中的`raw_message`始终为CQ码字符串，动作参数中的`message`同时兼容字符串与消息段数组。

你还可以在`route`中设置正向WS服务，这表明了每个账号将会在分别对应的端口开启正向WS服务，如果设置成功，你将会看到如下日志内容

```powershell
[2022-03-23 23:06:54] - [INFO] - [OlivOSOnebotV11] - 账号 [qq|123456789] 运行于Websocket，请使用 [ws://127.0.0.1:44007] 进行连接
[2022-03-23 23:06:54] - [INFO] - [OlivOSOnebotV11] - 账号 [telegram|456789123] 运行于Websocket，请使用 [ws://127.0.0.1:44008] 进行连接
[2022-03-23 23:06:54] - [INFO] - [OlivOSOnebotV11] - 账号 [kaiheila|987654321] 运行于Websocket，请使用 [ws://127.0.0.1:44009] 进行连接
```

并且，当你的后端完成连接时，你将看到如下日志内容，这意味着你的整个配置过程已经彻底完成，并将开始正常运作

```powershell
[2022-03-23 23:07:12] - [INFO] - [OlivOSOnebotV11] - ('::ffff:X.X.X.X', YYYYY, 0, 0) - connected to [44008] for [telegram|456789123]
```

正向 WS 可在 `route` 中按账号配置以下可选项：

+ `host`：监听地址，可填写 `127.0.0.1`、`0.0.0.0`、`::1` 等，省略时监听 `0.0.0.0`。
+ `port`：监听端口，省略或为 `null` 时在插件启动时自动分配可用端口。
+ `access_token`（兼容旧字段 `token`）：设置后客户端连接需携带 `Authorization: Bearer <token>` 或 `?access_token=<token>`，未提供返回 `401`，令牌错误返回 `403`；鉴权在 WebSocket 握手阶段完成。

正向 WS 按 OneBot V11 规范提供 `/`（同时提供 API 与事件）、`/api`（仅 API 调用）、`/event`（仅事件推送）三个路径（允许末尾带 `/`），其他路径会被拒绝。`/event` 与 `/` 连接建立后会先收到 `meta_event_type=lifecycle, sub_type=connect` 的生命周期事件；心跳元事件包含 `status: {"online": true, "good": true}` 与 `interval`。

此外，你还可以在`r-route`中设置反向WS服务，`OlivOSOnebotV11`将会主动连接至你设置的地址，如果连接成功，你将会看到如下日志内容

```powershell
[2022-03-23 23:07:12] - [INFO] - [OlivOSOnebotV11] - ws://127.0.0.1:8080/onebot/v11/ws - connected for [48781dc6c1de335c504572b51420ea52]
```

反向 WS 每个账号可以配置多个 `path` 地址。连接时请求头会包含 `X-Self-ID` 与 `X-Client-Role: Universal`；配置 `access_token`（兼容 `token`）时会同时携带 `Authorization: Bearer <token>`。`reconnect_interval` 控制断线重连间隔（秒，默认 `2`）。连接建立后插件会向对端发送生命周期 `connect` 事件。

### 正向HTTP

在`http-route`中为账号设置端口即可开启正向HTTP API。每个账号使用独立端口，`port`为`null`时表示关闭该账号的HTTP服务。正向HTTP与正向WS使用两套独立端口，可以同时开启。`host`为可选监听地址，省略时监听`0.0.0.0`。

也可以通过 WebUI 的「OneBot V11 配置」维护监听地址、端口与`access_token`。

```json
{
    "http-route": [
        {
            "hash": "3cfede0d58a99a0fe71846310e9cac47",
            "host": "127.0.0.1",
            "port": 5700,
            "access_token": "token-a"
        }
    ]
}
```

OneBot V11 动作位于URL路径中，支持`GET`和`POST`。`GET`参数放在查询字符串中；`POST`支持`application/json`与`application/x-www-form-urlencoded`。例如：

```text
GET  http://127.0.0.1:5700/get_login_info
POST http://127.0.0.1:5700/send_private_msg
     {"user_id": 123456789, "message": "hello"}
```

配置`access_token`后，可以使用请求头或查询参数鉴权：

```text
Authorization: Bearer token-a
http://127.0.0.1:5700/get_login_info?access_token=token-a
```

HTTP状态码含义如下：成功执行动作为`200`；请求体不是合法JSON或表单为`400`；缺少令牌为`401`；令牌错误为`403`；动作不存在为`404`；`POST`的`Content-Type`不受支持为`406`；内部异常为`500`。动作执行失败仍返回`200`，响应中`status`为`failed`并带有OneBot风格`retcode`（如参数缺失为`1400`、执行失败为`1500`）与`data`字段（无数据时为`null`）。

### 反向HTTP

在`r-http-route`中为账号设置上报地址后，插件会以HTTP POST主动推送OneBot事件。一个账号可以配置多个地址；`secret`用于计算`X-Signature`，`timeout`为单次请求超时秒数。响应体可以是JSON对象，用于执行快速操作。

也可以通过 WebUI 的「OneBot V11 配置」维护上报地址、`secret`与`timeout`。

```json
{
    "r-http-route": [
        {
            "hash": "3cfede0d58a99a0fe71846310e9cac47",
            "path": [
                "http://127.0.0.1:8080/onebot/v11/http"
            ],
            "secret": "secret-a",
            "timeout": 5
        }
    ]
}
```

上报请求使用`Content-Type: application/json; charset=utf-8`和`X-Self-ID`头部；配置`secret`时还会发送`X-Signature: sha1=<HMAC-SHA1>`。快速操作响应示例：

```json
{
    "reply": "收到",
    "auto_escape": false,
    "at_sender": true,
    "delete": false,
    "kick": false,
    "ban": false,
    "ban_duration": 60
}
```

其中`reply`支持CQ字符串或消息段数组，`auto_escape`表示将回复作为纯文本发送，`at_sender`表示在回复前@发送者；`delete`、`kick`、`ban`仅对消息事件有效，`ban_duration`单位为秒。请求事件（加好友、加群、邀请入群）的快速操作支持`approve`与`remark`（好友请求）或`reason`（群请求/邀请）。正向WS、反向WS、正向HTTP和反向HTTP互不排斥，可以按账号同时启用。

### 事件与动作

事件上报支持以下类型：

+ 消息事件：私聊消息、群消息；
+ 通知事件：群文件上传、群管理员变动、群成员增加/减少、群禁言/解除禁言、好友添加、群消息撤回、好友消息撤回、戳一戳、群红包运气王、群成员荣誉变更；
+ 请求事件：加好友请求、加群请求、邀请入群；
+ 元事件：生命周期与心跳。

WS/HTTP 调用支持常见 OneBot V11 动作（发送私聊/群/通用消息、撤回消息、获取消息与登录信息、好友/群/成员查询、点赞、群管理、请求处理、运行状态与版本信息等）。`send_private_msg`、`send_group_msg`、`send_msg`支持`auto_escape`；WS 与 HTTP 响应统一包含`status`、`retcode`、`data`（无数据时为`null`）以及请求中携带的`echo`；未知动作返回`retcode=1404`，参数缺失或类型错误返回`retcode=1400`，执行失败返回`retcode=1500`。

消息事件的 `sub_type` 按 OneBot V11 规范进行归一化：群消息为 `normal`、`anonymous` 或 `notice`（其他平台值回退为 `normal`），私聊消息为 `friend`、`group` 或 `other`（其他值回退为 `friend`）。

### ID 映射

对于 QQ 频道等使用非纯数字 ID 的平台，插件会通过确定性规则将原始 ID 映射为数字 ID 后再上报；事件中的 `user_id`、`group_id`、`message_id`、`sender` 等字段与动作参数会双向转换。

消息内容中的 `at`、`reply`、`forward`、`node`、`poke`、`contact` 等消息段以及 CQ 码中的 ID 也会经过同一映射，下游调用动作时自动还原为平台原始 ID；`get_msg` 返回的消息内容与 `delete_msg` / `get_msg` 的 `message_id` 同样同步转换。机器人自身的平台 openid 会统一映射为事件中的 `self_id`，@ 本机时与 `self_id` 保持一致，下游 @ 本机时再还原为平台 openid。

### 安全提示

正向HTTP与正向WS默认监听`0.0.0.0`，但都可以在 WebUI 或配置文件中通过`host`改为`127.0.0.1`等地址。如果将端口暴露到本机之外，请务必设置`access_token`；反向HTTP设置了`secret`时，接收端应校验`X-Signature`，避免伪造事件；反向WS配置`access_token`时插件会在握手请求中携带`Authorization: Bearer`。WebUI 可维护上述所有地址、端口、令牌、密钥与超时配置，也可以直接编辑配置文件。

访问令牌和密钥留空表示不启用对应校验，反向HTTP的`timeout`留空时使用默认5秒，反向WS的`reconnect_interval`留空时使用默认2秒。

### 需要注意

本插件虽然可以基于[OlivOS](https://github.com/OlivOS-Team/OlivOS)实现后端服务的跨平台，但是仍然需要后端服务本身给予足够的业务逻辑支持。

### 许可证

本项目基于 AGPLv3 许可证开源，详见 [LICENSE](LICENSE)。
