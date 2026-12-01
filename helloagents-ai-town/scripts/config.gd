# 赛博小镇 - 全局配置（支持本地 8080 与 华为云 AgentArts 云端运行时一键切换）
extends Node

# ==================== API配置 ====================
# 默认本地地址（也可在 res://cloud_config.cfg 中开启云端 AgentArts，避免把 API Key 提交到 Git）
var USE_CLOUD_AGENTARTS: bool = false
var LOCAL_BASE_URL: String = "http://localhost:8080"
# 云端格式示例: "https://<你的网关域名>.cn-southwest-2.huaweicloud-agentarts.com/runtimes/<运行时名称>/invocations"
var AGENTARTS_BASE_URL: String = ""
var AGENTARTS_API_KEY: String = ""
# AgentArts 必填会话头（同一 session_id 路由到同一个沙箱实例，保留本次对话记忆与好感度）
var AGENTARTS_SESSION_ID: String = "ai-town-demo-session-001"

var API_BASE_URL: String = LOCAL_BASE_URL
var API_CHAT: String = API_BASE_URL + "/chat"
var API_NPCS: String = API_BASE_URL + "/npcs"
var API_NPC_STATUS: String = API_BASE_URL + "/npcs/status"

const CLOUD_CONFIG_PATH = "res://cloud_config.cfg"

func _ready() -> void:
	_load_cloud_config()
	_refresh_endpoints()

func _load_cloud_config() -> void:
	var cfg = ConfigFile.new()
	if cfg.load(CLOUD_CONFIG_PATH) == OK:
		USE_CLOUD_AGENTARTS = cfg.get_value("agentarts", "use_cloud", USE_CLOUD_AGENTARTS)
		LOCAL_BASE_URL = cfg.get_value("agentarts", "local_base_url", LOCAL_BASE_URL)
		AGENTARTS_BASE_URL = cfg.get_value("agentarts", "base_url", AGENTARTS_BASE_URL)
		AGENTARTS_API_KEY = cfg.get_value("agentarts", "api_key", AGENTARTS_API_KEY)
		AGENTARTS_SESSION_ID = cfg.get_value("agentarts", "session_id", AGENTARTS_SESSION_ID)
		log_info("已加载外部云端配置: " + CLOUD_CONFIG_PATH)

func _refresh_endpoints() -> void:
	var base = AGENTARTS_BASE_URL if (USE_CLOUD_AGENTARTS and AGENTARTS_BASE_URL != "") else LOCAL_BASE_URL
	while base.ends_with("/"):
		base = base.substr(0, base.length() - 1)
	API_BASE_URL = base
	API_CHAT = API_BASE_URL + "/chat"
	API_NPCS = API_BASE_URL + "/npcs"
	API_NPC_STATUS = API_BASE_URL + "/npcs/status"
	log_info("当前 API 模式: %s -> %s" % ["华为云 AgentArts" if USE_CLOUD_AGENTARTS else "本地", API_BASE_URL])

func get_request_headers() -> PackedStringArray:
	var headers := PackedStringArray([
		"Content-Type: application/json",
		"X-Hw-Agentarts-Session-Id: " + AGENTARTS_SESSION_ID
	])
	if USE_CLOUD_AGENTARTS and AGENTARTS_API_KEY != "":
		var token = AGENTARTS_API_KEY
		if not token.begins_with("Bearer "):
			token = "Bearer " + token
		headers.append("Authorization: " + token)
	return headers

# ==================== NPC配置 ====================
const NPC_NAMES = ["张三", "李四", "王五"]
const NPC_TITLES = {
	"张三": "Python工程师",
	"李四": "产品经理",
	"王五": "UI设计师"
}

# ==================== 游戏配置 ====================
const PLAYER_SPEED = 200.0  # 玩家移动速度
const INTERACTION_DISTANCE = 80.0  # 交互距离
const NPC_STATUS_UPDATE_INTERVAL = 30.0  # NPC状态更新间隔(秒)

# ==================== UI配置 ====================
const DIALOGUE_FADE_TIME = 0.3  # 对话框淡入淡出时间
const NPC_LABEL_OFFSET = Vector2(0, -60)  # NPC名字标签偏移

# ==================== 调试配置 ====================
const DEBUG_MODE = true  # 调试模式
const SHOW_INTERACTION_RANGE = true  # 显示交互范围

# ==================== 工具函数 ====================
func log_info(message: String) -> void:
	if DEBUG_MODE:
		print("[INFO] ", message)

func log_error(message: String) -> void:
	print("[ERROR] ", message)

func log_api(endpoint: String, data: Dictionary) -> void:
	if DEBUG_MODE:
		print("[API] ", endpoint, " -> ", JSON.stringify(data))
