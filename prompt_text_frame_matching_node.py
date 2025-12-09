"""
ComfyUI 提示词-文案-首帧匹配度+效果优化打分节点
完全依赖外部API实现综合评分功能
"""
import json
import requests
import traceback
import base64
import io
import torch
import numpy as np
from PIL import Image
from typing import Optional, Dict, List, Tuple, Union, Any


class APIPromptTextFrameMatchingNode:
    """提示词-文案-首帧匹配度+效果优化打分节点 - 全依赖外部API"""
    
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "generate_prompt": ("STRING", {
                    "default": "",
                    "multiline": True,
                    "tooltip": "图片/视频的生成提示词（多行文本支持）"
                }),
                "user_text": ("STRING", {
                    "default": "",
                    "multiline": True,
                    "tooltip": "用户原始输入文案（核心需求描述，多行文本支持）"
                }),
                "first_frame_image": ("IMAGE", {
                    "tooltip": "生成内容的首帧图片（支持单张/批量图片）"
                }),
                "api_key": ("STRING", {
                    "default": "",
                    "multiline": False,
                    "tooltip": "API访问密钥（如果提供，将自动使用 https://ai.t8star.cn 作为API地址）"
                }),
            },
            "optional": {
                "api_endpoint": ("STRING", {
                    "default": "/v1/evaluate/matching",
                    "multiline": False,
                    "tooltip": "API端点路径（默认：/v1/evaluate/matching，如果API端点不同请修改）"
                }),
                "matching_weight": ("FLOAT", {
                    "default": 0.6,
                    "min": 0.0,
                    "max": 1.0,
                    "step": 0.01,
                    "tooltip": "三重匹配度的权重占比（传递给API，用于计算综合得分）"
                }),
                "optimization_weight": ("FLOAT", {
                    "default": 0.4,
                    "min": 0.0,
                    "max": 1.0,
                    "step": 0.01,
                    "tooltip": "生成效果优化的权重占比（传递给API，用于计算综合得分）"
                }),
            }
        }
    
    RETURN_TYPES = ("FLOAT", "STRING", "STRING", "STRING", "STRING", "STRING")
    RETURN_NAMES = ("comprehensive_score", "score_detail", "matching_suggestion", 
                    "optimization_suggestion", "priority_suggestion", "api_status")
    FUNCTION = "evaluate_matching"
    CATEGORY = "AI Evaluation"
    OUTPUT_NODE = False
    
    def _get_base_url(self, api_key: str) -> str:
        """根据api_key自动判断base_url"""
        # 如果提供了api_key，使用https://ai.t8star.cn
        if api_key and api_key.strip():
            return "https://ai.t8star.cn"
        # 如果没有api_key，返回空（可能使用环境变量或其他配置）
        return ""
    
    def image_to_base64(self, image_tensor: torch.Tensor) -> str:
        """
        将PIL图片转换为Base64编码（不含前缀，适配API要求）
        
        Args:
            image_tensor: ComfyUI图像张量，格式为 [batch, height, width, channels] 或 [height, width, channels]
        
        Returns:
            Base64编码字符串（不含data:image前缀）
        
        异常处理：
            - 图片格式转换失败时返回空字符串
            - 自动处理RGBA转RGB、灰度图转RGB等格式转换
        """
        try:
            # ComfyUI图像格式: [batch, height, width, channels]
            # 如果是批量图片，取第一张
            if len(image_tensor.shape) == 4:
                image_tensor = image_tensor[0]  # 取第一张
            
            # 确保在CPU上
            if image_tensor.is_cuda:
                image_tensor = image_tensor.cpu()
            
            # 转换为numpy数组
            image_np = image_tensor.numpy()
            
            # 处理值范围 (0-1 或 0-255)
            if image_np.max() <= 1.0:
                image_np = (image_np * 255).astype(np.uint8)
            else:
                image_np = image_np.astype(np.uint8)
            
            # 确保是RGB格式 (H, W, C)
            if len(image_np.shape) == 2:
                # 灰度图转RGB
                image_np = np.stack([image_np] * 3, axis=-1)
            elif image_np.shape[2] == 4:
                # RGBA转RGB（避免编码异常）
                image_np = image_np[:, :, :3]
            elif image_np.shape[2] == 1:
                # 单通道转RGB
                image_np = np.repeat(image_np, 3, axis=2)
            
            # 确保形状正确
            if len(image_np.shape) != 3 or image_np.shape[2] != 3:
                raise ValueError(f"不支持的图像形状: {image_np.shape}")
            
            # 转换为PIL Image
            pil_image = Image.fromarray(image_np, mode='RGB')
            
            # 转换为base64（不含前缀）
            buffer = io.BytesIO()
            pil_image.save(buffer, format='PNG')
            img_bytes = buffer.getvalue()
            img_base64 = base64.b64encode(img_bytes).decode('utf-8')
            
            return img_base64
        except Exception as e:
            print(f"图片Base64编码失败: {str(e)}\n{traceback.format_exc()}")
            return ""
    
    def call_external_api(self, api_key: str, api_endpoint: str,
                         generate_prompt: str, user_text: str, 
                         first_frame_image_base64: Union[str, List[str]],
                         matching_weight: float, optimization_weight: float) -> Dict[str, Any]:
        """
        封装API请求（设置超时时间、请求头、请求体，处理响应）
        
        Args:
            api_key: API访问密钥
            api_endpoint: API端点路径
            generate_prompt: 生成提示词
            user_text: 用户文案
            first_frame_image_base64: 首帧图片Base64编码（单张为字符串，批量为列表）
            matching_weight: 匹配度权重
            optimization_weight: 效果优化权重
        
        Returns:
            API返回的JSON字典
        
        异常处理：
            - 网络错误：返回包含错误信息的字典
            - 超时：返回超时错误信息
            - HTTP错误：返回HTTP状态码和错误信息
        """
        try:
            # 根据api_key自动获取base_url
            base_url = self._get_base_url(api_key)
            # 如果没有api_key，默认使用https://ai.t8star.cn
            if not base_url or base_url.strip() == "":
                base_url = "https://ai.t8star.cn"
            
            # 构建完整的API URL
            if base_url.endswith("/"):
                base_url = base_url.rstrip("/")
            
            # 处理端点路径
            if not api_endpoint or not api_endpoint.strip():
                api_endpoint = "/v1/evaluate/matching"
            elif not api_endpoint.startswith("/"):
                api_endpoint = "/" + api_endpoint
            
            api_url = base_url + api_endpoint
            
            # 构建请求头
            headers = {
                "Content-Type": "application/json",
                "Authorization": f"Bearer {api_key}"
            }
            
            # 构建请求体（JSON格式）
            payload = {
                "generate_prompt": generate_prompt,
                "user_text": user_text,
                "first_frame_image": first_frame_image_base64,
                "matching_weight": matching_weight,
                "optimization_weight": optimization_weight
            }
            
            # 打印调试日志：API请求参数
            print(f"[API请求] URL: {api_url}")
            print(f"[API请求] Payload keys: {list(payload.keys())}")
            print(f"[API请求] Image type: {type(first_frame_image_base64)}")
            if isinstance(first_frame_image_base64, list):
                print(f"[API请求] Image count: {len(first_frame_image_base64)}")
            else:
                print(f"[API请求] Image base64 length: {len(first_frame_image_base64) if first_frame_image_base64 else 0}")
            
            # 发送POST请求（设置超时时间30秒，避免节点卡死）
            response = requests.post(
                api_url, 
                headers=headers, 
                json=payload, 
                timeout=30
            )
            
            # 打印调试日志：响应状态码
            print(f"[API响应] Status code: {response.status_code}")
            
            # 检查HTTP状态码
            response.raise_for_status()
            
            # 解析JSON响应
            result = response.json()
            print(f"[API响应] Response keys: {list(result.keys()) if isinstance(result, dict) else 'Not a dict'}")
            
            return result
            
        except requests.exceptions.Timeout as e:
            error_msg = f"API请求超时（30秒）"
            print(f"[API错误] {error_msg}: {str(e)}")
            return {
                "code": -1,
                "message": error_msg,
                "data": None
            }
        except requests.exceptions.HTTPError as e:
            # 尝试解析错误响应
            try:
                error_detail = response.json()
                error_msg = error_detail.get("message", str(e))
                if "401" in str(response.status_code) or "403" in str(response.status_code):
                    error_msg = f"鉴权失败：无效api_key"
            except:
                error_msg = response.text[:500] if hasattr(response, 'text') else str(e)
            
            print(f"[API错误] HTTP {response.status_code}: {error_msg}")
            return {
                "code": response.status_code,
                "message": error_msg,
                "data": None
            }
        except requests.exceptions.ConnectionError as e:
            error_msg = f"API连接失败：无法连接到服务器 {api_url}"
            print(f"[API错误] {error_msg}: {str(e)}")
            return {
                "code": -1,
                "message": error_msg,
                "data": None
            }
        except requests.exceptions.RequestException as e:
            error_msg = f"API请求失败: {str(e)}"
            print(f"[API错误] {error_msg}")
            return {
                "code": -1,
                "message": error_msg,
                "data": None
            }
        except json.JSONDecodeError as e:
            error_msg = f"API返回格式错误：无法解析JSON"
            print(f"[API错误] {error_msg}: {str(e)}")
            return {
                "code": -1,
                "message": error_msg,
                "data": None
            }
        except Exception as e:
            error_msg = f"API调用异常: {str(e)}"
            print(f"[API错误] {error_msg}\n{traceback.format_exc()}")
            return {
                "code": -1,
                "message": error_msg,
                "data": None
            }
    
    def parse_api_response(self, api_response: Dict[str, Any], is_batch: bool = False) -> Tuple[
        Union[float, List[float]],  # comprehensive_score
        Union[str, List[str]],      # score_detail
        Union[str, List[str]],      # matching_suggestion
        Union[str, List[str]],      # optimization_suggestion
        Union[str, List[str]],      # priority_suggestion
        str                         # api_status
    ]:
        """
        解析API返回结果，映射为节点输出格式（处理单张/批量场景）
        
        Args:
            api_response: API返回的JSON字典
            is_batch: 是否为批量处理
        
        Returns:
            (comprehensive_score, score_detail, matching_suggestion, 
             optimization_suggestion, priority_suggestion, api_status)
        """
        # 检查API返回状态
        code = api_response.get("code", -1)
        message = api_response.get("message", "未知错误")
        data = api_response.get("data")
        
        # API调用失败
        if code != 200 or data is None:
            api_status = f"API调用失败：{message}"
            if is_batch:
                return ([0.0], [""], [""], [""], [""], api_status)
            else:
                return (0.0, "", "", "", "", api_status)
        
        # API调用成功
        api_status = "API调用成功"
        
        # 批量处理场景
        if is_batch:
            if isinstance(data, list):
                comprehensive_scores = []
                score_details = []
                matching_suggestions = []
                optimization_suggestions = []
                priority_suggestions = []
                
                for item in data:
                    if isinstance(item, dict):
                        comprehensive_scores.append(float(item.get("comprehensive_score", 0.0)))
                        score_details.append(str(item.get("score_detail", "")))
                        matching_suggestions.append(str(item.get("matching_suggestion", "")))
                        optimization_suggestions.append(str(item.get("optimization_suggestion", "")))
                        priority_suggestions.append(str(item.get("priority_suggestion", "")))
                    else:
                        # 数据格式错误，使用默认值
                        comprehensive_scores.append(0.0)
                        score_details.append("")
                        matching_suggestions.append("")
                        optimization_suggestions.append("")
                        priority_suggestions.append("")
                
                return (
                    comprehensive_scores,
                    score_details,
                    matching_suggestions,
                    optimization_suggestions,
                    priority_suggestions,
                    api_status
                )
            else:
                # 批量模式下返回的不是列表，使用默认值
                return ([0.0], [""], [""], [""], [""], "API返回格式错误：批量模式下data应为列表")
        
        # 单张处理场景
        else:
            if isinstance(data, dict):
                comprehensive_score = float(data.get("comprehensive_score", 0.0))
                score_detail = str(data.get("score_detail", ""))
                matching_suggestion = str(data.get("matching_suggestion", ""))
                optimization_suggestion = str(data.get("optimization_suggestion", ""))
                priority_suggestion = str(data.get("priority_suggestion", ""))
                
                return (
                    comprehensive_score,
                    score_detail,
                    matching_suggestion,
                    optimization_suggestion,
                    priority_suggestion,
                    api_status
                )
            else:
                # 单张模式下返回的不是字典，使用默认值
                return (0.0, "", "", "", "", "API返回格式错误：单张模式下data应为字典")
    
    def evaluate_matching(self, generate_prompt: str, user_text: str, 
                         first_frame_image: torch.Tensor,
                         api_key: str,
                         api_endpoint: str = "/v1/evaluate/matching",
                         matching_weight: float = 0.6, 
                         optimization_weight: float = 0.4):
        """
        执行综合评分（核心函数）
        
        流程：
        1. 参数验证（必选输入为空检查）
        2. 图片Base64编码（单张/批量处理）
        3. 调用外部API
        4. 解析API返回结果
        5. 返回节点输出
        
        Args:
            generate_prompt: 生成提示词
            user_text: 用户文案
            first_frame_image: 首帧图片（ComfyUI格式，支持批量）
            api_key: API密钥（如果提供，将自动使用 https://ai.t8star.cn 作为API地址）
            api_endpoint: API端点路径（默认：/v1/evaluate/matching）
            matching_weight: 匹配度权重
            optimization_weight: 效果优化权重
        
        Returns:
            (comprehensive_score, score_detail, matching_suggestion, 
             optimization_suggestion, priority_suggestion, api_status)
        """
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
                    # 这是base_url，不是api_key
                    api_key = ""
            else:
                # 正常情况，转换为字符串
                api_key = str(api_key) if api_key else ""
            
            # 确保api_key是字符串且不是URL
            if isinstance(api_key, str) and api_key.startswith("http"):
                api_key = ""
            elif not isinstance(api_key, str):
                api_key = str(api_key) if api_key else ""
            
            # 1. 参数验证：必选输入为空检查
            if not generate_prompt or not generate_prompt.strip():
                return (0.0, "", "", "", "", "请补充完整必填参数：generate_prompt不能为空")
            
            if not user_text or not user_text.strip():
                return (0.0, "", "", "", "", "请补充完整必填参数：user_text不能为空")
            
            if first_frame_image is None:
                return (0.0, "", "", "", "", "请补充完整必填参数：first_frame_image不能为空")
            
            if not api_key or not api_key.strip():
                return (0.0, "", "", "", "", "请补充完整必填参数：api_key不能为空")
            
            # 2. 图片Base64编码（处理单张/批量场景）
            # ComfyUI图像格式: [batch, height, width, channels]
            # 判断是否为批量：shape为4维且batch_size > 1
            if len(first_frame_image.shape) == 4:
                is_batch = first_frame_image.shape[0] > 1
            elif len(first_frame_image.shape) == 3:
                # 3维图像视为单张，需要扩展为4维格式
                is_batch = False
            else:
                # 其他维度视为单张
                is_batch = False
            
            if is_batch:
                # 批量图片处理：将每张图片编码为Base64列表
                image_base64_list = []
                for i in range(first_frame_image.shape[0]):
                    single_image = first_frame_image[i:i+1]  # 保持4维格式
                    base64_str = self.image_to_base64(single_image)
                    if not base64_str:
                        return (0.0, "", "", "", "", "图片格式无效，无法编码：第{}张图片".format(i+1))
                    image_base64_list.append(base64_str)
                
                first_frame_image_base64 = image_base64_list
            else:
                # 单张图片处理
                base64_str = self.image_to_base64(first_frame_image)
                if not base64_str:
                    return (0.0, "", "", "", "", "图片格式无效，无法编码")
                first_frame_image_base64 = base64_str
            
            # 3. 调用外部API
            api_response = self.call_external_api(
                api_key=api_key.strip(),
                api_endpoint=api_endpoint.strip() if api_endpoint else "/v1/evaluate/matching",
                generate_prompt=generate_prompt.strip(),
                user_text=user_text.strip(),
                first_frame_image_base64=first_frame_image_base64,
                matching_weight=matching_weight,
                optimization_weight=optimization_weight
            )
            
            # 4. 解析API返回结果
            result = self.parse_api_response(api_response, is_batch=is_batch)
            
            # 5. 返回节点输出
            return result
            
        except Exception as e:
            error_msg = f"节点执行异常: {str(e)}"
            print(f"[节点错误] {error_msg}\n{traceback.format_exc()}")
            return (0.0, "", "", "", "", error_msg)


# 节点映射
NODE_CLASS_MAPPINGS = {
    "APIPromptTextFrameMatchingNode": APIPromptTextFrameMatchingNode,
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "APIPromptTextFrameMatchingNode": "提示词-文案-首帧匹配度+效果优化打分节点",
}

