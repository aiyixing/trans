import argparse
import sys
import time
from datetime import datetime
from typing import List, Optional

from src.callbacks.callback_manager import CallbackManager, CallbackType, get_callback_manager
from src.core.process_monitor import ProcessMonitor, get_process_monitor
from src.core.scheduler import Scheduler, get_scheduler
from src.core.window_manager import WindowManager, get_window_manager
from src.detection.alert_system import AlertSystem, AlertType, get_alert_system
from src.detection.image_comparator import ImageComparator, get_image_comparator
from src.detection.screenshot_manager import ScreenshotManager, get_screenshot_manager
from src.detection.ui_analyzer import UIAnalyzer, get_ui_analyzer
from src.interaction.gui_controller import GUIController, get_gui_controller
from src.interaction.interrupt_handler import InterruptHandler, get_interrupt_handler
from src.interaction.task_sender import TaskSender, get_task_sender
from src.services.input_region_service import InputRegionService, get_input_region_service
from src.services.trae_window_service import TraeWindowService, get_trae_window_service
from src.core.trae_data_parser import TraeDataParser, get_trae_data_parser
from src.utils.config_loader import ConfigLoader, get_config
from src.utils.coordinate_calculator import CoordinateCalculator, get_coordinate_calculator
from src.utils.hotkey_manager import HotkeyManager, get_hotkey_manager
from src.utils.logger import Logger, get_logger


