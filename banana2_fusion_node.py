"""
Banana2 图像融合生成节点
将小说/剧本改写成Banana2图生图提示词，并融合13张输入图像
"""
import json
import requests
import traceback
import base64
import io
import torch
import numpy as np
from PIL import Image
from typing import Optional, Dict, List, Tuple


class Banana2FusionNode:
    """Banana2图像融合生成节点"""
    
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "model": ("STRING", {
                    "default": "gpt-4o-2024-08-06",
                    "multiline": False,
                    "tooltip": "模型名称，例如: gpt-4o-2024-08-06, gemini-1.5-flash 等"
                }),
                "input_text": ("STRING", {
                    "default": "",
                    "multiline": True,
                    "tooltip": "输入的小说文本或剧本内容"
                }),
            },
            "optional": {
                "image_1": ("IMAGE",),
                "image_2": ("IMAGE",),
                "image_3": ("IMAGE",),
                "image_4": ("IMAGE",),
                "image_5": ("IMAGE",),
                "image_6": ("IMAGE",),
                "image_7": ("IMAGE",),
                "image_8": ("IMAGE",),
                "image_9": ("IMAGE",),
                "image_10": ("IMAGE",),
                "image_11": ("IMAGE",),
                "image_12": ("IMAGE",),
                "image_13": ("IMAGE",),
                "api_key": ("STRING", {
                    "default": "",
                    "multiline": False,
                    "tooltip": "大模型API密钥（可直接填写字符串，也可接入输出为(base_url, api_key)的配置节点，仅会使用其中的api_key）"
                }),
                # 为了兼容“(base_url, api_key)”形式，将Banana2服务也支持合并输入
                "banana2_api": ("*", {
                    "default": None,
                    "tooltip": "Banana2服务配置，可接入形如 (banana2_api_url, banana2_api_key) 的元组/列表；如果为空则使用下方URL和密钥"
                }),
                "banana2_api_url": ("STRING", {
                    "default": "",
                    "multiline": False,
                    "tooltip": "Banana2 API地址（如果留空，将仅返回提示词文本）"
                }),
                "banana2_api_key": ("STRING", {
                    "default": "",
                    "multiline": False,
                    "tooltip": "Banana2 API密钥（如果已通过 banana2_api 传入，则可以留空）"
                }),
                "banana2_model": ("STRING", {
                    "default": "nano-banana",
                    "multiline": False,
                    "tooltip": "Nano-banana绘图模型名称，例如: nano-banana, nano-banana-hd 等（对应 /v1/images/generations 的 model 字段）"
                }),
                "banana2_response_format": (["url", "b64_json"], {
                    "default": "url",
                    "tooltip": "返回结果格式：url 或 b64_json，对应 /v1/images/generations 的 response_format"
                }),
                "banana2_mode": (["img2img", "text2img"], {
                    "default": "img2img",
                    "tooltip": "Nano-banana 生图模式：img2img 为参考图融合生成（需要输入图像），text2img 为纯文字生成（不使用参考图像）"
                }),
                "temperature": ("FLOAT", {
                    "default": 0.7,
                    "min": 0.0,
                    "max": 2.0,
                    "step": 0.1,
                    "tooltip": "采样温度，控制输出的随机性"
                }),
                "max_tokens": ("INT", {
                    "default": 2048,
                    "min": 512,
                    "max": 4096,
                    "step": 256,
                    "tooltip": "最大生成token数"
                }),
                "fusion_strength": ("FLOAT", {
                    "default": 0.7,
                    "min": 0.0,
                    "max": 1.0,
                    "step": 0.1,
                    "tooltip": "图像融合强度"
                }),
                "image_quality": (["1K", "2K", "4K"], {
                    "default": "2K",
                    "tooltip": "生成图像画质分辨率等级，将映射到 /v1/images/generations 的 image_size 字段（1K / 2K / 4K，仅 nano-banana-2 支持）"
                }),
                "aspect_ratio": (["16:9", "9:16"], {
                    "default": "16:9",
                    "tooltip": "生成图像画面比例（16:9 为横版，9:16 为竖版，对应 /v1/images/generations 的 aspect_ratio 字段）"
                }),
            }
        }
    
    RETURN_TYPES = ("IMAGE", "STRING", "STRING")
    RETURN_NAMES = ("output_image", "prompt_text", "image_url")
    FUNCTION = "generate_fusion"
    CATEGORY = "AI Image"
    OUTPUT_NODE = False
    
    def _get_base_url(self, api_key: str) -> str:
        """根据api_key自动判断base_url"""
        # 如果提供了api_key，使用https://ai.t8star.cn
        if api_key and api_key.strip():
            return "https://ai.t8star.cn"
        return ""
    
    def _call_api(self, api_key: str, model: str, 
                  messages: List[Dict], temperature: float, max_tokens: int) -> Dict:
        """调用大模型API"""
        # 根据api_key自动获取base_url
        base_url = self._get_base_url(api_key)
        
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
        
        headers = {
            "Content-Type": "application/json",
            "Accept": "application/json"
        }
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"
        
        payload = {
            "model": model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens
        }
        
        try:
            response = requests.post(api_url, headers=headers, json=payload, timeout=120)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.HTTPError as e:
            try:
                error_detail = response.json()
                error_msg = error_detail.get("error", {}).get("message", str(e))
            except:
                error_msg = response.text[:500] if hasattr(response, 'text') else str(e)
            raise Exception(f"API请求失败 (HTTP {response.status_code}): {error_msg}")
        except requests.exceptions.RequestException as e:
            raise Exception(f"API请求失败: {str(e)}")
    
    def _build_system_prompt(self) -> str:
        """构建系统提示词"""
        return """你是一位专业的图像生成提示词编写专家，专门为Banana2图像融合生成模型编写高质量的提示词。

## 任务要求
将输入的小说文本或剧本改写成专业的Banana2图生图提示词，用于图像融合生成。

## Banana2提示词规则
1. **格式要求**：
   - 提示词必须为英文
   - 长度控制在200-500字
   - 使用逗号分隔不同的视觉元素
   - 重要元素放在前面

2. **内容要求**：
   - 详细描述画面主体（角色、物体、场景）
   - 描述画面构图（全景、中景、特写、角度等）
   - 描述色彩、光影、氛围
   - 描述风格特征（写实、插画、3D渲染等）
   - 描述细节（服装、表情、动作、背景元素等）

3. **融合要求**：
   - 提示词需要能够融合多张输入图像的特征
   - 保持风格统一
   - 确保画面协调

4. **技术规范**：
   - 使用专业术语
   - 避免冲突的描述
   - 确保提示词可以直接用于Banana2 API
   - 符合Banana2的内容政策

5. **输出格式**：
直接输出英文提示词，不要添加任何解释或格式标记。"""
    
    def _image_to_base64(self, image_tensor: torch.Tensor) -> str:
        """将图像张量转换为base64编码"""
        try:
            # ComfyUI图像格式: [batch, height, width, channels]
            # 转换为numpy数组
            if len(image_tensor.shape) == 4:
                image_tensor = image_tensor[0]  # 取第一张
            
            # 确保在CPU上
            if image_tensor.is_cuda:
                image_tensor = image_tensor.cpu()
            
            # 转换为numpy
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
                # RGBA转RGB
                image_np = image_np[:, :, :3]
            elif image_np.shape[2] == 1:
                # 单通道转RGB
                image_np = np.repeat(image_np, 3, axis=2)
            
            # 确保形状正确
            if len(image_np.shape) != 3 or image_np.shape[2] != 3:
                raise ValueError(f"不支持的图像形状: {image_np.shape}")
            
            pil_image = Image.fromarray(image_np, mode='RGB')
            
            # 转换为base64
            buffer = io.BytesIO()
            pil_image.save(buffer, format='PNG')
            img_bytes = buffer.getvalue()
            img_base64 = base64.b64encode(img_bytes).decode('utf-8')
            return img_base64
        except Exception as e:
            print(f"图像转换失败: {str(e)}\n{traceback.format_exc()}")
            return ""
    
    def _call_banana2_api(self, prompt: str, images: List[torch.Tensor], 
                          api_url: str, api_key: str, fusion_strength: float,
                          banana2_model: str = "nano-banana",
                          response_format: str = "url",
                          image_quality: str = "2K", aspect_ratio: str = "16:9") -> Tuple[Optional[torch.Tensor], str]:
        """调用 Nano-banana /v1/images/generations API 生成图像
        
        对接文档参考: https://ai.t8star.cn 公开的 Nano-banana(Generations) 说明
        
        关键字段映射:
        - model          -> banana2_model（例如 nano-banana / nano-banana-hd）
        - prompt         -> 由大模型生成的英文提示词
        - aspect_ratio   -> 画面比例，如 16:9 / 9:16 等
        - image          -> 参考图数组（url 或 b64_json），此处使用 base64 编码PNG数组
        - image_size     -> 画质等级：1K / 2K / 4K（仅 nano-banana-2 支持）
        - response_format-> 返回格式：url 或 b64_json
        """
        # 根据传入的 api_url 和官方规范，自动拼接 /v1/images/generations
        if not api_url or not api_url.strip():
            base_url = "https://ai.t8star.cn"
        else:
            base_url = api_url.strip()

        if base_url.endswith("/"):
            base_url = base_url.rstrip("/")

        if "/v1/images/generations" in base_url:
            full_url = base_url
        else:
            if base_url.endswith("/v1/images"):
                full_url = f"{base_url}/generations"
            elif base_url.endswith("/v1"):
                full_url = f"{base_url}/images/generations"
            else:
                full_url = f"{base_url}/v1/images/generations"
        
        try:
            # 准备图像数据
            image_b64_list = []
            for img in images:
                if img is not None:
                    b64 = self._image_to_base64(img)
                    if b64:
                        image_b64_list.append(b64)
            
            # image 数组为空时，Nano-banana 也支持纯提示词生成，这里允许为空
            
            # 构建请求
            headers = {
                "Content-Type": "application/json"
            }
            if api_key:
                headers["Authorization"] = f"Bearer {api_key}"
            
            # 按 /v1/images/generations 规范构建 payload
            payload: Dict = {
                "model": banana2_model or "nano-banana",
                "prompt": prompt,
                "response_format": response_format or "url",
            }

            if aspect_ratio:
                payload["aspect_ratio"] = aspect_ratio

            # 参考图像数组（可选）
            if image_b64_list:
                payload["image"] = image_b64_list

            # 画质控制 -> image_size
            if image_quality:
                # 确保是 1K / 2K / 4K 大写格式
                payload["image_size"] = image_quality.upper()

            # 可选融合强度，如后端有自定义字段可使用，这里保留在 extra 字段中供后端扩展
            payload["extra"] = {"fusion_strength": float(fusion_strength)}
            
            response = requests.post(full_url, headers=headers, json=payload, timeout=300)
            response.raise_for_status()
            
            result = response.json()
            
            # 解析返回的图像（兼容 OpenAI Dall-e 风格和自定义返回）
            image_url = ""

            # 优先解析 OpenAI Dall-e 兼容格式: data: [{url|b64_json}]
            if isinstance(result, dict) and "data" in result and isinstance(result["data"], list) and result["data"]:
                first = result["data"][0]
                if isinstance(first, dict):
                    if "url" in first and first["url"]:
                        image_url = first["url"]
                        img_response = requests.get(image_url, timeout=60)
                        img_response.raise_for_status()
                        pil_image = Image.open(io.BytesIO(img_response.content))
                        if pil_image.mode != 'RGB':
                            pil_image = pil_image.convert('RGB')
                        img_array = np.array(pil_image).astype(np.float32) / 255.0
                        img_tensor = torch.from_numpy(img_array).unsqueeze(0)
                        return img_tensor, image_url
                    elif "b64_json" in first and first["b64_json"]:
                        img_data = base64.b64decode(first["b64_json"])
                        pil_image = Image.open(io.BytesIO(img_data))
                        if pil_image.mode != 'RGB':
                            pil_image = pil_image.convert('RGB')
                        img_array = np.array(pil_image).astype(np.float32) / 255.0
                        img_tensor = torch.from_numpy(img_array).unsqueeze(0)
                        return img_tensor, ""

            # 兼容旧格式: 直接返回单个 image (base64) 或 url 字段
            if "image" in result:
                img_data = base64.b64decode(result["image"])
                pil_image = Image.open(io.BytesIO(img_data))
                if pil_image.mode != 'RGB':
                    pil_image = pil_image.convert('RGB')
                img_array = np.array(pil_image).astype(np.float32) / 255.0
                # ComfyUI格式: [batch, height, width, channels]
                img_tensor = torch.from_numpy(img_array).unsqueeze(0)
                image_url = result.get("url", "")
                return img_tensor, image_url
            elif "url" in result:
                # 如果返回URL，尝试下载
                img_url = result["url"]
                img_response = requests.get(img_url, timeout=60)
                img_response.raise_for_status()
                pil_image = Image.open(io.BytesIO(img_response.content))
                if pil_image.mode != 'RGB':
                    pil_image = pil_image.convert('RGB')
                img_array = np.array(pil_image).astype(np.float32) / 255.0
                # ComfyUI格式: [batch, height, width, channels]
                img_tensor = torch.from_numpy(img_array).unsqueeze(0)
                return img_tensor, img_url
            else:
                return None, "错误：API返回格式不正确"
                
        except Exception as e:
            error_msg = f"Banana2 API调用失败: {str(e)}"
            print(error_msg)
            traceback.print_exc()
            return None, error_msg
    
    def _create_placeholder_image(self) -> torch.Tensor:
        """创建占位图像 - ComfyUI格式 [batch, height, width, channels]"""
        placeholder = np.ones((512, 512, 3), dtype=np.float32) * 0.5
        return torch.from_numpy(placeholder).unsqueeze(0)
    
    def generate_fusion(self, model: str, input_text: str,
                       image_1=None, image_2=None, image_3=None, image_4=None, image_5=None,
                       image_6=None, image_7=None, image_8=None, image_9=None, image_10=None,
                       image_11=None, image_12=None, image_13=None,
                       api_key="",
                       banana2_api=None, banana2_api_url: str = "", banana2_api_key: str = "",
                       banana2_model: str = "nano-banana", banana2_response_format: str = "url",
                       banana2_mode: str = "img2img",
                       temperature: float = 0.7, max_tokens: int = 2048, fusion_strength: float = 0.7,
                       image_quality: str = "2K", aspect_ratio: str = "16:9"):
        """生成Banana2融合图像"""
        try:
            if not input_text or not input_text.strip():
                placeholder = self._create_placeholder_image()
                return (placeholder, "错误：请输入小说文本或剧本内容", "")

            # 处理大模型 api_key：支持直接字符串或 (base_url, api_key) 形式
            if isinstance(api_key, (list, tuple)):
                if len(api_key) >= 2:
                    # (base_url, api_key) / [base_url, api_key]，这里只取第二个作为密钥
                    api_key = str(api_key[1]) if api_key[1] else ""
                elif len(api_key) == 1:
                    api_key = str(api_key[0]) if api_key[0] else ""
                else:
                    api_key = ""
            elif isinstance(api_key, str):
                # 如果误传了URL，当成参数错位，忽略掉
                if api_key.startswith("http"):
                    api_key = ""
            else:
                api_key = str(api_key) if api_key else ""

            # 处理 Banana2 服务配置：支持 banana2_api=(url, key) 合并输入
            if banana2_api is not None:
                if isinstance(banana2_api, (list, tuple)):
                    if len(banana2_api) >= 2:
                        # (banana2_api_url, banana2_api_key)
                        if not banana2_api_url:
                            banana2_api_url = str(banana2_api[0]) if banana2_api[0] else ""
                        if not banana2_api_key:
                            banana2_api_key = str(banana2_api[1]) if banana2_api[1] else ""
                    elif len(banana2_api) == 1:
                        # 只有一个值，优先当作 URL 使用
                        if not banana2_api_url:
                            banana2_api_url = str(banana2_api[0]) if banana2_api[0] else ""
                elif isinstance(banana2_api, str):
                    # 如果是字符串，且看起来像 URL，则当作 URL 使用
                    if banana2_api.startswith("http") and not banana2_api_url:
                        banana2_api_url = banana2_api
            
            # 收集所有输入图像
            images = [image_1, image_2, image_3, image_4, image_5, image_6, image_7,
                     image_8, image_9, image_10, image_11, image_12, image_13]
            images = [img for img in images if img is not None]
            
            # 构建系统提示词
            system_prompt = self._build_system_prompt()
            
            # 构建用户提示词
            image_count = len(images)
            user_prompt = f"""请将以下内容改写成专业的Banana2图生图提示词：

{input_text.strip()}

要求：
1. 提示词必须为英文
2. 长度控制在200-500字
3. 需要融合{image_count}张输入图像的特征
4. 确保符合Banana2的技术规范
5. 直接输出提示词，不要添加任何解释"""
            
            # 构建消息
            messages = [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ]
            
            # 调用大模型API生成提示词
            response_data = self._call_api(
                api_key=api_key,
                model=model,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens
            )
            
            # 提取提示词
            if "choices" in response_data and len(response_data["choices"]) > 0:
                prompt_text = response_data["choices"][0]["message"]["content"].strip()
            else:
                prompt_text = str(response_data)
            
            # 根据模式决定如何调用 Nano-banana /v1/images/generations
            # - img2img : 必须有参考图像，作为 image 数组提交
            # - text2img: 忽略参考图像，仅用提示词生成
            if banana2_mode not in ["img2img", "text2img"]:
                banana2_mode = "img2img"

            if banana2_mode == "img2img":
                if not images:
                    # img2img 模式下未提供参考图，直接返回错误占位
                    placeholder = self._create_placeholder_image()
                    err = "错误：当前模式为 img2img，但未提供任何输入图像，请至少连接一张参考图像后再尝试。"
                    return (placeholder, err, "")
                use_images = images
            else:
                # text2img 模式：不使用参考图像
                use_images = []

            output_image, image_url = self._call_banana2_api(
                prompt=prompt_text,
                images=use_images,
                api_url=banana2_api_url,
                api_key=banana2_api_key,
                fusion_strength=fusion_strength,
                banana2_model=banana2_model,
                response_format=banana2_response_format,
                image_quality=image_quality,
                aspect_ratio=aspect_ratio
            )
            if output_image is None:
                output_image = self._create_placeholder_image()
            
            return (output_image, prompt_text, image_url)
            
        except Exception as e:
            error_msg = f"生成融合图像失败: {str(e)}\n{traceback.format_exc()}"
            print(error_msg)
            placeholder = self._create_placeholder_image()
            return (placeholder, error_msg, "")


# 节点映射
NODE_CLASS_MAPPINGS = {
    "Banana2FusionNode": Banana2FusionNode,
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "Banana2FusionNode": "Banana2 图像融合生成",
}

