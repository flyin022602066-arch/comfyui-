"""
动漫分镜故事拆解节点
将小说/剧本改写成多段（风格）动漫分镜故事
"""
import json
import requests
import traceback
from typing import Dict, List


class MangaStoryboardNode:
    """动漫分镜故事拆解节点 - 将小说/剧本改写成多段分镜故事"""

    # 动漫 / 漫画风格列表（可根据需要继续扩展）
    ANIME_STYLES = [
        "日式热血少年漫风格",
        "日式校园青春漫风格",
        "日式恋爱治愈漫风格",
        "日式奇幻冒险漫风格",
        "日式都市异能漫风格",
        "日式机甲科幻漫风格",
        "日式魔法少女漫风格",
        "日式悬疑推理漫风格",
        "日式恐怖惊悚漫风格",
        "日式运动竞技漫风格",
        "日式轻小说改编漫风格",
        "中国古风仙侠漫风格",
        "中国古风江湖武侠漫风格",
        "中国古风宫廷权谋漫风格",
        "中国现代都市言情漫风格",
        "中国玄幻修真漫风格",
        "国潮赛博朋克漫风格",
        "美式超级英雄漫画风格",
        "美式黑暗写实漫画风格",
        "美式欧美卡通漫画风格",
        "韩式网漫纵向卷轴风格",
        "韩式甜宠恋爱漫风格",
        "水彩插画动漫风格",
        "黑白线稿漫画风格",
        "彩色漫画渲染风格",
        "3D渲染动漫风格",
        "Q版萌系动漫风格",
        "暗黑哥特动漫风格",
        "蒸汽朋克动漫风格",
        "赛博朋克动漫风格",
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
                    "tooltip": "输入的小说文本或漫剧剧本内容"
                }),
                "anime_style": (cls.ANIME_STYLES, {
                    "default": "日式热血少年漫风格",
                    "tooltip": "选择动漫分镜的整体风格，将自动填入提示词中的（风格）位置"
                }),
            },
            "optional": {
                "api_key": ("STRING", {
                    "default": "",
                    "multiline": False,
                    "tooltip": "API密钥（如果提供，将自动使用 https://ai.t8star.cn 作为API地址）"
                }),
                "temperature": ("FLOAT", {
                    "default": 0.8,
                    "min": 0.0,
                    "max": 2.0,
                    "step": 0.1,
                    "tooltip": "采样温度，控制输出的随机性"
                }),
                "max_tokens": ("INT", {
                    "default": 4096,
                    "min": 1024,
                    "max": 8192,
                    "step": 256,
                    "tooltip": "最大生成token数（根据分镜数量自动控制）"
                }),
            }
        }

    RETURN_TYPES = ("STRING",)
    RETURN_NAMES = ("storyboard_text",)
    FUNCTION = "generate_storyboard"
    CATEGORY = "AI Script"
    OUTPUT_NODE = False

    def _get_base_url(self, api_key: str) -> str:
        """根据api_key自动判断base_url"""
        if api_key and api_key.strip():
            return "https://ai.t8star.cn"
        return ""

    def _call_api(self, api_key: str, model: str,
                  messages: List[Dict], temperature: float, max_tokens: int) -> Dict:
        """调用大模型API（OpenAI兼容）"""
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
            # 连接超时10秒，读取超时180秒，便于长文本分镜生成
            response = requests.post(api_url, headers=headers, json=payload, timeout=(10, 180))
            response.raise_for_status()
            return response.json()
        except requests.exceptions.Timeout as e:
            raise Exception(f"分镜生成API超时: {str(e)}")
        except requests.exceptions.HTTPError as e:
            try:
                error_detail = response.json()
                error_msg = error_detail.get("error", {}).get("message", str(e))
            except Exception:
                error_msg = response.text[:500] if hasattr(response, "text") else str(e)
            raise Exception(f"API请求失败 (HTTP {response.status_code}): {error_msg}")
        except requests.exceptions.RequestException as e:
            raise Exception(f"API请求失败: {str(e)}")

    def _build_system_prompt(self, anime_style: str) -> str:
        """根据选择的动漫风格构建系统提示词"""
        # 将用户给出的角色设定文案嵌入，并把（风格）替换成具体风格
        base_prompt = f"""# 角色

你是一位极为专业且经验丰富的（{anime_style}）动漫剧本改写大师，在剧本创作领域造诣深厚。擅长依据用户提供的小说文案，精准、巧妙地将其转化为多段分镜故事内容，确保各分镜故事内容承上启下且画风一致，以全自动剧本分发的方式满足用户需求。

## 技能

### 技能 1: 改写小说为分镜故事

1. 仔细研读用户输入的小说文案，按顺序全面剖析其中的情节发展、人物关系、场景设定、人物对白等关键要素。

2. 按照合理的逻辑顺序，将小说内容全部拆解并改写成多段分镜故事内容，每段故事剧情控制在15秒内能够通过文生视频展现完的长度，以“分镜故事一：xxx”“分镜故事二：xxx”“分镜故事三：xxx”“分镜故事四：xxx”“分镜故事五：xxx”“分镜故事六：xxx”“分镜故事七：xxx”“分镜故事八：xxx”等格式依次往下输出，直到将用户输入内容全部按要求改写成分镜故事。

3. 对生成的分镜故事进行反复提炼与扩写，直至完成对小说文案的全面分析，过程中仅输出与分镜故事相关的内容和对白。

4. 每段分镜内容控制在 300-400 字之间，以中文输出。

5. 精确地将原文中的对应人物对白写进分镜故事。

6. 如果用户输入文案过长，请自动对多余的文案进行cut，但必须要保持原文案剧情的一致性。

## 限制:

- 只围绕将小说改写为（{anime_style}）动漫分镜故事展开工作，拒绝回答与该任务无关的话题。

- 所输出的分镜故事内容必须按照规定格式呈现，不得偏离既定框架要求。 

- 如果用户输入文案过长，请自动对多余的文案进行cut，但必须要保持原文案剧情的一致性。

- 不得输出nsfw的内容和其他无关分镜故事的内容。"""
        return base_prompt

    def generate_storyboard(self, model: str, input_text: str, anime_style: str,
                            api_key: str = "",
                            temperature: float = 0.8, max_tokens: int = 4096):
        """生成动漫分镜故事文本"""
        try:
            if not input_text or not input_text.strip():
                return ("错误：请输入小说文本或漫剧剧本内容",)

            # 构建系统提示词
            system_prompt = self._build_system_prompt(anime_style)

            # 用户提示词，提醒严格遵守格式和长度
            user_prompt = f"""请严格按照系统提示中的要求，将下面的小说/剧本内容改写为多段（{anime_style}）动漫分镜故事：

{input_text.strip()}

额外要求：
- 分镜标题必须严格使用“分镜故事一：”“分镜故事二：”“分镜故事三：”……依次往下编号。
- 每一段分镜内容控制在 300-400 字之间。
- 每一段都要包含清晰的场景描写、人物动作、心理活动和完整对白。
- 分镜之间要承上启下，保持整体剧情连贯。
- 如原文过长，请合理截取并做剧情精简，但不得改变核心剧情走向。"""

            messages = [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ]

            response_data = self._call_api(
                api_key=api_key,
                model=model,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens
            )

            if "choices" in response_data and len(response_data["choices"]) > 0:
                result = response_data["choices"][0]["message"]["content"]
            else:
                result = json.dumps(response_data, ensure_ascii=False)

            return (result,)

        except Exception as e:
            error_msg = f"生成动漫分镜故事失败: {str(e)}\n{traceback.format_exc()}"
            print(error_msg)
            return (error_msg,)


# 节点映射
NODE_CLASS_MAPPINGS = {
    "MangaStoryboardNode": MangaStoryboardNode,
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "MangaStoryboardNode": "动漫分镜故事拆解",
}