class GUIMonitorApp:
    def __init__(self):
        self.logger = get_logger()
        self.config = get_config()

        self.process_monitor = get_process_monitor()
        self.window_manager = get_window_manager()
        self.scheduler = get_scheduler()
        self.screenshot_manager = get_screenshot_manager()
        self.image_comparator = get_image_comparator()
        self.ui_analyzer = get_ui_analyzer()
        self.alert_system = get_alert_system()
        self.gui_controller = get_gui_controller()
        self.task_sender = get_task_sender()
        self.interrupt_handler = get_interrupt_handler()
        self.callback_manager = get_callback_manager()
        self.hotkey_manager = get_hotkey_manager()
        
        self.data_parser = get_trae_data_parser()
        self.trae_window_service = get_trae_window_service()
        self.input_region_service = get_input_region_service()
        self.coordinate_calculator = get_coordinate_calculator()

        self._running = False
        self._setup_callbacks()
        self._setup_hotkeys()

    def _setup_callbacks(self):
        def on_screenshot_taken(window_id: int, path: str, timestamp: datetime):
            self.logger.info(f"Screenshot taken: window={window_id}, path={path}")

            last_entry = self.image_comparator.get_last_screenshot(window_id)
            if last_entry:
                last_path, _ = last_entry
                has_changed, similarity = self.image_comparator.compare_with_previous(window_id, path)

                if has_changed:
                    self.logger.info(f"UI change detected for window {window_id}, similarity={similarity:.4f}")
                    self.alert_system.alert_ui_change(window_id, similarity)
                    self.callback_manager.trigger_ui_change_detected(window_id, similarity)

            if self.image_comparator.check_deadlock(window_id):
                self.alert_system.alert_deadlock(window_id, 300)
                self.callback_manager.trigger_deadlock_detected(window_id, 300)

        def on_alert_raised(alert):
            self.logger.warning(f"Alert: {alert}")

        self.callback_manager.on_screenshot_taken(on_screenshot_taken)
        self.callback_manager.on_alert_raised(on_alert_raised)

        self.screenshot_manager.register_screenshot_callback(
            lambda wid, path, ts: self.callback_manager.trigger_screenshot_taken(wid, path, ts)
        )

    def _setup_hotkeys(self):
        def on_emergency_exit():
            self.logger.critical("[紧急终止] 执行紧急退出...")
            self.stop()

        def on_pause():
            self.logger.info("[暂停] 暂停定时轮询...")
            self.screenshot_manager.stop_scheduled_screenshots()

        def on_resume():
            self.logger.info("[继续] 继续定时轮询...")
            self.screenshot_manager.start_scheduled_screenshots()

        def on_show_status():
            self._print_status()

        self.hotkey_manager.set_on_exit(on_emergency_exit)
        self.hotkey_manager.set_on_pause(on_pause)
        self.hotkey_manager.set_on_resume(on_resume)
        self.hotkey_manager.set_on_status(on_show_status)

    def _print_status(self):
        print("\n" + "="*70)
        print("  [当前状态]")
        print("="*70)
        print(f"  服务运行状态: {'运行中' if self._running else '已停止'}")
        print(f"  定时轮询状态: {'运行中' if self.screenshot_manager.is_polling() else '已停止'}")
        print(f"  快捷键监听: {'运行中' if self.hotkey_manager.is_listening() else '已停止'}")
        print(f"  轮询暂停状态: {'已暂停' if self.hotkey_manager.is_paused() else '正常运行'}")
        print(f"  进程监控状态: {'运行中' if self.process_monitor.is_monitoring() else '已停止'}")

        monitored = self.process_monitor.get_monitored_windows()
        print(f"  监控窗口数量: {len(monitored)}")
        for wid, winfo in monitored.items():
            title = winfo.get('title', 'N/A')
            print(f"    - ID: {wid}, 标题: {title}")

        print("="*70)

        self.logger.info("="*70)
        self.logger.info("  [当前状态]")
        self.logger.info("="*70)
        self.logger.info(f"  服务运行状态: {'运行中' if self._running else '已停止'}")
        self.logger.info(f"  定时轮询状态: {'运行中' if self.screenshot_manager.is_polling() else '已停止'}")
        self.logger.info(f"  快捷键监听: {'运行中' if self.hotkey_manager.is_listening() else '已停止'}")
        self.logger.info(f"  轮询暂停状态: {'已暂停' if self.hotkey_manager.is_paused() else '正常运行'}")
        self.logger.info(f"  进程监控状态: {'运行中' if self.process_monitor.is_monitoring() else '已停止'}")
        self.logger.info(f"  监控窗口数量: {len(monitored)}")

    def start(self):
        self.logger.info("Starting GUI Monitor Application...")

        self.hotkey_manager.start_listening()

        self.process_monitor.start_monitoring()
        time.sleep(1)

        monitored_windows = self.process_monitor.get_monitored_windows()
        self.logger.info(f"Found {len(monitored_windows)} monitored windows")

        self.scheduler.start()
        self.screenshot_manager.start_scheduled_screenshots()

        self._running = True
        self.logger.info("GUI Monitor Application started successfully")

        self._print_status()

    def stop(self):
        self.logger.info("Stopping GUI Monitor Application...")

        self.hotkey_manager.stop_listening()

        self.screenshot_manager.stop_scheduled_screenshots()
        self.scheduler.stop()
        self.process_monitor.stop_monitoring()

        self._running = False
        self.logger.info("GUI Monitor Application stopped")

    def list_windows(self) -> List[dict]:
        windows = self.process_monitor.get_target_windows()
        self.logger.info(f"Found {len(windows)} target windows")

        for i, win in enumerate(windows):
            print(f"{i + 1}. ID: {win.get('id')}, Title: {win.get('title', 'N/A')}, "
                  f"PID: {win.get('pid', 'N/A')}, Process: {win.get('process', 'N/A')}")

        return windows

    def take_screenshot(self, window_id: int, output_path: Optional[str] = None) -> Optional[str]:
        if output_path:
            success = self.window_manager.screenshot_window(window_id, output_path)
            return output_path if success else None
        else:
            return self.screenshot_manager.take_screenshot(window_id)

    def send_task(self, window_id: int, task_text: str) -> dict:
        self.logger.info(f"Sending task to window {window_id}")
        result = self.task_sender.send_task(window_id, task_text)
        self.callback_manager.trigger_task_sent(window_id, result)
        return result

    def interrupt_task(self, window_id: int) -> dict:
        self.logger.info(f"Interrupting task in window {window_id}")
        result = self.interrupt_handler.interrupt_task(window_id)
        self.callback_manager.trigger_task_interrupted(window_id, result)
        return result

    def analyze_window(self, window_id: int) -> dict:
        self.logger.info(f"Analyzing window {window_id}")
        analysis = self.ui_analyzer.analyze_window_state(window_id)

        if analysis.get("unresponsive"):
            self.alert_system.alert_unresponsive(window_id, 120)

        if analysis.get("confirmation_prompt"):
            prompt = analysis["confirmation_prompt"]
            self.alert_system.alert_confirmation_prompt(window_id, prompt.get("cell", "N/A"))

        return analysis

    def show_alerts(self, count: int = 10):
        alerts = self.alert_system.get_recent_alerts(count)
        self.logger.info(f"Showing {len(alerts)} recent alerts")

        for i, alert in enumerate(alerts):
            print(f"{i + 1}. [{alert.timestamp.strftime('%H:%M:%S')}] [{alert.level.value}] "
                  f"{alert.alert_type.value}: {alert.message}")

        return alerts

    def trae_list_projects(self) -> List[dict]:
        self.logger.info("执行 trae-list: 列出已打开的Trae项目")
        
        projects = self.trae_window_service.list_opened_projects()
        
        formatted_output = self.trae_window_service.format_project_list(projects)
        print(formatted_output)
        
        return projects

    def trae_project_info(self, folder_path: str) -> Optional[dict]:
        self.logger.info(f"执行 trae-info: 获取项目信息 - {folder_path}")
        
        project_info = self.trae_window_service.get_project_input_region(folder_path)
        
        if project_info:
            formatted_output = self.trae_window_service.format_project_info(project_info)
            print(formatted_output)
        else:
            print(f"\n{'='*70}")
            print(f"  错误: 未找到路径为 '{folder_path}' 的项目")
            print(f"{'='*70}\n")
        
        return project_info

    def trae_input_region(self, folder_path: str) -> Optional[dict]:
        self.logger.info(f"执行 trae-input: 获取输入区域 - {folder_path}")
        
        input_region = self.trae_window_service.get_project_input_region(folder_path)
        
        if input_region and "input_region" in input_region:
            region = input_region["input_region"]
            formatted_info = self.input_region_service.format_region_info(region)
            print(formatted_info)
            
            return input_region
        else:
            print(f"\n{'='*70}")
            print(f"  错误: 未找到路径为 '{folder_path}' 的项目")
            print(f"{'='*70}\n")
            return None

    def trae_sync_windows(self) -> dict:
        self.logger.info("执行 trae-sync: 同步实际窗口")
        
        sync_result = self.trae_window_service.sync_with_actual_windows()
        
        print("\n" + "="*70)
        print("  窗口同步结果")
        print("="*70)
        print(f"  storage.json中窗口数: {sync_result['total_storage_windows']}")
        print(f"  实际Windows窗口数: {sync_result['total_actual_windows']}")
        print(f"  匹配的窗口数: {len(sync_result['matched'])}")
        
        if sync_result["unmatched_storage"]:
            print(f"\n  仅在storage.json中存在的窗口:")
            for proj in sync_result["unmatched_storage"]:
                print(f"    - {proj['folder_path']}")
        
        if sync_result["unmatched_actual"]:
            print(f"\n  仅在实际窗口中存在的Trae窗口:")
            for win in sync_result["unmatched_actual"]:
                print(f"    - ID: {win.get('id')}, 标题: {win.get('title', 'N/A')}")
        
        print("="*70 + "\n")
        
        return sync_result

    def run_cli(self):
        parser = argparse.ArgumentParser(
            description="GUI Monitor - Monitor and interact with Trae CN.exe windows"
        )

        subparsers = parser.add_subparsers(dest="command", help="Available commands")

        subparsers.add_parser("start", help="Start the monitoring service")
        subparsers.add_parser("stop", help="Stop the monitoring service")
        subparsers.add_parser("list", help="List all monitored windows")

        screenshot_parser = subparsers.add_parser("screenshot", help="Take a screenshot of a window")
        screenshot_parser.add_argument("--window-id", type=int, required=True, help="Window ID")
        screenshot_parser.add_argument("--output", type=str, help="Output file path")

        send_parser = subparsers.add_parser("send", help="Send a task to a window")
        send_parser.add_argument("--window-id", type=int, required=True, help="Window ID")
        send_parser.add_argument("--task", type=str, required=True, help="Task text to send")

        interrupt_parser = subparsers.add_parser("interrupt", help="Interrupt a task in a window")
        interrupt_parser.add_argument("--window-id", type=int, required=True, help="Window ID")

        analyze_parser = subparsers.add_parser("analyze", help="Analyze a window's state")
        analyze_parser.add_argument("--window-id", type=int, required=True, help="Window ID")

        alerts_parser = subparsers.add_parser("alerts", help="Show recent alerts")
        alerts_parser.add_argument("--count", type=int, default=10, help="Number of alerts to show")

        subparsers.add_parser("status", help="Show current status")

        subparsers.add_parser("trae-list", help="List all opened Trae projects from storage.json")

        trae_info_parser = subparsers.add_parser("trae-info", help="Show detailed info for a specific Trae project")
        trae_info_parser.add_argument("--project", type=str, required=True, help="Project folder path (e.g., c:\\project\\yimia\\gui\\trans)")

        trae_input_parser = subparsers.add_parser("trae-input", help="Show input box region for a specific Trae project")
        trae_input_parser.add_argument("--project", type=str, required=True, help="Project folder path")

        subparsers.add_parser("trae-sync", help="Sync storage.json data with actual Windows windows")

        args = parser.parse_args()

        if args.command == "start":
            self.start()
            try:
                while self._running:
                    time.sleep(1)
            except KeyboardInterrupt:
                self.logger.info("Received keyboard interrupt")
                self.stop()

        elif args.command == "stop":
            self.stop()

        elif args.command == "list":
            self.list_windows()

        elif args.command == "screenshot":
            result = self.take_screenshot(args.window_id, args.output)
            if result:
                print(f"Screenshot saved to: {result}")
            else:
                print("Failed to take screenshot")
                sys.exit(1)

        elif args.command == "send":
            result = self.send_task(args.window_id, args.task)
            if result["success"]:
                print(f"Task sent successfully to window {args.window_id}")
            else:
                print(f"Failed to send task: {result['errors']}")
                sys.exit(1)

        elif args.command == "interrupt":
            result = self.interrupt_task(args.window_id)
            if result["success"]:
                print(f"Task interrupted successfully in window {args.window_id}")
            else:
                print(f"Failed to interrupt task: {result['errors']}")
                sys.exit(1)

        elif args.command == "analyze":
            analysis = self.analyze_window(args.window_id)
            print(f"Window {args.window_id} analysis:")
            print(f"  Unresponsive: {analysis.get('unresponsive', False)}")
            print(f"  Confirmation prompt: {analysis.get('confirmation_prompt')}")

        elif args.command == "alerts":
            self.show_alerts(args.count)

        elif args.command == "status":
            print("GUI Monitor Status:")
            print(f"  Process monitoring: {'Running' if self.process_monitor.is_monitoring() else 'Stopped'}")
            print(f"  Scheduler: {'Running' if self.scheduler.is_running() else 'Stopped'}")

            monitored = self.process_monitor.get_monitored_windows()
            print(f"  Monitored windows: {len(monitored)}")

            for wid, winfo in monitored.items():
                print(f"    - ID: {wid}, Title: {winfo.get('title', 'N/A')}")

        elif args.command == "trae-list":
            if not self.data_parser.is_storage_json_available():
                print(self.data_parser.get_availability_error_message())
                sys.exit(1)
            projects = self.trae_list_projects()
            if not projects:
                print("\n提示: storage.json存在但未找到已打开的项目。请确保Trae CN中已打开至少一个项目。")

        elif args.command == "trae-info":
            if not self.data_parser.is_storage_json_available():
                print(self.data_parser.get_availability_error_message())
                sys.exit(1)
            result = self.trae_project_info(args.project)
            if not result:
                sys.exit(1)

        elif args.command == "trae-input":
            if not self.data_parser.is_storage_json_available():
                print(self.data_parser.get_availability_error_message())
                sys.exit(1)
            result = self.trae_input_region(args.project)
            if not result:
                sys.exit(1)

        elif args.command == "trae-sync":
            if not self.data_parser.is_storage_json_available():
                print(self.data_parser.get_availability_error_message())
                sys.exit(1)
            self.trae_sync_windows()

        else:
            parser.print_help()


def main():
    app = GUIMonitorApp()
    app.run_cli()


if __name__ == "__main__":
    main()
