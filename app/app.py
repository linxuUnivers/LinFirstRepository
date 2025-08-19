import logging
import json
import os
import time
import uuid
import sys
from typing import Dict

import uvicorn
# from dotenv import load_dotenv
# load_dotenv()

# from flask import Flask, request, abort
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, Query
from fastapi.middleware.cors import CORSMiddleware
from multi_agent.storage.mysql_message_storage import MySqlMessageStorage
from multi_agent.storage.mysql_task_state_manager_storage import MySqlTaskStateManagerStorage
from multi_agent.storage.system_prompt_info_storage import SystemPromptInfoStorage
from multi_agent.storage.task_state_manager_storage import MessageCallStateInfo, CallStatus
from multi_agent.types.types import SendMessageInput, SendMessageResult, ConversationMessage, ParticipantRole
from multi_agent.utils.agent_call_client import AgentCallClient
from multi_agent.utils.logger_util import get_logger
from requests import Timeout

from supervisor_agent import supervisor_agent

# 确保可以导入src包
current_dir = os.path.dirname(os.path.abspath(__file__))
src_dir = os.path.dirname(os.path.dirname(os.path.dirname(current_dir)))
if src_dir not in sys.path:
    sys.path.insert(0, src_dir)

# 获取日志记录器
logger = get_logger(__name__)

# 创建FastAPI应用实例
app = FastAPI(title="综合智能体API", description="一个专注于风机检修助手问题处理功能的API服务")

# 添加CORS中间件
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 允许所有来源，生产环境中应该设置为具体的域名
    allow_credentials=True,
    allow_methods=["*"],  # 允许所有HTTP方法
    allow_headers=["*"],  # 允许所有头信息
)

# WebSocket连接管理
class ConnectionManager:
    def __init__(self):
        self.active_connections: Dict[str, WebSocket] = {}

    async def connect(self, websocket: WebSocket, user_id: str, session_id: str):
        await websocket.accept()
        self.active_connections[session_id] = websocket
        logger.info(f"[ConnectionManager.connect] 用户 {user_id}, session id is  {session_id} 已建立WebSocket连接")

        # 在SupervisorAgent中注册连接
        supervisor_agent.register_websocket(session_id, websocket)

    def disconnect(self, user_id: str, session_id: str):
        if session_id in self.active_connections:
            del self.active_connections[session_id]
            logger.info(
                f"[ConnectionManager.disconnect] 用户 {user_id}, session id is  {session_id} 的WebSocket连接已断开")

            # 在SupervisorAgent中注销连接
            supervisor_agent.unregister_websocket(session_id)

    async def send_message(self, user_id: str, session_id: str, message: str):
        if session_id in self.active_connections:
            await self.active_connections[session_id].send_text(message)
            logger.info(f"[ConnectionManager.send_message] 已向用户 {user_id}, session id is  {session_id} 发送消息")

    async def broadcast(self, message: str):
        for connection in self.active_connections.values():
            await connection.send_text(message)
        logger.info(f"[ConnectionManager.broadcast] 已向 {len(self.active_connections)} 个连接广播消息")


# 创建连接管理器实例
manager = ConnectionManager()

# 创建存储实例
message_storage = MySqlMessageStorage()
call_state_storage = MySqlTaskStateManagerStorage()
system_prompt_info_storage = SystemPromptInfoStorage()

