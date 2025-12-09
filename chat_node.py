"""
ComfyUI Chat节点 - 支持GPT、Gemini等大模型API
支持结构化输出、上下文历史管理
"""
import json
import requests
import traceback
from typing import Optional, Dict, List, Any


class ChatNode:
    """Chat节点 - 连接GPT、Gemini等大模型API"""
    
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "model": ("STRING", {
                    "default": "gpt-4o-2024-08-06",
                    "multiline": False,
                    "tooltip": "模型名称，例如: gpt-4o-2024-08-06, gemini-1.5-flash 等"
                }),
                "system_prompt_1": ("STRING", {
                    "default": "You are a helpful assistant.",
                    "multiline": True,
                    "tooltip": "系统指令1，用于设定AI的行为规则和角色"
                }),
                "user_prompt_1": ("STRING", {
                    "default": "",
                    "multiline": True,
                    "tooltip": "用户输入1，提示词或问题"
                }),
                "system_prompt_2": ("STRING", {
                    "default": "You are a helpful assistant.",
                    "multiline": True,
                    "tooltip": "系统指令2，用于设定AI的行为规则和角色"
                }),
                "user_prompt_2": ("STRING", {
                    "default": "",
                    "multiline": True,
                    "tooltip": "用户输入2，提示词或问题"
                }),
                "system_prompt_3": ("STRING", {
                    "default": "You are a helpful assistant.",
                    "multiline": True,
                    "tooltip": "系统指令3，用于设定AI的行为规则和角色"
                }),
                "user_prompt_3": ("STRING", {
                    "default": "",
                    "multiline": True,
                    "tooltip": "用户输入3，提示词或问题"
                }),
            },
            "optional": {
                "api_key": ("STRING", {
                    "default": "",
                    "multiline": False,
                    "tooltip": "API密钥（如果提供，将自动使用 https://ai.t8star.cn 作为API地址）"
                }),
                "context_history": ("*", {
                    "default": None,
                    "tooltip": "上下文历史记录，用于多轮对话（字典类型）"
                }),
                "temperature": ("FLOAT", {
                    "default": 1.0,
                    "min": 0.0,
                    "max": 2.0,
                    "step": 0.1,
                    "tooltip": "采样温度，控制输出的随机性"
                }),
                "max_tokens": ("INT", {
                    "default": 2048,
                    "min": 1,
                    "max": 8192,
                    "step": 1,
                    "tooltip": "最大生成token数"
                }),
                "response_format": ("STRING", {
                    "default": "",
                    "multiline": True,
                    "tooltip": "响应格式（JSON Schema），留空则使用默认格式"
                }),
            }
        }
    
    RETURN_TYPES = ("STRING", "STRING", "STRING", "*")
    RETURN_NAMES = ("result_1", "result_2", "result_3", "context_history")
    FUNCTION = "chat"
    CATEGORY = "AI Chat"
    OUTPUT_NODE = False
    
    def __init__(self):
        self.history_cache = {}
    
    def _is_gemini_model(self, model: str) -> bool:
        """判断是否为Gemini模型"""
        gemini_indicators = ["gemini", "google"]
        return any(indicator in model.lower() for indicator in gemini_indicators)
    
    def _is_openai_compatible(self, base_url: str) -> bool:
        """判断是否为OpenAI兼容API"""
        if not base_url:
            return True  # 默认使用OpenAI格式
        openai_indicators = ["openai", "api.openai.com", "/v1/chat/completions"]
        return any(indicator in base_url.lower() for indicator in openai_indicators)
    
    def _get_base_url(self, api_key: str) -> str:
        """根据api_key自动判断base_url"""
        # 如果提供了api_key，使用https://ai.t8star.cn
        if api_key and api_key.strip():
            return "https://ai.t8star.cn"
        # 如果没有api_key，返回空（可能使用环境变量或其他配置）
        return ""
    
    def _call_openai_api(self, api_key: str, model: str, 
                         messages: List[Dict], temperature: float, 
                         max_tokens: int, response_format: Optional[Dict] = None) -> Dict:
        """调用OpenAI兼容API - 自动从api_key判断base_url"""
        # 根据api_key自动获取base_url
        base_url = self._get_base_url(api_key)
        # 如果没有api_key，默认使用https://ai.t8star.cn
        if not base_url or base_url.strip() == "":
            base_url = "https://ai.t8star.cn"
        
        # 构建API URL
        if not base_url or base_url.strip() == "":
            base_url = "https://ai.t8star.cn"
        
        if base_url.endswith("/"):
            base_url = base_url.rstrip("/")
        
        if not base_url.endswith("/v1/chat/completions"):
            if base_url.endswith("/v1"):
                api_url = f"{base_url}/chat/completions"
            else:
                api_url = f"{base_url}/v1/chat/completions"
        else:
            api_url = base_url
        
        # 构建请求头
        headers = {
            "Content-Type": "application/json",
            "Accept": "application/json"
        }
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"
        
        # 构建请求体
        payload = {
            "model": model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens
        }
        
        # 如果指定了响应格式
        if response_format:
            if isinstance(response_format, dict):
                format_dict = response_format
            else:
                try:
                    format_dict = json.loads(str(response_format))
                except (json.JSONDecodeError, TypeError):
                    format_dict = None
            
            if format_dict and isinstance(format_dict, dict):
                if "type" in format_dict and format_dict["type"] == "json_schema":
                    # 保持json_schema格式
                    payload["response_format"] = format_dict
                elif "json_schema" in format_dict:
                    # 转换为OpenAI格式
                    payload["response_format"] = {
                        "type": "json_schema",
                        "json_schema": format_dict.get("json_schema", {})
                    }
                else:
                    payload["response_format"] = format_dict
        
        try:
            # 设置超时：连接超时10秒，读取超时180秒（大模型响应可能需要更长时间）
            # timeout参数可以是元组：(connect_timeout, read_timeout)
            response = requests.post(api_url, headers=headers, json=payload, timeout=(10, 180))
            response.raise_for_status()
            return response.json()
        except requests.exceptions.Timeout as e:
            # 区分连接超时和读取超时
            if "connect" in str(e).lower():
                raise Exception(f"API连接超时: 无法连接到服务器 {api_url}，请检查网络连接或服务器状态")
            else:
                raise Exception(f"API读取超时: 服务器响应时间超过180秒，可能是请求过于复杂或服务器负载较高，请稍后重试或简化请求")
        except requests.exceptions.HTTPError as e:
            # 尝试解析错误响应
            try:
                error_detail = response.json()
                error_msg = error_detail.get("error", {}).get("message", str(e))
            except:
                error_msg = response.text[:500] if hasattr(response, 'text') else str(e)
            raise Exception(f"API请求失败 (HTTP {response.status_code}): {error_msg}")
        except requests.exceptions.ConnectionError as e:
            raise Exception(f"API连接失败: 无法连接到服务器 {api_url}，请检查网络连接或API地址是否正确")
        except requests.exceptions.RequestException as e:
            raise Exception(f"API请求失败: {str(e)}")
    
    def _call_gemini_api(self, api_key: str, model: str, messages: List[Dict],
                        temperature: float, max_tokens: int, response_format: Optional[Dict] = None) -> Dict:
        """调用Gemini API - 使用HTTP请求方式"""
        # 如果API服务支持OpenAI兼容格式，直接使用OpenAI API调用方式
        # 因为大多数兼容服务都支持Gemini模型通过OpenAI格式调用
        return self._call_openai_api(
            api_key=api_key,
            model=model,
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
            response_format=response_format
        )
    
    def _update_context_history(self, context_history: Optional[Dict], 
                               messages: List[Dict], response: str) -> Dict:
        """更新上下文历史"""
        if context_history is None:
            context_history = {"messages": []}
        elif not isinstance(context_history, dict):
            # 如果传入的不是字典，初始化为空字典
            context_history = {"messages": []}
        
        if "messages" not in context_history:
            context_history["messages"] = []
        
        # 只添加当前用户消息（避免重复添加历史消息）
        # 找到最后一条用户消息（应该是当前请求的用户消息）
        current_user_msg = None
        for msg in reversed(messages):
            if msg and isinstance(msg, dict) and msg.get("role") == "user":
                current_user_msg = msg
                break
        
        # 检查当前用户消息是否已经在历史中（避免重复）
        if current_user_msg:
            # 检查历史中最后一条消息是否与当前用户消息相同
            if not context_history["messages"] or \
               context_history["messages"][-1].get("role") != "user" or \
               context_history["messages"][-1].get("content") != current_user_msg.get("content"):
                context_history["messages"].append(current_user_msg)
        
        # 添加助手回复
        context_history["messages"].append({
            "role": "assistant",
            "content": response
        })
        
        # 限制历史长度（保留最近20轮对话，即40条消息）
        max_history = 20
        if len(context_history["messages"]) > max_history * 2:
            context_history["messages"] = context_history["messages"][-max_history * 2:]
        
        return context_history
    
    def _process_single_chat(self, model: str, system_prompt: str, user_prompt: str,
                            api_key: str, context_history: Optional[Dict],
                            temperature: float, max_tokens: int, response_format: Optional[Dict]) -> str:
        """处理单次聊天请求"""
        try:
            # 构建消息列表
            messages = []
            
            # 添加系统提示
            if system_prompt and system_prompt.strip():
                messages.append({
                    "role": "system",
                    "content": system_prompt.strip()
                })
            
            # 添加历史消息（排除系统消息，因为系统消息已经在前面添加）
            if context_history and isinstance(context_history, dict) and "messages" in context_history:
                # 只添加用户和助手的历史消息
                for hist_msg in context_history["messages"]:
                    if hist_msg.get("role") in ["user", "assistant"]:
                        messages.append(hist_msg)
            
            # 添加当前用户消息
            if user_prompt and user_prompt.strip():
                messages.append({
                    "role": "user",
                    "content": user_prompt.strip()
                })
            
            if not messages:
                print("[警告] 消息列表为空，跳过API调用")
                return ""
            
            # 调用API
            print(f"[调试] 准备调用API，模型: {model}, 消息数量: {len(messages)}")
            if self._is_gemini_model(model):
                # 使用Gemini API（通过OpenAI兼容接口）
                response_data = self._call_gemini_api(
                    api_key=api_key,
                    model=model,
                    messages=messages,
                    temperature=temperature,
                    max_tokens=max_tokens,
                    response_format=response_format
                )
            else:
                # 使用OpenAI兼容API
                response_data = self._call_openai_api(
                    api_key=api_key,
                    model=model,
                    messages=messages,
                    temperature=temperature,
                    max_tokens=max_tokens,
                    response_format=response_format
                )
            
            print(f"[调试] API调用成功，响应数据类型: {type(response_data)}")
            # 提取响应内容
            if "choices" in response_data and len(response_data["choices"]) > 0:
                message = response_data["choices"][0].get("message", {})
                response_text = message.get("content", "")
                if not response_text:
                    # 如果content为空，尝试其他字段
                    response_text = str(response_data.get("choices", [{}])[0])
                    print(f"[警告] API返回的content为空，使用备用字段: {response_text[:100]}")
            else:
                # API返回格式不正确
                error_msg = f"API返回格式错误: 缺少'choices'字段。返回数据: {str(response_data)[:500]}"
                print(f"[错误] {error_msg}")
                return error_msg
            
            # 验证响应文本不为空
            if not response_text or not response_text.strip():
                error_msg = "API返回的响应内容为空"
                print(f"[错误] {error_msg}")
                return error_msg
            
            return response_text
            
        except Exception as e:
            error_msg = f"聊天请求失败: {str(e)}"
            print(error_msg)
            traceback.print_exc()
            return error_msg
    
    def chat(self, model: str, system_prompt_1: str, user_prompt_1: str,
             system_prompt_2: str, user_prompt_2: str,
             system_prompt_3: str, user_prompt_3: str,
             api_key = "", 
             context_history = None,
             temperature = 1.0, max_tokens: int = 2048, response_format: str = ""):
        """执行三组聊天请求"""
        try:
            # 处理api_key输入：如果连接的节点输出了(base_url, api_key)元组
            original_api_key = api_key
            if isinstance(api_key, (list, tuple)):
                if len(api_key) >= 2:
                    # 如果输入是元组/列表，取第二个元素作为api_key（忽略base_url）
                    api_key = str(api_key[1]) if api_key[1] else ""
                elif len(api_key) == 1:
                    # 如果只有一个元素，可能是api_key
                    api_key = str(api_key[0]) if api_key[0] else ""
                else:
                    api_key = ""
            elif isinstance(api_key, str):
                # 检查是否是URL（说明参数错位了）
                if api_key.startswith("http"):
                    # 这是base_url，不是api_key，需要从context_history获取
                    api_key = ""
            else:
                # 正常情况，转换为字符串
                api_key = str(api_key) if api_key else ""
            
            # 处理参数错位：如果api_key是URL，说明参数错位了
            # 检查context_history是否是真正的api_key
            if isinstance(context_history, str):
                if context_history.startswith("sk-") or (len(context_history) > 20 and not context_history.startswith("http")):
                    # 这是真正的api_key
                    if not api_key or api_key.startswith("http"):
                        api_key = context_history
                        context_history = None
                elif context_history.startswith("http"):
                    # 这是base_url，忽略
                    context_history = None
            
            # 处理temperature：如果收到字符串，说明参数错位
            if isinstance(temperature, str):
                # 检查是否是URL或api_key
                if temperature.startswith("http"):
                    # 这是base_url，使用默认值
                    temperature = 1.0
                elif temperature.startswith("sk-") or (len(temperature) > 20):
                    # 这可能是api_key，尝试从context_history获取
                    if not api_key or api_key.startswith("http"):
                        api_key = temperature
                    temperature = 1.0
                else:
                    # 尝试转换为float
                    try:
                        temperature = float(temperature)
                    except (ValueError, TypeError):
                        temperature = 1.0
            elif not isinstance(temperature, (int, float)):
                try:
                    temperature = float(temperature) if temperature else 1.0
                except (ValueError, TypeError):
                    temperature = 1.0
            
            # 确保api_key是字符串且不是URL
            if isinstance(api_key, str) and api_key.startswith("http"):
                api_key = ""
            elif not isinstance(api_key, str):
                api_key = str(api_key) if api_key else ""
            
            # 解析响应格式
            format_dict = None
            if response_format and response_format.strip():
                try:
                    parsed = json.loads(response_format.strip())
                    if isinstance(parsed, dict):
                        format_dict = parsed
                except json.JSONDecodeError:
                    pass
            
            # 处理三组输入，每组独立调用API
            result_1 = ""
            result_2 = ""
            result_3 = ""
            
            # 第一组
            if (system_prompt_1 and system_prompt_1.strip()) or (user_prompt_1 and user_prompt_1.strip()):
                result_1 = self._process_single_chat(
                    model=model,
                    system_prompt=system_prompt_1,
                    user_prompt=user_prompt_1,
                    api_key=api_key,
                    context_history=context_history,
                    temperature=temperature,
                    max_tokens=max_tokens,
                    response_format=format_dict
                )
                # 更新上下文历史（使用第一组的结果更新）
                if result_1 and not result_1.startswith("聊天请求失败"):
                    messages_for_history = []
                    if user_prompt_1 and user_prompt_1.strip():
                        messages_for_history.append({"role": "user", "content": user_prompt_1.strip()})
                    context_history = self._update_context_history(
                        context_history=context_history,
                        messages=messages_for_history,
                        response=result_1
                    )
            
            # 第二组（使用更新后的上下文历史）
            if (system_prompt_2 and system_prompt_2.strip()) or (user_prompt_2 and user_prompt_2.strip()):
                result_2 = self._process_single_chat(
                    model=model,
                    system_prompt=system_prompt_2,
                    user_prompt=user_prompt_2,
                    api_key=api_key,
                    context_history=context_history,
                    temperature=temperature,
                    max_tokens=max_tokens,
                    response_format=format_dict
                )
                # 更新上下文历史
                if result_2 and not result_2.startswith("聊天请求失败"):
                    messages_for_history = []
                    if user_prompt_2 and user_prompt_2.strip():
                        messages_for_history.append({"role": "user", "content": user_prompt_2.strip()})
                    context_history = self._update_context_history(
                        context_history=context_history,
                        messages=messages_for_history,
                        response=result_2
                    )
            
            # 第三组（使用更新后的上下文历史）
            if (system_prompt_3 and system_prompt_3.strip()) or (user_prompt_3 and user_prompt_3.strip()):
                result_3 = self._process_single_chat(
                    model=model,
                    system_prompt=system_prompt_3,
                    user_prompt=user_prompt_3,
                    api_key=api_key,
                    context_history=context_history,
                    temperature=temperature,
                    max_tokens=max_tokens,
                    response_format=format_dict
                )
                # 更新上下文历史
                if result_3 and not result_3.startswith("聊天请求失败"):
                    messages_for_history = []
                    if user_prompt_3 and user_prompt_3.strip():
                        messages_for_history.append({"role": "user", "content": user_prompt_3.strip()})
                    context_history = self._update_context_history(
                        context_history=context_history,
                        messages=messages_for_history,
                        response=result_3
                    )
            
            # 返回三个结果和更新后的上下文历史
            return (result_1, result_2, result_3, context_history or {"messages": []})
            
        except Exception as e:
            error_msg = f"处理聊天请求时出错: {str(e)}\n{traceback.format_exc()}"
            print(error_msg)
            return (error_msg, error_msg, error_msg, context_history or {"messages": []})


# 上下文历史初始化节点
class ContextHistoryInit:
    """初始化上下文历史"""
    
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {},
            "optional": {}
        }
    
    RETURN_TYPES = ("*",)
    RETURN_NAMES = ("context_history",)
    FUNCTION = "init"
    CATEGORY = "AI Chat"
    
    def init(self):
        """初始化空的上下文历史"""
        return ({"messages": []},)


# 节点映射
NODE_CLASS_MAPPINGS = {
    "ChatNode": ChatNode,
    "ContextHistoryInit": ContextHistoryInit,
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "ChatNode": "Chat (GPT/Gemini)",
    "ContextHistoryInit": "Context History Init",
}

