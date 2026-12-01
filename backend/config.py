"""配置文件"""

import os
import sys
from getpass import getpass
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv

# 本地开发自动加载 backend/.env（容器环境中由 AgentArts 环境变量覆盖）
load_dotenv(Path(__file__).parent / ".env", override=False)

DEFAULT_LLM_MODEL_ID = "deepseek-v4.1-flash"
DEFAULT_LLM_BASE_URL = "https://api.modelarts-maas.com/openai/v1"


def _as_bool(value: Optional[str], default: bool = False) -> bool:
    if value is None:
        return default
    return value.strip().lower() in ("1", "true", "yes", "on")


class Settings:
    """应用配置"""

    # API配置（AgentArts 智能体运行时固定转发容器 8080 端口）
    API_TITLE = "赛博小镇 API (AgentArts Cloud)"
    API_VERSION = "1.1.0"
    API_HOST = os.getenv("API_HOST", "0.0.0.0")
    API_PORT = int(os.getenv("PORT", os.getenv("API_PORT", "8080")))

    # NPC配置（云端默认关闭定时后台刷 LLM，避免空闲持续消耗 MaaS Token）
    NPC_UPDATE_INTERVAL = int(os.getenv("NPC_UPDATE_INTERVAL", "30"))
    ENABLE_BACKGROUND_REFRESH = _as_bool(os.getenv("ENABLE_BACKGROUND_REFRESH"), default=False)

    # 容器内可写目录（AgentArts 沙箱中 /tmp 始终可写）
    MEMORY_DATA_DIR = os.getenv("MEMORY_DATA_DIR", str(Path(__file__).parent / "memory_data"))
    LOGS_DIR = os.getenv("LOGS_DIR", str(Path(__file__).parent / "logs"))

    # LLM配置（默认兼容华为云 MaaS OpenAI 接口）
    LLM_MODEL_ID: str = os.getenv("LLM_MODEL_ID", DEFAULT_LLM_MODEL_ID)
    LLM_API_KEY: Optional[str] = os.getenv("LLM_API_KEY")
    LLM_BASE_URL: str = os.getenv("LLM_BASE_URL", DEFAULT_LLM_BASE_URL)

    # CORS配置
    CORS_ORIGINS = ["*"]

    @classmethod
    def reload_from_env(cls):
        """从环境变量同步最新配置"""
        cls.API_HOST = os.getenv("API_HOST", "0.0.0.0")
        cls.API_PORT = int(os.getenv("PORT", os.getenv("API_PORT", "8080")))
        cls.NPC_UPDATE_INTERVAL = int(os.getenv("NPC_UPDATE_INTERVAL", "30"))
        cls.ENABLE_BACKGROUND_REFRESH = _as_bool(os.getenv("ENABLE_BACKGROUND_REFRESH"), default=False)
        cls.MEMORY_DATA_DIR = os.getenv("MEMORY_DATA_DIR", str(Path(__file__).parent / "memory_data"))
        cls.LOGS_DIR = os.getenv("LOGS_DIR", str(Path(__file__).parent / "logs"))
        cls.LLM_MODEL_ID = os.getenv("LLM_MODEL_ID", DEFAULT_LLM_MODEL_ID)
        cls.LLM_API_KEY = os.getenv("LLM_API_KEY")
        cls.LLM_BASE_URL = os.getenv("LLM_BASE_URL", DEFAULT_LLM_BASE_URL)

    @classmethod
    def configure_interactively(cls):
        """仅在手动开启 INTERACTIVE_CONFIG=true 且处于交互终端时提示输入"""
        if not _as_bool(os.getenv("INTERACTIVE_CONFIG"), default=False):
            cls.reload_from_env()
            return
        if not sys.stdin.isatty():
            cls.reload_from_env()
            return

        print("请输入LLM配置（API密钥输入时不会显示，也不会保存到文件）")
        api_key = getpass("LLM_API_KEY（留空则使用模拟模式）: ").strip()
        model_id = input(f"LLM_MODEL_ID [{cls.LLM_MODEL_ID}]: ").strip()
        base_url = input(f"LLM_BASE_URL [{cls.LLM_BASE_URL}]: ").strip()

        cls.LLM_API_KEY = api_key or None
        cls.LLM_MODEL_ID = model_id or cls.LLM_MODEL_ID
        cls.LLM_BASE_URL = base_url or cls.LLM_BASE_URL

        if cls.LLM_API_KEY:
            os.environ["LLM_API_KEY"] = cls.LLM_API_KEY
        else:
            os.environ.pop("LLM_API_KEY", None)
        os.environ["LLM_MODEL_ID"] = cls.LLM_MODEL_ID
        os.environ["LLM_BASE_URL"] = cls.LLM_BASE_URL

    @classmethod
    def clear_runtime_config(cls):
        """仅在交互式手动输入模式下清理临时密钥，容器环境变量模式不清理"""
        if not _as_bool(os.getenv("INTERACTIVE_CONFIG"), default=False):
            return
        for key in ("LLM_API_KEY", "LLM_MODEL_ID", "LLM_BASE_URL"):
            os.environ.pop(key, None)

        cls.LLM_API_KEY = None
        cls.LLM_MODEL_ID = DEFAULT_LLM_MODEL_ID
        cls.LLM_BASE_URL = DEFAULT_LLM_BASE_URL

    @classmethod
    def validate(cls):
        """验证配置"""
        cls.reload_from_env()
        if not cls.LLM_API_KEY:
            print("⚠️  未配置 LLM_API_KEY，将使用模拟模式")
            return False

        print("✅ LLM配置:")
        print(f"   模型: {cls.LLM_MODEL_ID}")
        print(f"   服务地址: {cls.LLM_BASE_URL}")
        return True


settings = Settings()