@app.websocket("/ws/{user_id}")
async def websocket_chat(websocket: WebSocket, user_id: str, session_id: str = Query(None)):
    """WebSocket连接处理"""
    if not session_id:
        # 如果没有提供session_id，返回错误
        await websocket.close(code=4000, reason="Missing session_id")
        return

    logger.info(f"用户 {user_id} 建立WebSocket连接，session_id: {session_id}")

    # 使用session_id而不是user_id来管理连接
    await manager.connect(websocket, user_id, session_id)

    try:
        while True:
            # 接收消息
            data = await websocket.receive_text()
            logger.info(f"[websocket_chat] 接收到用户 {user_id} 的消息")

            try:
                request_id = str(uuid.uuid4())
                # 解析消息
                message_data = json.loads(data)
                logger.info(f"session_id is {session_id}, request_id is {request_id}")

                # 创建消息输入对象
                message_input = SendMessageInput(
                    user_id=user_id,
                    session_id=session_id,
                    request_id=request_id,
                    parent_request_id="",
                    question=message_data.get("question", ""),
                    image_data=message_data.get("image_data") if message_data.get("image_data") else None,
                    image_name=message_data.get("image_name") if message_data.get("image_name") else None
                )

                # 处理消息
                logger.info(f"[websocket_chat] 处理用户 {user_id} 的请求: {message_input.question[:100]}")

                # 直接调用异步处理函数，不要创建新的事件循环
                await process_websocket_request(message_input, websocket)

            except json.JSONDecodeError:
                # 消息格式错误
                error_response = {
                    "status": False,
                    "message": "消息格式错误，请发送有效的JSON数据"
                }
                await websocket.send_text(json.dumps(error_response))
                logger.error(f"[websocket_endpoint] 用户 {user_id} 发送的消息格式错误")

            except Exception as e:
                # 其他错误
                error_response = {
                    "status": False,
                    "message": f"处理请求时出错: {str(e)}"
                }
                await websocket.send_text(json.dumps(error_response))
                logger.error(f"[websocket_endpoint] 处理用户 {user_id} 的请求时出错: {str(e)}")

    except WebSocketDisconnect:
        # 连接断开
        manager.disconnect(user_id, session_id)
        logger.info(f"[websocket_endpoint] 用户 {user_id}, session id is  {session_id} 的WebSocket连接已断开")

    except Exception as e:
        # 其他异常
        logger.error(f"[websocket_endpoint] WebSocket连接处理过程中出错: {str(e)}")
        manager.disconnect(user_id, session_id)


async def process_websocket_request(request: SendMessageInput, websocket: WebSocket):
    """处理通过WebSocket收到的请求"""
    try:
        # 检查是否有图片数据
        if request.image_data and request.image_name:
            logger.info(f"[process_websocket_request] 检测到图片数据，准备处理图片请求")
            result = await process_image_request(request)
        else:
            logger.info(f"[process_websocket_request] 无图片数据，准备处理文本请求")
            # 调用智能体处理请求

            result_message = supervisor_agent.process_request(
                user_id=request.user_id,
                session_id=request.session_id,
                request_id=request.request_id,
                parent_request_id=request.parent_request_id,
                question=request.question
            )

            # 转换为SendMessageResult格式
            result = SendMessageResult(
                user_id=request.user_id,
                agent_name="综合智能体",
                question=request.question,
                response=result_message.content,
                status=True
            )

        # 发送响应
        await websocket.send_text(result.model_dump_json())
        logger.info(f"[process_websocket_request] 已发送响应给用户 {request.user_id}")

    except Exception as e:
        print(e)
        logger.error(f"[process_websocket_request] 处理WebSocket请求时出错: {str(e)}")
        error_result = SendMessageResult(
            user_id=request.user_id,
            agent_name="综合智能体",
            question=request.question if request else "",
            response=f"处理请求时出错: {str(e)}",
            status=False
        )
        await websocket.send_text(json.dumps(error_result.model_dump()))


