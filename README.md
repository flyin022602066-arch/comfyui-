# ComfyUI API Chat节点

支持连接GPT、Gemini等大模型API的ComfyUI节点，支持结构化输出和上下文历史管理。

## 功能特性

- ✅ 支持OpenAI兼容API（GPT系列）
- ✅ 支持Google Gemini API
- ✅ 支持自定义模型名称
- ✅ 支持系统指令设置
- ✅ 支持上下文历史管理（多轮对话）
- ✅ 支持结构化输出（JSON Schema）
- ✅ 支持温度、最大token数等参数调节

## 安装

1. 将本节点文件夹放置到ComfyUI的`custom_nodes`目录下
2. 安装依赖：
```bash
pip install requests
# 如果使用Gemini，还需要：
pip install google-generativeai
```

## 节点说明

### Chat (GPT/Gemini) 节点

主要的聊天节点，用于调用大模型API。

#### 输入参数

**必需参数：**
- `model`: 模型名称（字符串）
  - OpenAI模型示例：`gpt-4o-2024-08-06`, `gpt-4-turbo`, `gpt-3.5-turbo`
  - Gemini模型示例：`gemini-1.5-flash`, `gemini-1.5-pro`
- `system_prompt`: 系统指令（多行文本）
  - 用于设定AI的行为规则和角色
- `user_prompt`: 用户提示词（多行文本）
  - 用户输入的问题或指令

**可选参数：**
- `api_key`: API密钥（字符串）
  - 留空则尝试从环境变量读取
- `base_url`: API基础URL（字符串）
  - OpenAI: `https://api.openai.com/v1` 或留空
  - 其他兼容API: 例如 `https://api.example.com/v1`
- `context_history`: 上下文历史（从其他节点连接）
  - 用于多轮对话，保持对话上下文
- `temperature`: 采样温度（0.0-2.0，默认1.0）
  - 控制输出的随机性
- `max_tokens`: 最大生成token数（1-8192，默认2048）
- `response_format`: 响应格式（JSON字符串）
  - 支持JSON Schema格式，用于结构化输出

#### 输出

- `response`: 模型生成的响应文本
- `context_history`: 更新后的上下文历史（可连接到下一个节点）

### Context History Init 节点

初始化空的上下文历史，用于开始新的对话。

#### 输出

- `context_history`: 空的上下文历史对象

## 使用示例

### 基础使用

1. 添加 `Chat (GPT/Gemini)` 节点
2. 设置模型名称（如：`gpt-4o-2024-08-06`）
3. 输入系统指令和用户提示词
4. 输入API密钥和Base URL（如需要）
5. 运行节点获取响应

### 多轮对话

1. 添加 `Context History Init` 节点初始化历史
2. 将历史输出连接到第一个 `Chat` 节点的 `context_history` 输入
3. 将第一个 `Chat` 节点的 `context_history` 输出连接到第二个 `Chat` 节点的 `context_history` 输入
4. 依次连接，实现多轮对话

### 结构化输出

在 `response_format` 中输入JSON格式的响应格式定义，例如：

```json
{
  "type": "json_schema",
  "json_schema": {
    "name": "math_reasoning",
    "schema": {
      "type": "object",
      "properties": {
        "steps": {
          "type": "array",
          "items": {
            "type": "object",
            "properties": {
              "explanation": {"type": "string"},
              "output": {"type": "string"}
            }
          }
        },
        "final_answer": {"type": "string"}
      },
      "required": ["steps", "final_answer"]
    },
    "strict": true
  }
}
```

## API配置

### OpenAI API

- Base URL: `https://api.openai.com/v1` 或留空
- API Key: 从OpenAI获取

### Gemini API

- Base URL: 留空（使用Gemini SDK）
- API Key: 从Google AI Studio获取
- 模型名称需包含 "gemini" 关键字

### 其他兼容API

- Base URL: 您的API服务地址，例如 `https://api.example.com/v1`
- API Key: 您的API密钥
- 确保API兼容OpenAI Chat Completions格式

## 注意事项

1. API密钥安全：建议使用环境变量或ComfyUI的配置系统存储密钥
2. 上下文历史限制：默认保留最近20轮对话，避免token超限
3. Gemini API需要安装 `google-generativeai` 库
4. 结构化输出功能需要模型支持（如GPT-4o等）

## 故障排除

- **API请求失败**：检查API密钥和Base URL是否正确
- **Gemini导入错误**：运行 `pip install google-generativeai`
- **上下文历史不工作**：确保正确连接了 `context_history` 输入输出
- **结构化输出无效**：检查JSON格式是否正确，模型是否支持该功能

## 许可证

MIT License

