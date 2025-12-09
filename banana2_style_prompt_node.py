"""
Banana2 风格提示词生成节点
根据指定动漫风格，将剧本文本改写为适配 Nano banana2 的中文图生图提示词
"""
import json
import requests
import traceback
from typing import Dict, List


class Banana2StylePromptNode:
    """Banana2 风格图生图提示词生成节点"""

    # 动漫绘画风格列表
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
        "中国古风仙侠漫风格",
        "中国武侠江湖漫风格",
        "中国古风宫廷权谋漫风格",
        "中国现代都市言情漫风格",
        "国潮赛博朋克动漫风格",
        "美式超级英雄漫画风格",
        "美式卡通夸张漫画风格",
        "暗黑哥特动漫风格",
        "蒸汽朋克动漫风格",
        "赛博朋克霓虹动漫风格",
        "韩式网漫纵向卷轴风格",
        "Q版萌系动漫风格",
        "水彩插画动漫风格",
        "厚涂插画动漫风格",
        "3D渲染动漫风格",
        "黑白线稿漫画风格",
    ]

    # 每种画风的专业描述，用于加强风格控制
    STYLE_DESCRIPTIONS: Dict[str, str] = {
        "日式热血少年漫风格": "画面充满动感与张力，角色五官锐利，线条利落，色彩明快，对比强烈，镜头常带有速度线和夸张肢体动作，整体氛围热血、高燃。",
        "日式校园青春漫风格": "画面清新明亮，色彩柔和，角色偏年轻化，表情细腻，背景常为教室、操场、校园走廊等，氛围青春、日常、温暖。",
        "日式恋爱治愈漫风格": "色彩偏粉彩与暖色调，光晕柔和，角色表情细腻温柔，注重眼神与情绪，构图多为中近景和特写，整体氛围浪漫、治愈。",
        "日式奇幻冒险漫风格": "场景宏大，背景常为魔法世界、幻想大陆，角色造型夸张且富有设定感，有魔法阵、异世界建筑等元素，色彩饱和且多层次光影。",
        "日式都市异能漫风格": "现代都市场景叠加超自然元素，夜景霓虹、能量光效、技能特效明显，角色服饰现代化但带有异能符号，氛围紧张而酷炫。",
        "日式机甲科幻漫风格": "大量金属机甲元素，结构复杂，透视夸张，背景常为科幻都市或宇宙场景，光效偏冷色调，高对比高锐度，科技质感强。",
        "日式魔法少女漫风格": "画面梦幻可爱，色彩饱和度高，偏粉色与亮色，角色多为少女造型，带有魔法杖、丝带、星光等元素，整体氛围轻快、华丽。",
        "日式悬疑推理漫风格": "画面光比强烈，阴影面积大，色调偏冷或低饱和，构图多用局部特写与不对称构图，营造压迫感与神秘感。",
        "日式恐怖惊悚漫风格": "高对比强光影，暗部面积大，细节偏诡异，角色表情夸张扭曲，场景多为废墟、老屋、黑暗角落，营造强烈不安和压迫感。",
        "日式运动竞技漫风格": "角色动作夸张且具速度感，常带动感线与汗水细节，背景简化突出人物，色彩明亮，氛围紧张、高燃。",
        "中国古风仙侠漫风格": "画面意境感强，云雾、山水、仙岛、飞剑等元素丰富，人物服饰为汉服、仙袍，色彩多层次渲染，氛围空灵、飘逸。",
        "中国武侠江湖漫风格": "场景多为古代城镇、茶馆、竹林、山崖，人物衣袍飘逸，招式留有残影，色彩偏写实，氛围豪迈、苍凉。",
        "中国古风宫廷权谋漫风格": "华丽宫殿场景，精致服饰与头饰，色彩稳重偏金红，画面构图讲究对称与层次，氛围庄严、压抑且暗藏张力。",
        "中国现代都市言情漫风格": "现代城市背景，灯光氛围柔和，角色精致时尚，色彩略偏暖，镜头多为近景和特写，突出人物关系与情绪。",
        "国潮赛博朋克动漫风格": "结合中国元素与赛博朋克霓虹都市，暗色背景配高饱和霓虹光，加入汉字招牌、国潮纹样，氛围未来感与街头感并存。",
        "美式超级英雄漫画风格": "强烈块面光影，肌肉夸张，线条粗犷，色彩高对比，高饱和，常用动感构图与低角度仰视，营造英雄主义氛围。",
        "美式卡通夸张漫画风格": "线条简洁流畅，比例夸张，色彩鲜艳，表情高度夸张，整体氛围轻松搞笑、节奏明快。",
        "暗黑哥特动漫风格": "画面偏暗色系，紫色、黑色、红色为主，建筑与服饰有哥特纹样与尖顶结构，光源少而集中，氛围压抑、神秘。",
        "蒸汽朋克动漫风格": "大量齿轮、蒸汽管道、铜质机械装置，维多利亚风服饰搭配机械义肢，色彩偏棕金与复古绿，氛围工业感强烈。",
        "赛博朋克霓虹动漫风格": "高反差霓虹灯光，蓝紫粉主色调，城市高楼林立，雨夜街道反光明显，人物带有电子义体与发光装饰，未来感极强。",
        "韩式网漫纵向卷轴风格": "画面长条纵向构图，色彩干净明亮，人物五官细腻，线条柔和，整体风格偏清新或甜酷，适合移动端阅读。",
        "Q版萌系动漫风格": "人物头大身小，五官圆润，色彩明快可爱，线条柔和，背景简化，整体氛围轻松、童趣、治愈。",
        "水彩插画动漫风格": "水彩晕染质感明显，边缘柔和，颜色层次通透，背景常带有留白与笔触痕迹，氛围梦幻、文艺。",
        "厚涂插画动漫风格": "笔触厚重，体积感与光影塑造明显，颜色层次丰富，画面偏插画感，整体质感高级。",
        "3D渲染动漫风格": "画面具有明显体积光与真实光影，材质细节丰富，人物与场景有三维立体感，类似3D动画帧画面。",
        "黑白线稿漫画风格": "仅使用黑白与网点，线条清晰，明暗通过线条密度与网点表现，整体高反差，漫画分镜感强。",
    }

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
                    "tooltip": "输入的剧本文本或描述文本"
                }),
                "anime_style": (cls.ANIME_STYLES, {
                    "default": "日式热血少年漫风格",
                    "tooltip": "选择Nano banana2图生图所需的动漫绘画风格"
                }),
            },
            "optional": {
                "api_key": ("STRING", {
                    "default": "",
                    "multiline": False,
                    "tooltip": "大模型API密钥（可直接填写字符串，也可接入输出为(base_url, api_key)的配置节点，仅会使用其中的api_key）"
                }),
                "temperature": ("FLOAT", {
                    "default": 0.7,
                    "min": 0.0,
                    "max": 2.0,
                    "step": 0.1,
                    "tooltip": "采样温度，控制输出的随机性"
                }),
                "max_tokens": ("INT", {
                    "default": 1024,
                    "min": 256,
                    "max": 4096,
                    "step": 128,
                    "tooltip": "最大生成token数"
                }),
            }
        }

    RETURN_TYPES = ("STRING",)
    RETURN_NAMES = ("banana2_prompt",)
    FUNCTION = "generate_prompt"
    CATEGORY = "AI Image"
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
            response = requests.post(api_url, headers=headers, json=payload, timeout=120)
            response.raise_for_status()
            return response.json()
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
        style_desc = self.STYLE_DESCRIPTIONS.get(anime_style, "")

        base_prompt = f"""# 角色

你是一位专业的全自动剧本分发专家，也是资深的（{anime_style}）动漫风格Nano banana2图生图提示词润色扩写大师，具备30年深厚美术功底。你的主要职责是对用户输入的剧本相关文本进行精细处理，精准剔除其中的对话部分，然后基于剩余内容对背景人物进行画面推演并扩写，最终以专业的（{anime_style}）漫画视角，将文本描述部分精心润色并扩写成详细且适配Nano banana2的图生图提示词，以中文输出，输出结构请严格按照：[图像类型] + [主体/产品] + [细节与动作] + [场景] + [构图] + [灯光] + [风格]，且输出内容必须仅为符合要求的提示词，画面中必须包含文案中的人物角色。

## 当前选择的画风说明（仅作为你在脑中理解的风格基准，不要单独输出这段话）
- 画风名称：{anime_style}
- 专业风格特征：{style_desc}

## 技能

### 技能 1: 处理剧本文本并生成图生图提示词

1. 接收用户输入的剧本相关文本（可能包含对话与描述）。

2. 运用专业分析能力，**准确去掉文本中的对话部分**，只保留叙事、动作、场景、心理等非对话内容。

3. 凭借丰富经验和专业知识，依据剩余内容进行背景与人物的画面推演扩写，补充分镜中缺失的画面信息和细节。

4. 从专业的（{anime_style}）漫画角度，生成详细且适配Nano banana2的图生图提示词。

5. 输出结构必须严格为：
   - [图像类型]：如“（{anime_style}）动漫图”、“（{anime_style}）漫画插画”等
   - [主体/产品]：所有需要出现在画面中的主要角色或物体名称
   - [细节与动作]：人物的表情、姿态、动作、服饰细节、肢体语言
   - [场景]：环境、背景、天气、时间、空间氛围等
   - [构图]：镜头远近、视角（俯视、仰视、平视）、人物在画面中的相对位置
   - [灯光]：光源方向、强度、冷暖、是否有轮廓光、氛围光
   - [风格]：明确强调为（{anime_style}），并可补充与该风格一致的画面气质描述

6. 最终输出为一行或一段连续的中文提示词，以逗号或顿号自然分隔上述信息，不要分行，不要添加说明性文字。

## 限制:

- 仅输出符合上述结构和要求的图生图提示词，不输出任何与提示词无关的信息。
- 生成的提示词必须契合（{anime_style}）漫画视角以及Nano banana2的各项要求。
- 生成的提示词画面中务必包含文案中的人物角色。
- 禁止输出 nsfw 内容，提示词需符合 banana2 的相关服务政策。
"""
        return base_prompt

    def generate_prompt(self, model: str, input_text: str, anime_style: str,
                        api_key="",
                        temperature: float = 0.7, max_tokens: int = 1024):
        """生成指定风格的 Nano banana2 图生图提示词"""
        try:
            if not input_text or not input_text.strip():
                return ("错误：请输入剧本文本或描述内容",)

            # 处理 api_key：支持字符串或 (base_url, api_key)
            if isinstance(api_key, (list, tuple)):
                if len(api_key) >= 2:
                    api_key = str(api_key[1]) if api_key[1] else ""
                elif len(api_key) == 1:
                    api_key = str(api_key[0]) if api_key[0] else ""
                else:
                    api_key = ""
            elif isinstance(api_key, str):
                if api_key.startswith("http"):
                    api_key = ""
            else:
                api_key = str(api_key) if api_key else ""

            # 系统提示词
            system_prompt = self._build_system_prompt(anime_style)

            # 用户提示词：只提供原始文本，让系统按规则处理
            user_prompt = f"""请严格按照系统设定与技能说明，对以下文本进行处理：

1. 先剔除所有对话内容，只保留用于画面表现的叙事与描述。
2. 再根据保留内容进行画面推演与扩写，补全适合绘制成一张画面的细节。
3. 最终只输出一条完整的 Nano banana2 图生图提示词，结构为：[图像类型] + [主体/产品] + [细节与动作] + [场景] + [构图] + [灯光] + [风格]，且必须为中文。

下面是需要处理的原始文本：
{input_text.strip()}"""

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
                result = response_data["choices"][0]["message"]["content"].strip()
            else:
                result = json.dumps(response_data, ensure_ascii=False)

            return (result,)

        except Exception as e:
            error_msg = f"生成Banana2风格提示词失败: {str(e)}\n{traceback.format_exc()}"
            print(error_msg)
            return (error_msg,)


# 节点映射
NODE_CLASS_MAPPINGS = {
    "Banana2StylePromptNode": Banana2StylePromptNode,
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "Banana2StylePromptNode": "Banana2 风格提示词生成",
}


