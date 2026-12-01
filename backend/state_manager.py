"""NPC状态管理器 - 定时批量更新NPC对话"""

import asyncio
from datetime import datetime
from typing import Dict, Optional
from batch_generator import get_batch_generator

class NPCStateManager:
    """NPC状态管理器
    
    功能:
    1. 定时批量生成NPC对话(降低API成本)
    2. 缓存当前NPC状态
    3. 提供状态查询接口
    """
    
    def __init__(self, update_interval: int = 30, enable_background_refresh: bool = False):
        """初始化状态管理器
        
        Args:
            update_interval: 更新间隔(秒),默认30秒
            enable_background_refresh: 是否在后台定时调用LLM刷新(云端默认关闭避免空转耗Token)
        """
        self.update_interval = update_interval
        self.enable_background_refresh = enable_background_refresh
        self.batch_generator = get_batch_generator()
        
        # 启动时立刻用预设台词初始化，确保冷启动 /ping 秒级就绪且 /npcs/status 非空
        self.current_dialogues: Dict[str, str] = self.batch_generator._get_preset_dialogues()
        self.last_update: Optional[datetime] = datetime.now()
        self.next_update_time: Optional[datetime] = datetime.now()
        
        # 后台任务
        self._update_task: Optional[asyncio.Task] = None
        self._running = False
        
        print(
            f"📊 NPC状态管理器初始化完成 (更新间隔: {update_interval}秒, "
            f"后台定时LLM刷新: {'开启' if enable_background_refresh else '按需触发'})"
        )
    
    async def start(self):
        """启动后台更新任务（不阻塞容器冷启动与 /ping 健康检查）"""
        if self._running:
            print("⚠️  状态管理器已在运行")
            return
        
        self._running = True
        if not self.enable_background_refresh:
            print("ℹ️  云端节能模式：启动跳过阻塞式批量LLM调用，可通过 POST /npcs/status/refresh 按需刷新")
            return

        print("🚀 启动NPC状态自动更新...")
        # 启动定时更新任务（放到后台，避免拖慢 /ping 探测）
        self._update_task = asyncio.create_task(self._auto_update_loop())
    
    async def stop(self):
        """停止后台更新任务"""
        if not self._running:
            return
        
        self._running = False
        
        if self._update_task:
            self._update_task.cancel()
            try:
                await self._update_task
            except asyncio.CancelledError:
                pass
        
        print("🛑 NPC状态自动更新已停止")
    
    async def _auto_update_loop(self):
        """自动更新循环"""
        while self._running:
            try:
                await self._update_npc_states()
                await asyncio.sleep(self.update_interval)
            except asyncio.CancelledError:
                break
            except Exception as e:
                print(f"❌ 自动更新失败: {e}")
                await asyncio.sleep(self.update_interval)
    
    async def _update_npc_states(self):
        """更新NPC状态"""
        try:
            print(f"\n🔄 [{datetime.now().strftime('%H:%M:%S')}] 开始批量更新NPC对话...")
            
            # 放到工作线程避免阻塞 FastAPI 事件循环
            new_dialogues = await asyncio.to_thread(self.batch_generator.generate_batch_dialogues)
            
            # 更新状态
            self.current_dialogues = new_dialogues
            self.last_update = datetime.now()
            self.next_update_time = datetime.now()
            
            # 打印更新结果
            print("📝 NPC对话已更新:")
            for npc_name, dialogue in new_dialogues.items():
                print(f"   - {npc_name}: {dialogue}")
            
        except Exception as e:
            print(f"❌ 更新NPC状态失败: {e}")
    
    def get_current_state(self) -> Dict:
        """获取当前状态"""
        # 计算下次更新倒计时
        if self.last_update:
            elapsed = (datetime.now() - self.last_update).total_seconds()
            next_update_in = max(0, int(self.update_interval - elapsed))
        else:
            next_update_in = self.update_interval
        
        return {
            "dialogues": self.current_dialogues,
            "last_update": self.last_update,
            "next_update_in": next_update_in
        }
    
    def get_npc_dialogue(self, npc_name: str) -> Optional[str]:
        """获取指定NPC的当前对话"""
        return self.current_dialogues.get(npc_name)
    
    async def force_update(self):
        """强制立即更新"""
        print("⚡ 强制更新NPC状态...")
        await self._update_npc_states()

# 全局单例
_state_manager = None

def get_state_manager(
    update_interval: int = 30,
    enable_background_refresh: bool = False
) -> NPCStateManager:
    """获取状态管理器单例"""
    global _state_manager
    if _state_manager is None:
        _state_manager = NPCStateManager(
            update_interval=update_interval,
            enable_background_refresh=enable_background_refresh
        )
    return _state_manager

