"""
Sora2 分镜脚本生成节点
将小说/剧本改写成专业的Sora2视频生成提示词
"""
import json
import requests
import traceback
from typing import Optional, Dict, List


class Sora2ScriptNode:
    """Sora2分镜脚本生成节点 - 将小说/剧本改写成专业分镜脚本"""
    
    # 常见漫剧风格列表
    MANGA_STYLES = [
        "日式漫画风格",
        "美式漫画风格",
        "韩式网漫风格",
        "中国风漫画",
        "赛博朋克风格",
        "蒸汽朋克风格",
        "奇幻冒险风格",
        "科幻未来风格",
        "校园青春风格",
        "都市现代风格",
        "古风仙侠风格",
        "悬疑推理风格",
        "浪漫爱情风格",
        "热血战斗风格",
        "治愈温馨风格",
        "暗黑哥特风格",
        "水彩插画风格",
        "黑白线稿风格",
        "彩色漫画风格",
        "3D渲染风格"
    ]
    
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
                "manga_style": (cls.MANGA_STYLES, {
                    "default": "日式漫画风格",
                    "tooltip": "选择漫剧风格类型"
                }),
            },
            "optional": {
                "api_key": ("STRING", {
                    "default": "",
                    "multiline": False,
                    "tooltip": "API密钥（如果提供，将自动使用 https://ai.t8star.cn 作为API地址）"
                }),
                "temperature": ("FLOAT", {
                    "default": 0.7,
                    "min": 0.0,
                    "max": 2.0,
                    "step": 0.1,
                    "tooltip": "采样温度，控制输出的随机性"
                }),
                "max_tokens": ("INT", {
                    "default": 4096,
                    "min": 512,
                    "max": 8192,
                    "step": 256,
                    "tooltip": "最大生成token数"
                }),
                "scene_count": ("INT", {
                    "default": 10,
                    "min": 1,
                    "max": 50,
                    "step": 1,
                    "tooltip": "生成的分镜数量"
                }),
            }
        }
    
    RETURN_TYPES = ("STRING",)
    RETURN_NAMES = ("sora2_prompt",)
    FUNCTION = "generate_script"
    CATEGORY = "AI Script"
    OUTPUT_NODE = False
    
    def _get_base_url(self, api_key: str) -> str:
        """根据api_key自动判断base_url"""
        # 如果提供了api_key，使用https://ai.t8star.cn
        if api_key and api_key.strip():
            return "https://ai.t8star.cn"
        return ""
    
    def _call_api(self, api_key: str, model: str, 
                  messages: List[Dict], temperature: float, max_tokens: int) -> Dict:
        """调用API"""
        # 根据api_key自动获取base_url
        base_url = self._get_base_url(api_key)
        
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
    
    def _build_system_prompt(self, manga_style: str, scene_count: int) -> str:
        """构建系统提示词"""
        return f"""你是一位专业的视频分镜脚本编写专家，专门为Sora2视频生成模型编写高质量的分镜脚本。

## 任务要求
1. 将输入的小说文本或剧本改写成专业的Sora2视频生成分镜脚本
2. 风格要求：{manga_style}
3. 生成约{scene_count}个分镜场景

## Sora2提示词规则
1. **格式要求**：
   - 每个分镜必须包含：场景编号、镜头类型、画面描述、动作描述、时长建议
   - 使用清晰的段落分隔每个分镜
   - 每个分镜的提示词长度控制在100-200字

2. **画面描述要求**：
   - 必须详细描述画面构图、角色位置、背景环境
   - 包含色彩、光影、氛围等视觉元素
   - 符合{manga_style}的视觉特征
   - 避免过于抽象的描述，要具体可执行

3. **动作描述要求**：
   - 清晰描述角色的动作、表情、姿态
   - 描述镜头运动（推拉摇移、特写、全景等）
   - 描述场景转换方式

4. **技术规范**：
   - 提示词必须为英文（Sora2要求）
   - 使用专业影视术语
   - 避免违反内容政策的内容
   - 确保提示词可以直接用于Sora2 API

5. **输出格式**：
```
SCENE 1: [场景名称]
Shot Type: [镜头类型]
Duration: [建议时长]s
Prompt: [英文提示词，详细描述画面、动作、风格]

SCENE 2: [场景名称]
...
```

## 注意事项
- 保持故事的连贯性和逻辑性
- 每个分镜都要有明确的视觉焦点
- 确保提示词符合Sora2的技术规范
- 风格要统一，符合{manga_style}特征"""
    
    def generate_script(self, model: str, input_text: str, manga_style: str,
                       api_key: str = "",
                       temperature: float = 0.7, max_tokens: int = 4096, scene_count: int = 10):
        """生成Sora2分镜脚本"""
        try:
            if not input_text or not input_text.strip():
                return ("错误：请输入小说文本或剧本内容",)
            
            # 构建系统提示词
            system_prompt = self._build_system_prompt(manga_style, scene_count)
            
            # 构建用户提示词
            user_prompt = f"""请将以下内容改写成专业的Sora2视频生成分镜脚本：

{input_text.strip()}

要求：
1. 生成约{scene_count}个分镜场景
2. 风格：{manga_style}
3. 每个分镜都要有详细的画面描述和动作描述
4. 所有提示词必须为英文
5. 确保符合Sora2的技术规范"""
            
            # 构建消息
            messages = [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ]
            
            # 调用API
            response_data = self._call_api(
                api_key=api_key,
                model=model,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens
            )
            
            # 提取响应内容
            if "choices" in response_data and len(response_data["choices"]) > 0:
                result = response_data["choices"][0]["message"]["content"]
            else:
                result = str(response_data)
            
            return (result,)
            
        except Exception as e:
            error_msg = f"生成分镜脚本失败: {str(e)}\n{traceback.format_exc()}"
            print(error_msg)
            return (error_msg,)


# 节点映射
NODE_CLASS_MAPPINGS = {
    "Sora2ScriptNode": Sora2ScriptNode,
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "Sora2ScriptNode": "Sora2 分镜脚本生成",
}