async def process_image_request(request: SendMessageInput) -> SendMessageResult:
    """处理包含图片的请求，转发给数据资产智能体"""
    logger.info(
        f"[process_image_request] 开始处理图片请求 - 用户ID: {request.user_id} - 图片名称: {request.image_name}")

    try:
        # 检查图片大小
        if request.image_data:
            image_size_kb = len(request.image_data) * 3 // 4 / 1024  # 估算Base64编码后的图片大小
            logger.info(f"[process_image_request] 图片大小约为: {image_size_kb:.2f}KB")

        logger.info(f"[process_image_request] 准备调用数据资产智能体API")

        # 获取数据资产智能体配置
        agent_config = supervisor_agent.get_used_agent_configs().get("数据资产智能体")
        if not agent_config:
            logger.error(f"[process_image_request] 找不到数据资产智能体的配置")
            return SendMessageResult(
                user_id=request.user_id,
                agent_name="数据资产智能体",
                question=request.question,
                response="找不到数据资产智能体的配置",
                status=False
            )

        try:
            # 直接调用 call_agent 方法
            result = await AgentCallClient.call_agent(
                {"数据资产智能体": agent_config},
                request
            )
            new_messages_to_store = []
            new_messages_to_store.append(ConversationMessage(ParticipantRole.USER, request.question))

            import uuid
            unique_id = uuid.uuid4()
            # 将UUID转换为字符串并移除 '-'
            uuid_str = str(unique_id).replace('-', '')
            # 截取前16个字符（根据需要调整长度）
            truncated_uuid = uuid_str[:16]
            # 组合成所需的格式
            tool_call_id = f"call_{truncated_uuid}"
            tool_calls = []
            tool_call = {'name': 'send_message', 'args': {'question': request.question, 'recipient': '数据资产智能体'},
                         'id': tool_call_id, 'type': 'tool_call'}
            tool_calls.append(tool_call)

            new_messages_to_store.append(ConversationMessage(ParticipantRole.ASSISTANT, "", tool_calls))
            new_messages_to_store.append(
                ConversationMessage(ParticipantRole.TOOL, str(result.response), None, tool_call_id))
            new_messages_to_store.append(ConversationMessage(ParticipantRole.ASSISTANT, result.response))

            if supervisor_agent.save_messages:
                supervisor_agent.storage.save_messages(request.user_id, supervisor_agent.name, new_messages_to_store,
                                                       request.session_id, request.request_id,
                                                       request.parent_request_id)
                state_info = MessageCallStateInfo(
                    user_id=request.user_id,
                    session_id=request.session_id,
                    request_id=request.request_id,
                    question=request.question,
                    agent_name="数据资产智能体",
                    call_id=tool_call_id,
                    timestamp=time.time_ns(),
                    status=CallStatus.FINISHED,
                    sub_question=request.question,
                    answer=result.response
                )
                call_state_storage.save_message_call_states([state_info])

            logger.info(f"[process_image_request] 数据资产智能体API调用完成")
            return result

        except ConnectionError as ce:
            logger.error(f"[process_image_request] 连接数据资产智能体失败: {str(ce)}")
            return SendMessageResult(
                user_id=request.user_id,
                agent_name="数据资产智能体",
                question=request.question,
                response="无法连接到数据资产智能体服务，请确认服务是否正在运行",
                status=False
            )
        except Timeout as te:
            logger.error(f"[process_image_request] 请求数据资产智能体超时: {str(te)}")
            return SendMessageResult(
                user_id=request.user_id,
                agent_name="数据资产智能体",
                question=request.question,
                response="请求数据资产智能体服务超时，服务可能暂时不可用",
                status=False
            )

    except Exception as e:
        logger.error(f"[process_image_request] 处理图片请求时出错: {str(e)}")

        # 提供友好的错误消息
        error_message = "处理图片请求时出错"
        if "内存不足" in str(e) or "memory" in str(e).lower():
            error_message = "处理图片时内存不足，请尝试使用较小的图片"
        elif "格式" in str(e) or "format" in str(e).lower():
            error_message = "图片格式不支持，请使用常见图片格式（如JPG、PNG）"

        return SendMessageResult(
            user_id=request.user_id,
            agent_name="数据资产智能体",
            question=request.question,
            response=f"{error_message}",
            status=False
        )

@app.get("/")
async def root():
    """服务根路径，返回简单的服务信息"""
    return {
        "service": "综合智能体",
        "description": "一个综合智能体，可以进行风机故障检修问题的知识问答",
        "version": "1.0.0"
    }


# context_path = os.getenv('SERVER_CONTEXT_PATH')
# if context_path is None:
#     context_path = '/'

