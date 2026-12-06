import inspect
import json
import logging
import os
from pathlib import Path
from typing import Any, Callable, Dict, Generator, List, Optional
from dotenv import load_dotenv
from openai import OpenAI

logger = logging.getLogger(__name__)


def _load_env_files() -> None:
    """Load .env from common project locations before reading provider keys."""
    candidates = [
        Path.cwd() / ".env",
        Path(__file__).resolve().parents[2] / ".env",
        Path(__file__).resolve().parents[1] / ".env",
    ]
    for path in candidates:
        if path.exists():
            load_dotenv(path, override=False)


_load_env_files()

# # WanQing 模型 ID 映射
# WANQING_MODEL_ID_MAP = {
#     'claude-4-sonnet': 'app-howejj-1754308237798253446',
#     'claude-4.5-sonnet': 'app-lcv5h0-1768531025728238284',
#     'gemini-2.5-flash': 'app-efeghv-1756386872976559161',
#     'gemini-2.5-pro': 'app-yop6a9-1756386979360888484',
#     'gpt-4o': 'app-4w0q1j-1756387195836995863',
#     'kimi-k2-instruct': 'app-gg804h-1756387270454327613',
#     'qwen3': 'app-benswb-1756387103774007738',
#     'claude-4-sonnet-public': 'app-pw7ri6-1753428883373131839',
#     'staging': 'app-ygppb1-1755497583881759099',
#     'message-compact': 'app-q64zyv-1762783703826199540',
#     'Qwen-VL-Max': 'app-xwr8tv-1768481168754368505',
#     'Gemini-3-Flash-Preview': 'app-1sve3f-1768292746112847746',
#     'GPT-5.2': 'app-1152jv-1768292886396718562',
#     "Grok4": 'app-mludio-1768292952598110306',
#     "Claude-Opus-4.6": 'app-ck1iaq-1771557657396809606',
#     "MiniMax-M25":'app-puckf9-1772787285399805387',
#     "Kimi-K25": 'app-mt36z6-1770726564614261807',
#     "sonnet-4.6":'app-dap759-1776242866367791192'
# }


# # WanQing API 配置
# WANQING_BASE_URL = "https://wanqing-api.corp.kuaishou.com/api/agent/v1/apps"
# WANQING_API_KEY = os.getenv('WANQING_API_KEY', 'tdvwngr9us4yn9nk707a67z0hdj3niq0gk9a')

# def get_wanqing_app_id(model_name: str) -> str:
#     """根据模型名称获取 WanQing App ID"""
#     return WANQING_MODEL_ID_MAP.get(model_name, WANQING_MODEL_ID_MAP.get('Claude-Opus-4.6', ''))


def create_client() -> OpenAI:
    """Create an OpenAI-compatible client."""
    api_key = os.environ.get("OPENAI_API_KEY", "")
    base_url = os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1")
    return OpenAI(api_key=api_key, base_url=base_url)

def _get_required_api_key(env_name: str, provider: str) -> str:
    api_key = os.getenv(env_name, "").strip()
    if not api_key or api_key.startswith("your_"):
        raise RuntimeError(
            f"Missing {env_name} for {provider}. "
            "Set it in .env or export it before starting the backend."
        )
    return api_key

# def query_wanqing_model(
#     messages: List[Dict[str, Any]],
#     model: str = '',
#     api_key: str = '',
#     timeout: float = 120.0
# ) -> Optional[Dict[str, Any]]:
#     """
#     通过 WanQing API 查询模型（使用 OpenAI 兼容接口）

#     Args:
#         messages: 消息列表
#         model: 模型名称（如 "claude-4-sonnet"），不传则使用默认
#         api_key: 暂未使用，保留参数兼容性
#         timeout: 请求超时时间

#     Returns:
#         响应字典或 None
#     """
#     model_name = model or _get_model()
#     app_id = get_wanqing_app_id(model_name)

#     try:
#         client = OpenAI(
#             base_url=WANQING_BASE_URL,
#             api_key=WANQING_API_KEY,
#         )

#         completion = client.chat.completions.create(
#             model=app_id,
#             messages=messages,
#         )

#         content = completion.choices[0].message.content
#         return {
#             'content': content,
#             'reasoning_details': None
#         }

#     except Exception as e:
#         print(f"Error querying WanQing model {model_name} (app_id: {app_id}): {e}")
#         return None


