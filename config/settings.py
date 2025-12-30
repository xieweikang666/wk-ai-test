"""
配置管理模块
支持从 config.yml 文件和环境变量读取配置
优先级：环境变量 > config.yml > 默认值
"""
import os
import logging
from pathlib import Path
from typing import List, Optional, Dict, Any
from pydantic import Field
from dotenv import load_dotenv

# 加载环境变量
load_dotenv()

try:
    from pydantic_settings import BaseSettings
except ImportError:
    from pydantic import BaseSettings

try:
    import yaml
except ImportError:
    yaml = None
    logging.warning("PyYAML 未安装，将无法从 config.yml 读取配置")

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def load_yaml_config(config_path: str = "config.yml") -> Dict[str, Any]:
    """
    从 YAML 文件加载配置
    
    Args:
        config_path: 配置文件路径
        
    Returns:
        配置字典，如果文件不存在或解析失败返回空字典
    """
    if yaml is None:
        return {}
    
    config_file = Path(config_path)
    if not config_file.exists():
        logger.debug(f"配置文件 {config_path} 不存在，跳过YAML配置加载")
        return {}
    
    try:
        with open(config_file, 'r', encoding='utf-8') as f:
            config = yaml.safe_load(f)
            logger.info(f"成功加载配置文件: {config_path}")
            return config or {}
    except Exception as e:
        logger.warning(f"加载配置文件 {config_path} 失败: {e}")
        return {}


def get_config_value(yaml_config: Dict[str, Any], key_path: str, default: Any = None) -> Any:
    """
    从嵌套字典中获取配置值（支持点号路径，如 'ai.api_key'）
    
    Args:
        yaml_config: YAML配置字典
        key_path: 配置键路径，如 'ai.api_key'
        default: 默认值
        
    Returns:
        配置值
    """
    if not yaml_config:
        return default
    
    keys = key_path.split('.')
    value = yaml_config
    
    for key in keys:
        if not isinstance(value, dict):
            return default
        value = value.get(key)
        if value is None:
            return default
    
    return value


