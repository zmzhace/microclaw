"""企业微信渠道适配器（合并Bot和App功能，支持流式响应）"""

import asyncio
import base64
import hashlib
import json
import struct
import time
import uuid
from collections import defaultdict
from typing import Optional
from xml.etree import ElementTree as ET

import aiohttp
from aiohttp import web
from cryptography.hazmat.backends import default_backend
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from loguru import logger

from src.channels.base import BaseChannel, Message
from src.core.executor import Executor, Request

# 常量
BLOCK_SIZE = 32
WECOM_API_BASE = "https://qyapi.weixin.qq.com"


class WeComCrypto:
    """企业微信加密解密工具"""

    def __init__(self, token: str, aes_key: str, corp_id: str):
        self.token = token
        self.aes_key = base64.b64decode(aes_key + "=")
        self.corp_id = corp_id
        self.iv = self.aes_key[:16]

    def get_signature(self, timestamp: str, nonce: str, data: str) -> str:
        """计算签名"""
        params = sorted([self.token, timestamp, nonce, data])
        sha1 = hashlib.sha1()
        sha1.update("".join(params).encode("utf-8"))
        return sha1.hexdigest()

    def decrypt(self, encrypted_data: str, verify_id: str = "") -> Optional[str]:
        """AES 解密企微数据"""
        try:
            cipher = Cipher(
                algorithms.AES(self.aes_key),
                modes.CBC(self.iv),
                backend=default_backend(),
            )
            decryptor = cipher.decryptor()
            plaintext = decryptor.update(base64.b64decode(encrypted_data)) + decryptor.finalize()

            # 去除 PKCS7 Padding
            pad = plaintext[-1]
            if pad < 1 or pad > BLOCK_SIZE:
                pad = 0
            plaintext = plaintext[:-pad] if pad > 0 else plaintext

            # 企微协议：random(16B) + msg_len(4B) + msg + receiveid
            content = plaintext[16:]
            msg_len = struct.unpack(">I", content[:4])[0]
            msg = content[4 : 4 + msg_len].decode("utf-8")

            # 验证 receiveid（如果提供）
            if verify_id:
                receive_id = content[4 + msg_len :].decode("utf-8")
                if receive_id != verify_id:
                    raise Exception(f"ReceiveID mismatch: expected {verify_id}, got {receive_id}")

            return msg
        except Exception as e:
            logger.error(f"Decryption error: {e}")
            return None

    def encrypt(self, msg: str, receive_id: str) -> str:
        """AES 加密消息"""
        # 构造消息体：random(16) + msg_len(4) + msg + receiveID
        random_bytes = bytes([int(time.time() * 1000000) % 256 for _ in range(16)])
        msg_bytes = msg.encode("utf-8")
        msg_len = struct.pack(">I", len(msg_bytes))
        receive_id_bytes = receive_id.encode("utf-8")

        # PKCS7 padding
        plaintext = random_bytes + msg_len + msg_bytes + receive_id_bytes
        padding = BLOCK_SIZE - len(plaintext) % BLOCK_SIZE
        plaintext += bytes([padding] * padding)

        # AES encrypt
        cipher = Cipher(
            algorithms.AES(self.aes_key),
            modes.CBC(self.iv),
            backend=default_backend(),
        )
        encryptor = cipher.encryptor()
        ciphertext = encryptor.update(plaintext) + encryptor.finalize()

        return base64.b64encode(ciphertext).decode("utf-8")