DEEPSEEK_BASE_URL = "https://api.deepseek.com"
DEEPSEEK_DEFAULT_MODEL = "deepseek-v4-pro"


def query_deepseek_model(
    messages: List[Dict],
    model: str = "",
    timeout: float = 120.0,
) -> Optional[Dict]:
    model_id = model or DEEPSEEK_DEFAULT_MODEL
    api_key = _get_required_api_key("DEEPSEEK_API_KEY", "DeepSeek")
    try:
        client = OpenAI(base_url=DEEPSEEK_BASE_URL, api_key=api_key, timeout=timeout)
        completion = client.chat.completions.create(model=model_id, messages=messages)
        return {"content": completion.choices[0].message.content, "reasoning_details": None}
    except Exception as e:
        logger.exception(
            "DeepSeek request failed: model_id=%s message_count=%s error_type=%s error=%s",
            model_id, len(messages), type(e).__name__, e,
        )
        return None

def _dump_openai_message(message: Any) -> Dict[str, Any]:
    """Convert an OpenAI SDK chat message object into API-compatible dict."""
    if hasattr(message, "model_dump"):
        return message.model_dump(exclude_none=True)
    if isinstance(message, dict):
        return {k: v for k, v in message.items() if v is not None}
    return {
        "role": getattr(message, "role", "assistant"),
        "content": getattr(message, "content", None),
    }


def _call_tool_handler(handler: Callable[..., Any], arguments: Dict[str, Any]) -> Any:
    """Call a local tool handler with JSON arguments."""
    result = handler(**arguments)
    if inspect.isawaitable(result):
        raise RuntimeError("agent_chat only supports synchronous tool handlers")
    return result


def agent_chat(
    messages: list[dict],
    system_prompt: str,
    tools: list[dict],
    tool_handlers: dict[str, Callable[..., Any]],
    model: str | None = None,
    api_key: str = '',
    max_turns: int = 4,
    max_tokens: int = 8192,
) -> str:
    """Run an OpenAI-compatible tool-calling loop against WanQing.

    Falls back to the caller when the provider rejects tools or returns no
    content. Tool handlers are local synchronous functions keyed by tool name.
    """
    model_name = model or _get_model()
    app_id = get_wanqing_app_id(model_name)
    conversation: list[dict] = [{"role": "system", "content": system_prompt}] + list(messages)

    try:
        client = OpenAI(
            base_url=WANQING_BASE_URL,
            api_key=api_key or WANQING_API_KEY,
        )

        for turn in range(max_turns):
            completion = client.chat.completions.create(
                model=app_id,
                messages=conversation,
                tools=tools,
                tool_choice="auto",
                max_tokens=max_tokens,
            )
            choice = completion.choices[0]
            message = choice.message
            tool_calls = getattr(message, "tool_calls", None) or []
            content = getattr(message, "content", None) or ""

            if not tool_calls:
                if content:
                    return content
                finish_reason = getattr(choice, "finish_reason", None)
                raise RuntimeError(f"Agent 模型返回空内容，finish_reason={finish_reason}")

            assistant_message = _dump_openai_message(message)
            if assistant_message.get("content") is None:
                assistant_message["content"] = ""
            conversation.append(assistant_message)

            for tool_call in tool_calls:
                function = getattr(tool_call, "function", None)
                name = getattr(function, "name", "")
                raw_args = getattr(function, "arguments", "") or "{}"
                try:
                    arguments = json.loads(raw_args)
                except json.JSONDecodeError:
                    arguments = {}

                handler = tool_handlers.get(name)
                if not handler:
                    tool_result = {"error": f"Unknown tool: {name}"}
                else:
                    try:
                        tool_result = _call_tool_handler(handler, arguments)
                    except Exception as exc:
                        tool_result = {"error": f"{type(exc).__name__}: {exc}"}

                conversation.append(
                    {
                        "role": "tool",
                        "tool_call_id": getattr(tool_call, "id", ""),
                        "name": name,
                        "content": json.dumps(tool_result, ensure_ascii=False),
                    }
                )

            print(f"[agent_chat] turn={turn + 1}, tool_calls={len(tool_calls)}")

        raise RuntimeError(f"Agent 超过最大工具调用轮数 max_turns={max_turns}")
    except Exception as e:
        print(f"[agent_chat] Error model={model_name} (app_id: {app_id}): {type(e).__name__}: {e}")
        raise


