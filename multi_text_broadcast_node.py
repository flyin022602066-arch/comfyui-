"""
8路文本并发分发节点
支持8个文本输入框，同时输出到8个输出端，实现多并发同步执行
"""


class MultiTextBroadcastNode:
    """
    8路文本并发分发节点：
    - 8个文本输入框（在节点面板中）
    - 8个输出端口，每个输入对应一个输出
    - 节点内部实现指令分发，将8个输入同步输出
    - 支持下游节点并发执行API功能
    """
    
    def __init__(self):
        pass
    
    @classmethod
    def INPUT_TYPES(cls):
        """定义节点输入端口 - 8个文本输入框"""
        inputs = {
            "required": {}
        }
        
        # 动态添加8个文本输入框
        for i in range(1, 9):
            inputs["required"][f"input_text_{i}"] = ("STRING", {
                "multiline": True,
                "default": "",
                "tooltip": f"输入文本 {i}，将直接输出到对应的输出端口"
            })
        
        return inputs
    
    RETURN_TYPES = tuple(["STRING"] * 8)  # 8个输出端口，都是STRING类型
    RETURN_NAMES = tuple([f"output_text_{i}" for i in range(1, 9)])  # 输出端口名称
    FUNCTION = "broadcast"
    CATEGORY = "AI Chat"
    OUTPUT_NODE = False
    DESCRIPTION = "8路文本并发分发节点：将8个文本输入分别输出到8个输出端，支持下游节点并发执行"
    
    def broadcast(self, **kwargs):
        """
        核心逻辑：将8个输入文本直接分发到8个输出端口
        实现多并发同步输出，让下游节点能够同时执行API功能
        """
        # 提取8个输入文本
        output_texts = []
        for i in range(1, 9):
            input_text = kwargs.get(f"input_text_{i}", "")
            # 确保输出是字符串类型
            output_texts.append(str(input_text) if input_text is not None else "")
        
        # 返回8个输出，实现并发分发
        return tuple(output_texts)


# 节点映射（供 __init__.py 聚合）
NODE_CLASS_MAPPINGS = {
    "MultiTextBroadcastNode": MultiTextBroadcastNode,
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "MultiTextBroadcastNode": "8路文本并发分发节点",
}