class WeComChannel(BaseChannel):
    """企业微信渠道（支持Bot和App两种模式，支持流式响应）"""

    def __init__(self, config: dict, executor: Executor):
        super().__init__("wecom", config, executor)

        # Bot配置（智能机器人，18790端口）
        self.token = config.get("token")
        self.encoding_aes_key = config.get("encoding_aes_key")
        self.webhook_url = config.get("webhook_url")
        self.bot_host = config.get("webhook_host", "0.0.0.0")
        self.bot_port = config.get("webhook_port", 18790)
        self.bot_path = config.get("webhook_path", "/webhook/wecom")

        # App配置（自建应用，18792端口）
        self.corp_id = config.get("corp_id")
        self.corp_secret = config.get("corp_secret")
        self.agent_id = config.get("agent_id")
        self.app_token = config.get("app_token")  # App的token
        self.app_encoding_aes_key = config.get("app_encoding_aes_key")  # App的aes_key
        self.app_host = config.get("app_webhook_host", "0.0.0.0")
        self.app_port = config.get("app_webhook_port", 18792)
        self.app_path = config.get("app_webhook_path", "/webhook/wecom-app")

        # 加密工具
        self.bot_crypto = None
        if self.token and self.encoding_aes_key:
            # Bot使用空字符串作为receiveid
            self.bot_crypto = WeComCrypto(self.token, self.encoding_aes_key, "")

        self.app_crypto = None
        if self.app_token and self.app_encoding_aes_key and self.corp_id:
            # App使用corp_id作为receiveid
            self.app_crypto = WeComCrypto(self.app_token, self.app_encoding_aes_key, self.corp_id)

        # 服务器
        self.app: Optional[web.Application] = None
        self.runner: Optional[web.AppRunner] = None

        # App access_token管理
        self.access_token: Optional[str] = None
        self.token_expires_at: float = 0

        # 流式会话存储：stream_id -> {"content": str, "finish": bool, ...}
        self.stream_store = defaultdict(dict)

        # 消息去重
        self.processed_msgs = set()

    async def start(self) -> None:
        """启动企业微信服务器"""
        logger.info("=" * 60)
        logger.info("Initializing WeChat Work Channel...")
        
        # 刷新 access_token（如果配置了App）
        if self.corp_id and self.corp_secret:
            logger.info("WeChat Work App mode enabled")
            logger.info(f"  Corp ID: {self.corp_id}")
            logger.info(f"  Agent ID: {self.agent_id}")
            await self._refresh_access_token()
            asyncio.create_task(self._token_refresh_loop())
        
        # 启动 webhook 服务器
        self.app = web.Application()

        # Bot路由（18790）
        if self.bot_crypto:
            self.app.router.add_get(self.bot_path, self.handle_bot_verify)
            self.app.router.add_post(self.bot_path, self.handle_bot_message)
            logger.info("WeChat Work Bot mode enabled (with streaming support)")
            logger.info(f"  Token: {self.token[:10]}...")
            logger.info(f"  Webhook: http://{self.bot_host}:{self.bot_port}{self.bot_path}")

        # App路由（18792）
        if self.app_crypto:
            self.app.router.add_get(self.app_path, self.handle_app_verify)
            self.app.router.add_post(self.app_path, self.handle_app_message)
            logger.info("WeChat Work App mode enabled (proactive messaging)")
            logger.info(f"  Token: {self.app_token[:10]}...")
            logger.info(f"  Webhook: http://{self.app_host}:{self.app_port}{self.app_path}")

        self.runner = web.AppRunner(self.app)
        await self.runner.setup()

        # 启动两个端口
        if self.bot_crypto:
            bot_site = web.TCPSite(self.runner, self.bot_host, self.bot_port)
            await bot_site.start()
            logger.info(f"✓ Bot server listening on {self.bot_host}:{self.bot_port}")

        if self.app_crypto:
            app_site = web.TCPSite(self.runner, self.app_host, self.app_port)
            await app_site.start()
            logger.info(f"✓ App server listening on {self.app_host}:{self.app_port}")

        logger.info("=" * 60)
        logger.info("WeChat Work Channel is ready!")
        logger.info("=" * 60)
        
        # 保持运行
        try:
            await asyncio.Event().wait()
        except asyncio.CancelledError:
            pass

    async def stop(self) -> None:
        """停止企业微信服务器"""
        if self.runner:
            await self.runner.cleanup()

    # ==================== Bot相关方法 ====================

    async def handle_bot_verify(self, request: web.Request) -> web.Response:
        """处理Bot验证请求（GET）"""
        msg_signature = request.query.get("msg_signature", "")
        timestamp = request.query.get("timestamp", "")
        nonce = request.query.get("nonce", "")
        echostr = request.query.get("echostr", "")

        if not self.bot_crypto:
            return web.Response(text="Bot not configured", status=500)

        # 验证签名
        sig = self.bot_crypto.get_signature(timestamp, nonce, echostr)
        if sig != msg_signature:
            logger.warning("Bot signature verification failed")
            return web.Response(text="Invalid signature", status=403)

        # 解密 echostr（Bot使用空字符串验证）
        decrypted_msg = self.bot_crypto.decrypt(echostr, verify_id="")
        if decrypted_msg is None:
            return web.Response(text="Failed to decrypt echostr", status=400)

        logger.info("WeChat Work Bot verification successful")
        return web.Response(text=decrypted_msg.strip())

    async def handle_bot_message(self, request: web.Request) -> web.Response:
        """处理Bot消息请求（POST）- 支持流式响应"""
        try:
            msg_signature = request.query.get("msg_signature", "")
            timestamp = request.query.get("timestamp", "")
            nonce = request.query.get("nonce", "")

            body = await request.read()
            logger.debug(f"Received Bot message body: {body[:200]}")

            # 解析JSON（智能机器人格式）
            data = json.loads(body)
            encrypt_msg = data.get("encrypt")

            if not encrypt_msg or not self.bot_crypto:
                return web.json_response({"errcode": 400, "errmsg": "Invalid request"})

            # 解密消息内容
            decrypted_json_str = self.bot_crypto.decrypt(encrypt_msg, verify_id="")
            if not decrypted_json_str:
                return web.json_response({"errcode": 403, "errmsg": "Decrypt failed"})

            msg_data = json.loads(decrypted_json_str)
            msgtype = msg_data.get("msgtype")

            # 处理文本消息（用户发起对话）
            if msgtype == "text":
                user_text = msg_data["text"]["content"]
                from_user = msg_data.get("from", {}).get("userid", "unknown")
                chat_id = msg_data.get("chatid", from_user)  # 群聊用chatid，私聊用userid
                aibot_id = msg_data.get("aibotid", "")
                msg_id = msg_data.get("msgid", "")

                logger.info("─" * 60)
                logger.info(f"[WeChat Bot] New message from user: {from_user}")
                logger.info(f"[WeChat Bot] Chat ID: {chat_id}")
                logger.info(f"[WeChat Bot] Content: {user_text[:100]}{'...' if len(user_text) > 100 else ''}")

                # 消息去重
                if msg_id in self.processed_msgs:
                    logger.debug(f"[WeChat Bot] Skipping duplicate message: {msg_id}")
                    return web.json_response({"status": "duplicate"})
                self.processed_msgs.add(msg_id)

                # 创建流式 ID
                stream_id = str(uuid.uuid4())
                self.stream_store[stream_id] = {
                    "content": "**正在思考中...**\n\n请稍候",
                    "finish": False,
                    "chat_id": chat_id,
                    "aibot_id": aibot_id,
                    "updated_at": time.time(),
                }

                logger.info(f"[WeChat Bot] Created stream: {stream_id}")
                logger.info(f"[WeChat Bot] Starting AI processing...")

                # 异步启动 AI 任务
                asyncio.create_task(self._generate_ai_response(stream_id, user_text, from_user))

                # 首次响应：告诉企微我们要流式输出
                reply = {"msgtype": "stream", "stream": {"id": stream_id, "finish": False, "content": "**正在思考中...**\n\n请稍候"}}

                # 加密响应
                reply_json = json.dumps(reply, ensure_ascii=False)
                encrypted = self.bot_crypto.encrypt(reply_json, aibot_id)
                signature = self.bot_crypto.get_signature(timestamp, nonce, encrypted)

                logger.info(f"[WeChat Bot] ✓ Stream initiated, waiting for AI response...")
                logger.info("─" * 60)

                return web.json_response(
                    {"encrypt": encrypted, "msgsignature": signature, "timestamp": timestamp, "nonce": nonce}
                )

            # 处理流式轮询（企微主动拉取）
            elif msgtype == "stream":
                stream_id = msg_data["stream"]["id"]
                aibot_id = msg_data.get("aibotid", "")
                session = self.stream_store.get(stream_id, {"content": "Loading...", "finish": True})

                logger.debug(f"[WeChat Bot] Stream poll: {stream_id} (finished: {session.get('finish')})")

                reply = {
                    "msgtype": "stream",
                    "stream": {"id": stream_id, "finish": session.get("finish", True), "content": session.get("content", "")},
                }

                # 加密响应
                reply_json = json.dumps(reply, ensure_ascii=False)
                encrypted = self.bot_crypto.encrypt(reply_json, aibot_id)
                signature = self.bot_crypto.get_signature(timestamp, nonce, encrypted)

                # 清理已完成的流
                if session.get("finish"):
                    logger.info(f"[WeChat Bot] Stream {stream_id} completed, scheduling cleanup")
                    asyncio.create_task(self._cleanup_stream(stream_id, delay=30))

                return web.json_response(
                    {"encrypt": encrypted, "msgsignature": signature, "timestamp": timestamp, "nonce": nonce}
                )

            return web.json_response({"errcode": 0, "errmsg": "ok"})

        except Exception as e:
            logger.error(f"Bot message error: {e}", exc_info=True)
            return web.Response(text="error", status=500)

    async def _generate_ai_response(self, stream_id: str, prompt: str, user_id: str) -> None:
        """生成 AI 响应（流式）"""
        try:
            logger.info(f"[WeChat Bot] AI processing started for stream: {stream_id}")
            
            # 调用执行器处理消息
            request = Request(
                session_id=f"wecom_{user_id}",
                user_id=user_id,
                channel=self.name,
                content=prompt,
            )

            response = await self.executor.process(request)
            full_text = response.content

            logger.info(f"[WeChat Bot] AI response received ({len(full_text)} chars)")
            logger.info(f"[WeChat Bot] Starting streaming output...")

            # 模拟打字机效果（逐字输出）
            current_text = ""
            for char in full_text:
                current_text += char
                self.stream_store[stream_id]["content"] = current_text
                await asyncio.sleep(0.05)  # 50ms 延迟

            self.stream_store[stream_id]["finish"] = True
            logger.info(f"[WeChat Bot] ✓ Stream {stream_id} completed successfully")

        except Exception as e:
            logger.error(f"[WeChat Bot] Error generating AI response: {e}", exc_info=True)
            self.stream_store[stream_id]["content"] = f"抱歉，处理出错了：{str(e)}"
            self.stream_store[stream_id]["finish"] = True

    async def _cleanup_stream(self, stream_id: str, delay: int = 30) -> None:
        """清理已完成的流"""
        await asyncio.sleep(delay)
        if stream_id in self.stream_store:
            del self.stream_store[stream_id]
            logger.debug(f"Stream {stream_id} cleaned up")

    # ==================== App相关方法 ====================

    async def handle_app_verify(self, request: web.Request) -> web.Response:
        """处理App验证请求（GET）"""
        msg_signature = request.query.get("msg_signature", "")
        timestamp = request.query.get("timestamp", "")
        nonce = request.query.get("nonce", "")
        echostr = request.query.get("echostr", "")

        if not self.app_crypto:
            return web.Response(text="App not configured", status=500)

        # 验证签名
        sig = self.app_crypto.get_signature(timestamp, nonce, echostr)
        if sig != msg_signature:
            logger.warning("App signature verification failed")
            return web.Response(text="Invalid signature", status=403)

        # 解密 echostr（App使用corp_id验证）
        decrypted_msg = self.app_crypto.decrypt(echostr, verify_id=self.corp_id)
        if decrypted_msg is None:
            return web.Response(text="Failed to decrypt echostr", status=400)

        logger.info("WeChat Work App verification successful")
        return web.Response(text=decrypted_msg.strip())

    async def handle_app_message(self, request: web.Request) -> web.Response:
        """处理App消息请求（POST）"""
        try:
            msg_signature = request.query.get("msg_signature", "")
            timestamp = request.query.get("timestamp", "")
            nonce = request.query.get("nonce", "")

            body = await request.read()
            xml_data = body.decode("utf-8")

            # 解析XML
            root = ET.fromstring(xml_data)
            encrypt = root.find("Encrypt").text if root.find("Encrypt") is not None else ""

            if not encrypt or not self.app_crypto:
                return web.Response(text="error", status=400)

            # 验证签名
            sig = self.app_crypto.get_signature(timestamp, nonce, encrypt)
            if sig != msg_signature:
                logger.warning("App message signature verification failed")
                return web.Response(text="Invalid signature", status=403)

            # 解密消息
            decrypted_msg = self.app_crypto.decrypt(encrypt, verify_id=self.corp_id)
            if not decrypted_msg:
                return web.Response(text="Decryption failed", status=500)

            # 解析解密后的XML
            msg_root = ET.fromstring(decrypted_msg)
            msg_type = msg_root.find("MsgType").text if msg_root.find("MsgType") is not None else ""
            from_user = msg_root.find("FromUserName").text if msg_root.find("FromUserName") is not None else ""
            content = msg_root.find("Content").text if msg_root.find("Content") is not None else ""
            msg_id = msg_root.find("MsgId").text if msg_root.find("MsgId") is not None else ""

            if msg_type != "text":
                logger.debug(f"Ignoring non-text message type: {msg_type}")
                return web.Response(text="success")

            # 消息去重
            if msg_id in self.processed_msgs:
                logger.debug(f"Skipping duplicate message: {msg_id}")
                return web.Response(text="success")
            self.processed_msgs.add(msg_id)

            # 异步处理消息
            asyncio.create_task(self._process_app_message(from_user, content))

            return web.Response(text="success")

        except Exception as e:
            logger.error(f"App message error: {e}", exc_info=True)
            return web.Response(text="error", status=500)

    async def _process_app_message(self, user_id: str, content: str) -> None:
        """处理App消息并发送响应"""
        try:
            request = Request(
                session_id=f"wecom_app_{user_id}",
                user_id=user_id,
                channel=self.name,
                content=content,
            )

            response = await self.executor.process(request)
            if response and response.content:
                await self.send_message(user_id, response.content)
        except Exception as e:
            logger.error(f"Error processing App message: {e}")

    async def send_message(self, chat_id: str, content: str) -> None:
        """发送消息到企业微信（使用App API）"""
        if not self.access_token:
            logger.error("No access_token available")
            return

        try:
            url = f"{WECOM_API_BASE}/cgi-bin/message/send?access_token={self.access_token}"

            data = {
                "touser": chat_id,
                "msgtype": "text",
                "agentid": self.agent_id,
                "text": {"content": content},
                "safe": 0,
            }

            async with aiohttp.ClientSession() as session:
                async with session.post(url, json=data, timeout=aiohttp.ClientTimeout(total=5)) as response:
                    result = await response.json()

                    if result.get("errcode") != 0:
                        logger.error(f"WeChat Work App API error: {result}")

                        # 如果是 token 过期，刷新后重试
                        if result.get("errcode") in (40014, 42001):
                            await self._refresh_access_token()
                            url = f"{WECOM_API_BASE}/cgi-bin/message/send?access_token={self.access_token}"
                            async with session.post(url, json=data, timeout=aiohttp.ClientTimeout(total=5)) as retry_response:
                                retry_result = await retry_response.json()
                                if retry_result.get("errcode") != 0:
                                    logger.error(f"Retry failed: {retry_result}")

        except Exception as e:
            logger.error(f"Failed to send WeChat Work App message: {e}")

    async def _refresh_access_token(self) -> None:
        """刷新 access_token"""
        try:
            url = f"{WECOM_API_BASE}/cgi-bin/gettoken"
            params = {"corpid": self.corp_id, "corpsecret": self.corp_secret}

            async with aiohttp.ClientSession() as session:
                async with session.get(url, params=params, timeout=aiohttp.ClientTimeout(total=10)) as response:
                    data = await response.json()

                    if data.get("errcode") == 0:
                        self.access_token = data["access_token"]
                        expires_in = data.get("expires_in", 7200)
                        self.token_expires_at = time.time() + expires_in - 300  # 提前5分钟刷新
                        logger.info("WeChat Work App access_token refreshed")
                    else:
                        logger.error(f"Failed to get access_token: {data}")

        except Exception as e:
            logger.error(f"Error refreshing access_token: {e}")

    async def _token_refresh_loop(self) -> None:
        """定期刷新 token"""
        while True:
            try:
                await asyncio.sleep(60)  # 每分钟检查一次
                if time.time() >= self.token_expires_at:
                    await self._refresh_access_token()
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error in token refresh loop: {e}")
