import threading
from datetime import datetime
from typing import Callable, Optional

from src.utils.logger import get_logger


class HotkeyManager:
    _instance = None
    _initialized = False

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        if HotkeyManager._initialized:
            return
        HotkeyManager._initialized = True

        self.logger = get_logger()

        try:
            import keyboard
            self.keyboard = keyboard
            self._available = True
        except ImportError:
            self.logger.warning("keyboard 库未安装，全局快捷键功能不可用")
            self.logger.warning("请运行: pip install keyboard")
            self._available = False
            self.keyboard = None

        self._listening = False
        self._listener_thread: Optional[threading.Thread] = None
        self._hotkeys = {}

        self._on_exit_callback: Optional[Callable] = None
        self._on_pause_callback: Optional[Callable] = None
        self._on_resume_callback: Optional[Callable] = None
        self._on_status_callback: Optional[Callable] = None

        self._is_paused = False

    def is_available(self) -> bool:
        return self._available

    def set_on_exit(self, callback: Callable):
        self._on_exit_callback = callback

    def set_on_pause(self, callback: Callable):
        self._on_pause_callback = callback

    def set_on_resume(self, callback: Callable):
        self._on_resume_callback = callback

    def set_on_status(self, callback: Callable):
        self._on_status_callback = callback

    def _handle_emergency_exit(self):
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]
        print(f"\n{'='*70}")
        print(f"  [紧急终止] 检测到快捷键: Ctrl+Shift+Q")
        print(f"  [紧急终止] 时间: {timestamp}")
        print(f"{'='*70}")

        self.logger.critical("="*70)
        self.logger.critical("  [紧急终止] 检测到快捷键: Ctrl+Shift+Q")
        self.logger.critical(f"  [紧急终止] 时间: {timestamp}")
        self.logger.critical("="*70)

        if self._on_exit_callback:
            try:
                self._on_exit_callback()
            except Exception as e:
                self.logger.error(f"执行退出回调失败: {e}")

        self.stop_listening()

        self.logger.info("程序已终止")
        print("\n[紧急终止] 程序已终止")

        import os
        os._exit(0)

    def _handle_pause_resume(self):
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]

        if self._is_paused:
            print(f"\n{'='*70}")
            print(f"  [继续运行] 检测到快捷键: Ctrl+Shift+P")
            print(f"  [继续运行] 时间: {timestamp}")
            print(f"{'='*70}")

            self.logger.info("="*70)
            self.logger.info("  [继续运行] 检测到快捷键: Ctrl+Shift+P")
            self.logger.info(f"  [继续运行] 时间: {timestamp}")
            self.logger.info("="*70)

            self._is_paused = False
            if self._on_resume_callback:
                try:
                    self._on_resume_callback()
                except Exception as e:
                    self.logger.error(f"执行继续回调失败: {e}")
        else:
            print(f"\n{'='*70}")
            print(f"  [暂停运行] 检测到快捷键: Ctrl+Shift+P")
            print(f"  [暂停运行] 时间: {timestamp}")
            print(f"{'='*70}")

            self.logger.info("="*70)
            self.logger.info("  [暂停运行] 检测到快捷键: Ctrl+Shift+P")
            self.logger.info(f"  [暂停运行] 时间: {timestamp}")
            self.logger.info("="*70)

            self._is_paused = True
            if self._on_pause_callback:
                try:
                    self._on_pause_callback()
                except Exception as e:
                    self.logger.error(f"执行暂停回调失败: {e}")

    def _handle_show_status(self):
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]
        print(f"\n{'='*70}")
        print(f"  [状态查询] 检测到快捷键: Ctrl+Shift+I")
        print(f"  [状态查询] 时间: {timestamp}")
        print(f"{'='*70}")

        self.logger.info("="*70)
        self.logger.info("  [状态查询] 检测到快捷键: Ctrl+Shift+I")
        self.logger.info(f"  [状态查询] 时间: {timestamp}")
        self.logger.info("="*70)

        if self._on_status_callback:
            try:
                self._on_status_callback()
            except Exception as e:
                self.logger.error(f"执行状态查询回调失败: {e}")

    def start_listening(self):
        if not self._available:
            self.logger.warning("全局快捷键功能不可用（keyboard 库未安装）")
            return False

        if self._listening:
            self.logger.warning("快捷键监听已经在运行中")
            return True

        try:
            self.keyboard.add_hotkey(
                'ctrl+shift+q',
                self._handle_emergency_exit,
                suppress=False
            )
            self._hotkeys['ctrl+shift+q'] = '紧急终止程序'

            self.keyboard.add_hotkey(
                'ctrl+shift+p',
                self._handle_pause_resume,
                suppress=False
            )
            self._hotkeys['ctrl+shift+p'] = '暂停/继续轮询'

            self.keyboard.add_hotkey(
                'ctrl+shift+i',
                self._handle_show_status,
                suppress=False
            )
            self._hotkeys['ctrl+shift+i'] = '显示状态信息'

            self._listening = True

            self._listener_thread = threading.Thread(
                target=self._listen_loop,
                daemon=True
            )
            self._listener_thread.start()

            self.logger.info("="*70)
            self.logger.info("  [全局快捷键] 监听已启动")
            self.logger.info("="*70)
            self.logger.info("  可用快捷键:")
            for hotkey, desc in self._hotkeys.items():
                self.logger.info(f"    - {hotkey}: {desc}")
            self.logger.info("="*70)

            print("\n" + "="*70)
            print("  [全局快捷键] 监听已启动")
            print("="*70)
            print("  可用快捷键:")
            for hotkey, desc in self._hotkeys.items():
                print(f"    - {hotkey}: {desc}")
            print("="*70)

            return True

        except Exception as e:
            self.logger.error(f"启动快捷键监听失败: {e}")
            self.logger.error("可能需要以管理员身份运行程序")
            return False

    def _listen_loop(self):
        try:
            self.keyboard.wait()
        except Exception as e:
            if self._listening:
                self.logger.error(f"快捷键监听循环错误: {e}")

    def stop_listening(self):
        if not self._available:
            return

        if not self._listening:
            return

        try:
            self.keyboard.unhook_all()
            self._listening = False

            self.logger.info("  [全局快捷键] 监听已停止")
            print("\n  [全局快捷键] 监听已停止")

        except Exception as e:
            self.logger.error(f"停止快捷键监听失败: {e}")

    def is_listening(self) -> bool:
        return self._listening

    def is_paused(self) -> bool:
        return self._is_paused


def get_hotkey_manager() -> HotkeyManager:
    return HotkeyManager()