@app.get("/health")
def health():
    # root url config
    # context_path = os.getenv('SERVER_CONTEXT_PATH')
    # if context_path is None:
    #     context_path = '/'
    # logging.getLogger().info(f"content path is {context_path}")
    return {'msg':'hello im healthy'}

@app.get(os.getenv('SERVER_CONTEXT_PATH') if os.getenv('SERVER_CONTEXT_PATH') else '/' + "service_config")
def service_config():
    return os.getenv("THUNDER_SERVICE_CONFIG_DATA")

# def check_query_arg(v, allow_empty):
#     if not isinstance(v, str):
#         abort(400, 'query param should be str')
#     if not allow_empty and v.strip(' ') == '':
#         abort(400, 'query param should not be empty')

# @app.errorhandler(Exception)
# def handle_other_exception(error: Exception):
#     logging.getLogger().exception(error)
#     headers = {'Content-Type': 'application/json'}
#     content = json.dumps({'code': 500, 'msg': str(error)})
#     return make_response(content, 200, headers)
#
# @app.errorhandler(400)
# def bad_request_error(error):
#     logging.getLogger().error(error)
#     headers = {'Content-Type': 'application/json'}
#     content = json.dumps({'code': 400, 'msg': error.description})
#     return make_response(content, 200, headers)

# @app.route(context_path + "service_config")
# def service_config():
#     return os.getenv('THUNDER_SERVICE_CONFIG_DATA')

# def pre_shutdown(signum, frame):
#     logging.info("Service will shutdown, catched os signal: %d", signum)

#     # 做退出前的清理工作

#     logging.info("Service did shutdown, catched os signal: %d", signum)

#     return signum

# 修改启动服务的函数，删除引用 CustomFormatter 的配置
def start_server(host="0.0.0.0", port=8080):
    """启动FastAPI服务器"""
    # 配置 Uvicorn 日志
    log_config = {
        "version": 1,
        "disable_existing_loggers": False,
        "formatters": {
            "default": {
                "fmt": "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
                "datefmt": "%Y-%m-%d %H:%M:%S",
            },
        },
        "handlers": {
            "default": {
                "formatter": "default",
                "class": "logging.StreamHandler",
                "stream": "ext://sys.stderr",
            },
        },
        "loggers": {
            "uvicorn.access": {
                "handlers": ["default"],
                "level": "WARNING",  # 将访问日志级别设置为 WARNING，这样不会记录正常的请求
            },
        },
    }
    uvicorn.run(app, host=host, port=port, log_config=log_config)

@app.post("/chat", response_model=SendMessageResult)
def chat(request:SendMessageInput):
    logger.info(f"[multiplication_agent_server.chat] 接收请求 - 用户ID: {request.user_id} - 问题: {request.question}")

    try:
        response = supervisor_agent.process_request(user_id=request.user_id, session_id=request.session_id,
                                                request_id=request.request_id,
                                                parent_request_id=request.parent_request_id,
                                                question=request.question)
        logger.info(f"[multiplication_agent_server.chat] 处理完成 - 响应: {response.content}")
        return SendMessageResult(
            user_id=request.user_id,
            session_id=request.session_id,
            call_id=request.call_id,
            agent_name="综合智能体",
            question=request.question,
            response=response.content,
            status=True
        )
    except Exception as e:
        logger.error(f"[multiplication_agent_server.chat] 处理请求出错: {str(e)}")
        return {
            "response": f"处理请求时出错: {str(e)}",
            "status": False
        }

if __name__ == "__main__":  
    # Register handler
    # signal.signal(signal.SIGTERM, pre_shutdown)
    # signal.signal(signal.SIGINT, pre_shutdown)
    # signal.signal(signal.SIGQUIT, pre_shutdown)
    # print(f'app path: {os.getcwd()}')
    # print(f'{os.listdir(os.getcwd())}')
    # logger.info("[main] 启动SupervisorAgent服务...")
    # start_server()
    uvicorn.run(app, host="0.0.0.0", port=8080)