# OpenRouter 配置
OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"
OPENROUTER_API_KEY = os.getenv('OPENROUTER_API_KEY', '')
OPENROUTER_MODEL = os.getenv('OPENROUTER_MODEL', 'anthropic/claude-sonnet-4.6')


def query_openrouter_model(
    messages: List[Dict[str, str]],
    api_key: str = '',
    model: str = '',
    timeout: float = 90.0,
    max_tokens: int = 8192,
) -> Optional[Dict[str, Any]]:
    """
    通过 OpenRouter API 查询模型（使用 OpenAI 兼容接口）

    Args:
        messages: 消息列表
        api_key: OpenRouter API Key（优先使用，否则读取环境变量）
        model: 模型名称，如 "anthropic/claude-3.5-sonnet"（优先使用，否则读取环境变量）
        timeout: 请求超时时间
        max_tokens: 最大输出 token 数

    Returns:
        响应字典或 None
    """
    resolved_api_key = api_key or OPENROUTER_API_KEY
    resolved_model = model or OPENROUTER_MODEL

    try:
        client = OpenAI(
            base_url=OPENROUTER_BASE_URL,
            api_key=resolved_api_key,
        )

        completion = client.chat.completions.create(
            model=resolved_model,
            messages=messages,
            timeout=timeout,
            max_tokens=max_tokens,
        )

        content = completion.choices[0].message.content
        if not content:
            finish_reason = completion.choices[0].finish_reason
            print(f"[OpenRouter] Empty content, finish_reason={finish_reason}, model={resolved_model}")
        return {
            'content': content,
            'reasoning_details': None
        }

    except Exception as e:
        print(f"[OpenRouter] Error model={resolved_model}: {type(e).__name__}: {e}")
        return None


def _get_model() -> str:
    """Get the model name from env or use default."""
    # return os.environ.get("LLM_MODEL", "kimi-k2-5")
    return "Claude-Opus-4.6"


def stream_chat(
    messages: list[dict],
    system_prompt: str,
    model: str | None = None,
    api_key: str = '',
) -> Generator[str, None, None]:
    """Stream chat completions via OpenRouter API, yielding the full content as one chunk."""
    full_messages = [{"role": "system", "content": system_prompt}] + messages

    # result = query_openrouter_model(full_messages, api_key=api_key, model=model or '')
    # if result and result.get('content'):
    #     yield result['content']
    # print("[chat] OpenRouter returned empty, falling back to WanQing...")
    # result = query_wanqing_model(full_messages, model=model or '')
    result = query_deepseek_model(full_messages)
    content = (result or {}).get('content') or ""
    if content:
        yield content

def chat(
    messages: list[dict],
    system_prompt: str,
    model: str | None = None,
    api_key: str = '',
    max_tokens: int = 8192,
) -> str:
    """Non-streaming chat completion, returns full content string.
    Tries OpenRouter first, falls back to WanQing if it fails.
    Raises RuntimeError if both providers return empty."""
    full_messages = [{"role": "system", "content": system_prompt}] + messages

    # result = query_openrouter_model(full_messages, api_key=api_key, model=model or '', max_tokens=max_tokens)
    # content = (result or {}).get('content') or ""
    # if content:
    #     return content

    # Fallback to WanQing
    # print("[chat] OpenRouter returned empty, falling back to WanQing...")
    # result = query_wanqing_model(full_messages, model=model or '')
    result = query_deepseek_model(full_messages)
    content = (result or {}).get('content') or ""
    if content:
        return content

    raise RuntimeError("LLM 两个 provider 均返回空响应（可能超时、token 超限或 API 故障）")


async def async_chat(
    messages: list[dict],
    system_prompt: str,
    model: str | None = None,
    api_key: str = '',
    max_tokens: int = 8192,
) -> str:
    """Async wrapper around chat() — runs in a thread to avoid blocking the event loop."""
    import asyncio
    return await asyncio.to_thread(chat, messages, system_prompt, model, api_key, max_tokens)


async def async_agent_chat(
    messages: list[dict],
    system_prompt: str,
    tools: list[dict],
    tool_handlers: dict[str, Callable[..., Any]],
    model: str | None = None,
    api_key: str = '',
    max_turns: int = 4,
    max_tokens: int = 8192,
) -> str:
    """Async wrapper around agent_chat()."""
    import asyncio
    return await asyncio.to_thread(
        agent_chat,
        messages,
        system_prompt,
        tools,
        tool_handlers,
        model,
        api_key,
        max_turns,
        max_tokens,
    )