class Settings(BaseSettings):
    """应用配置
    
    配置加载优先级：
    1. 环境变量（最高优先级）
    2. config.yml 文件
    3. 默认值（最低优先级）
    """
    
    # LLM 配置（GPT-4o mini - 国内 API）
    # 注意：不要在代码中写死实际的 API 地址和密钥，仅作为占位符，真实值放在 config.yml 或环境变量中
    OPENAI_API_KEY: str = Field(default="", env="OPENAI_API_KEY")
    OPENAI_API_BASE: str = Field(default="", env="OPENAI_API_BASE")
    OPENAI_MODEL: str = Field(default="gpt-4o-mini", env="OPENAI_MODEL")
    
    # ClickHouse 配置（阿里云）
    CLICKHOUSE_ENABLE: bool = Field(default=True, env="CLICKHOUSE_ENABLE")
    CLICKHOUSE_DATABASE: str = Field(default="detect", env="CLICKHOUSE_DATABASE")
    CLICKHOUSE_USERNAME: str = Field(default="zcdn", env="CLICKHOUSE_USERNAME")
    CLICKHOUSE_PASSWORD: str = Field(default="", env="CLICKHOUSE_PASSWORD")
    CLICKHOUSE_TABLE_PING: str = Field(default="detect_ping_log", env="CLICKHOUSE_TABLE_PING")
    
    # 查询限制
    MAX_QUERY_ROWS: int = Field(default=1000000, env="MAX_QUERY_ROWS")
    
    # 静态文件目录
    STATIC_DIR: str = Field(default="static", env="STATIC_DIR")
    
    # 智能引擎配置
    ENABLE_INTELLIGENT_ENGINE: bool = Field(default=False, env="ENABLE_INTELLIGENT_ENGINE")
    ENABLE_QUALITY_CHECK: bool = Field(default=True, env="ENABLE_QUALITY_CHECK")
    INTELLIGENT_ENGINE_FALLBACK: bool = Field(default=True, env="INTELLIGENT_ENGINE_FALLBACK")
    
    def __init__(self, **kwargs):
        """初始化配置，从YAML文件加载配置值"""
        # 加载YAML配置
        yaml_config = load_yaml_config()
        
        # 如果环境变量未设置，尝试从YAML读取
        if not os.getenv("OPENAI_API_KEY"):
            api_key = get_config_value(yaml_config, "ai.api_key", "")
            if api_key:
                kwargs.setdefault("OPENAI_API_KEY", api_key)
        
        if not os.getenv("OPENAI_API_BASE"):
            api_base = get_config_value(yaml_config, "ai.api_base", "")
            if api_base:
                kwargs.setdefault("OPENAI_API_BASE", api_base)
        
        if not os.getenv("OPENAI_MODEL"):
            model = get_config_value(yaml_config, "ai.model", "gpt-4o-mini")
            if model:
                kwargs.setdefault("OPENAI_MODEL", model)
        
        # ClickHouse配置
        if not os.getenv("CLICKHOUSE_ENABLE"):
            enable = get_config_value(yaml_config, "database.enable", True)
            if enable is not None:
                kwargs.setdefault("CLICKHOUSE_ENABLE", enable)
        
        if not os.getenv("CLICKHOUSE_DATABASE"):
            database = get_config_value(yaml_config, "database.database", "detect")
            if database:
                kwargs.setdefault("CLICKHOUSE_DATABASE", database)
        
        if not os.getenv("CLICKHOUSE_USERNAME"):
            username = get_config_value(yaml_config, "database.username", "zcdn")
            if username:
                kwargs.setdefault("CLICKHOUSE_USERNAME", username)
        
        if not os.getenv("CLICKHOUSE_PASSWORD"):
            password = get_config_value(yaml_config, "database.password", "")
            if password:
                kwargs.setdefault("CLICKHOUSE_PASSWORD", password)
        
        if not os.getenv("CLICKHOUSE_TABLE_PING"):
            table_ping = get_config_value(yaml_config, "database.table_ping", "detect_ping_log")
            if table_ping:
                kwargs.setdefault("CLICKHOUSE_TABLE_PING", table_ping)
        
        # 应用配置
        if not os.getenv("MAX_QUERY_ROWS"):
            max_rows = get_config_value(yaml_config, "app.max_query_rows", 1000000)
            if max_rows is not None:
                kwargs.setdefault("MAX_QUERY_ROWS", max_rows)
        
        if not os.getenv("STATIC_DIR"):
            static_dir = get_config_value(yaml_config, "app.static_dir", "static")
            if static_dir:
                kwargs.setdefault("STATIC_DIR", static_dir)
        
        # 智能引擎配置
        if not os.getenv("ENABLE_INTELLIGENT_ENGINE"):
            enable_engine = get_config_value(yaml_config, "intelligent_engine.enable", False)
            if enable_engine is not None:
                kwargs.setdefault("ENABLE_INTELLIGENT_ENGINE", enable_engine)
        
        if not os.getenv("ENABLE_QUALITY_CHECK"):
            quality_check = get_config_value(yaml_config, "intelligent_engine.enable_quality_check", True)
            if quality_check is not None:
                kwargs.setdefault("ENABLE_QUALITY_CHECK", quality_check)
        
        if not os.getenv("INTELLIGENT_ENGINE_FALLBACK"):
            fallback = get_config_value(yaml_config, "intelligent_engine.fallback", True)
            if fallback is not None:
                kwargs.setdefault("INTELLIGENT_ENGINE_FALLBACK", fallback)
        
        super().__init__(**kwargs)
        
        # 保存YAML配置用于CLICKHOUSE_ADDRESSES属性（在super().__init__之后设置）
        object.__setattr__(self, '_yaml_config', yaml_config)
    
    @property
    def CLICKHOUSE_ADDRESSES(self) -> List[str]:
        """从环境变量或YAML配置解析地址列表"""
        # 优先从环境变量读取
        addresses_str = os.getenv("CLICKHOUSE_ADDRESSES")
        if addresses_str:
            return [addr.strip() for addr in addresses_str.split(",") if addr.strip()]
        
        # 从YAML配置读取
        yaml_config = getattr(self, '_yaml_config', {})
        addresses = get_config_value(yaml_config, "database.addresses", [])
        if addresses:
            if isinstance(addresses, list):
                return [str(addr).strip() for addr in addresses if addr]
            elif isinstance(addresses, str):
                return [addr.strip() for addr in addresses.split(",") if addr.strip()]
        
        # 默认值（本地或占位地址，避免泄露真实生产地址）
        return ["localhost:9000"]


def init_settings() -> Settings:
    """
    初始化配置并设置环境变量
    
    Returns:
        Settings 实例
    """
    settings = Settings()
    
    # 设置环境变量（用于 OpenAI SDK）
    if not settings.OPENAI_API_KEY:
        logger.warning("OPENAI_API_KEY 未设置")
        return settings
    
    if not settings.OPENAI_API_BASE:
        logger.warning("OPENAI_API_BASE 未设置")
        return settings
    
    os.environ["OPENAI_API_KEY"] = settings.OPENAI_API_KEY
    os.environ["OPENAI_API_BASE"] = settings.OPENAI_API_BASE
    
    logger.info(f"配置初始化完成，模型: {settings.OPENAI_MODEL}")
    return settings


# 全局配置实例
settings = init_settings()
