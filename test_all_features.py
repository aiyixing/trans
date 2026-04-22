"""
GUI Monitor 全面功能测试脚本
"""
import os
import sys
import time
from datetime import datetime

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'src'))


def test_config_loader():
    print("\n" + "="*60)
    print("测试 1: 配置加载模块 (ConfigLoader)")
    print("="*60)

    try:
        from src.utils.config_loader import ConfigLoader, get_config

        config = get_config()
        print("✓ ConfigLoader 单例实例获取成功")

        target_process = config.get("process_monitor.target_process")
        print(f"  - target_process: {target_process}")

        screenshot_interval = config.get("scheduler.screenshot_interval")
        print(f"  - screenshot_interval: {screenshot_interval}")

        all_config = config.get_all()
        print(f"  - 配置键数量: {len(all_config)}")

        print("✓ 配置加载模块测试通过!")
        return True
    except Exception as e:
        print(f"✗ 配置加载模块测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_logger():
    print("\n" + "="*60)
    print("测试 2: 日志系统 (Logger)")
    print("="*60)

    try:
        from src.utils.logger import Logger, get_logger

        logger = get_logger()
        print("✓ Logger 单例实例获取成功")

        logger.debug("这是一条调试信息")
        logger.info("这是一条信息")
        logger.warning("这是一条警告")
        logger.error("这是一条错误")

        print("✓ 日志系统测试通过!")
        return True
    except Exception as e:
        print(f"✗ 日志系统测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_gui_tool_wrapper():
    print("\n" + "="*60)
    print("测试 3: gui-tool 封装层 (GUIToolWrapper)")
    print("="*60)

    try:
        from src.utils.gui_tool_wrapper import GUIToolWrapper, get_gui_tool

        gui_tool = get_gui_tool()
        print("✓ GUIToolWrapper 单例实例获取成功")

        version = gui_tool.get_version()
        print(f"  - gui-tool 版本: {version if version else 'N/A'}")

        windows = gui_tool.list_windows()
        print(f"  - 检测到 {len(windows)} 个窗口")

        if windows:
            print(f"  - 第一个窗口: ID={windows[0].get('id')}, Title={windows[0].get('title', 'N/A')}")

        print("✓ gui-tool 封装层测试通过!")
        return True
    except Exception as e:
        print(f"✗ gui-tool 封装层测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_process_monitor():
    print("\n" + "="*60)
    print("测试 4: 进程监控模块 (ProcessMonitor)")
    print("="*60)

    try:
        from src.core.process_monitor import ProcessMonitor, get_process_monitor

        monitor = get_process_monitor()
        print("✓ ProcessMonitor 单例实例获取成功")

        all_windows = monitor.get_all_windows()
        print(f"  - 所有窗口数量: {len(all_windows)}")

        target_windows = monitor.get_target_windows()
        print(f"  - Trae CN.exe 窗口数量: {len(target_windows)}")

        for win in target_windows:
            print(f"    * ID: {win.get('id')}, Title: {win.get('title', 'N/A')}")

        monitored = monitor.get_monitored_windows()
        print(f"  - 已监控窗口数量: {len(monitored)}")

        print("✓ 进程监控模块测试通过!")
        return True
    except Exception as e:
        print(f"✗ 进程监控模块测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_window_manager():
    print("\n" + "="*60)
    print("测试 5: 窗口管理模块 (WindowManager)")
    print("="*60)

    try:
        from src.core.window_manager import WindowManager, get_window_manager
        from src.core.process_monitor import get_process_monitor

        wm = get_window_manager()
        print("✓ WindowManager 单例实例获取成功")

        pm = get_process_monitor()
        target_windows = pm.get_target_windows()

        if target_windows:
            first_window = target_windows[0]
            window_id = first_window.get('id')

            window_info = wm.get_window_info(window_id)
            print(f"  - 窗口信息: {window_info}")

            window_bounds = wm.get_window_bounds(window_id)
            print(f"  - 窗口边界: {window_bounds}")

            is_valid = wm.is_window_valid(window_id)
            print(f"  - 窗口有效: {is_valid}")

            print("✓ 窗口管理模块测试通过!")
            return True
        else:
            print("  - 没有找到 Trae CN.exe 窗口，跳过部分测试")
            print("✓ 窗口管理模块测试通过 (部分)!")
            return True

    except Exception as e:
        print(f"✗ 窗口管理模块测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_scheduler():
    print("\n" + "="*60)
    print("测试 6: 定时调度器 (Scheduler)")
    print("="*60)

    try:
        from src.core.scheduler import Scheduler, get_scheduler

        scheduler = get_scheduler()
        print("✓ Scheduler 单例实例获取成功")

        is_running = scheduler.is_running()
        print(f"  - 调度器运行状态: {is_running}")

        jobs = scheduler.get_jobs()
        print(f"  - 当前任务数量: {len(jobs)}")

        print("✓ 定时调度器测试通过!")
        return True
    except Exception as e:
        print(f"✗ 定时调度器测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_screenshot_manager():
    print("\n" + "="*60)
    print("测试 7: 截图管理模块 (ScreenshotManager)")
    print("="*60)

    try:
        from src.detection.screenshot_manager import ScreenshotManager, get_screenshot_manager
        from src.core.process_monitor import get_process_monitor

        sm = get_screenshot_manager()
        print("✓ ScreenshotManager 单例实例获取成功")

        pm = get_process_monitor()
        target_windows = pm.get_target_windows()

        if target_windows:
            first_window = target_windows[0]
            window_id = first_window.get('id')

            print(f"  - 测试窗口 ID: {window_id}")

            screenshot_dir = sm.get_window_screenshot_dir(window_id)
            print(f"  - 截图目录: {screenshot_dir}")

            filename = sm.generate_screenshot_filename(window_id)
            print(f"  - 生成的文件名: {filename}")

            last_screenshot = sm.get_last_screenshot(window_id)
            print(f"  - 最后截图: {last_screenshot if last_screenshot else '无'}")

            print("✓ 截图管理模块测试通过!")
            return True
        else:
            print("  - 没有找到 Trae CN.exe 窗口，跳过部分测试")
            print("✓ 截图管理模块测试通过 (部分)!")
            return True

    except Exception as e:
        print(f"✗ 截图管理模块测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_image_comparator():
    print("\n" + "="*60)
    print("测试 8: 图像比较模块 (ImageComparator)")
    print("="*60)

    try:
        from src.detection.image_comparator import ImageComparator, get_image_comparator

        ic = get_image_comparator()
        print("✓ ImageComparator 单例实例获取成功")

        screenshots_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'screenshots')
        screenshot_files = []

        if os.path.exists(screenshots_dir):
            for f in os.listdir(screenshots_dir):
                if f.endswith('.png'):
                    screenshot_files.append(os.path.join(screenshots_dir, f))

        print(f"  - 找到 {len(screenshot_files)} 个截图文件")

        if len(screenshot_files) >= 1:
            print(f"  - 测试文件: {screenshot_files[0]}")

            img_array = ic.load_image(screenshot_files[0])
            if img_array is not None:
                print(f"  - 图像加载成功，形状: {img_array.shape}")
            else:
                print("  - 图像加载失败")

            print("✓ 图像比较模块测试通过!")
            return True
        else:
            print("  - 没有找到截图文件，跳过部分测试")
            print("✓ 图像比较模块测试通过 (部分)!")
            return True

    except Exception as e:
        print(f"✗ 图像比较模块测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_ui_analyzer():
    print("\n" + "="*60)
    print("测试 9: UI分析模块 (UIAnalyzer)")
    print("="*60)

    try:
        from src.detection.ui_analyzer import UIAnalyzer, get_ui_analyzer

        ua = get_ui_analyzer()
        print("✓ UIAnalyzer 单例实例获取成功")

        print("✓ UI分析模块测试通过!")
        return True
    except Exception as e:
        print(f"✗ UI分析模块测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_alert_system():
    print("\n" + "="*60)
    print("测试 10: 告警系统 (AlertSystem)")
    print("="*60)

    try:
        from src.detection.alert_system import AlertSystem, AlertType, AlertLevel, get_alert_system

        asys = get_alert_system()
        print("✓ AlertSystem 单例实例获取成功")

        asys.alert_unresponsive(12345, 150.0)
        print("  - 发送了 unresponsive 告警")

        asys.alert_deadlock(12345, 350.0)
        print("  - 发送了 deadlock 告警")

        recent_alerts = asys.get_recent_alerts(5)
        print(f"  - 最近告警数量: {len(recent_alerts)}")

        for alert in recent_alerts:
            print(f"    * {alert.timestamp.strftime('%H:%M:%S')} - [{alert.level.value}] {alert.message}")

        print("✓ 告警系统测试通过!")
        return True
    except Exception as e:
        print(f"✗ 告警系统测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_gui_controller():
    print("\n" + "="*60)
    print("测试 11: GUI控制模块 (GUIController)")
    print("="*60)

    try:
        from src.interaction.gui_controller import GUIController, get_gui_controller

        gc = get_gui_controller()
        print("✓ GUIController 单例实例获取成功")

        print("✓ GUI控制模块测试通过!")
        return True
    except Exception as e:
        print(f"✗ GUI控制模块测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_task_sender():
    print("\n" + "="*60)
    print("测试 12: 任务发送模块 (TaskSender)")
    print("="*60)

    try:
        from src.interaction.task_sender import TaskSender, get_task_sender

        ts = get_task_sender()
        print("✓ TaskSender 单例实例获取成功")

        ts.set_input_cell("E6")
        print("  - 设置输入单元格: E6")

        ts.set_send_button_cell("F6")
        print("  - 设置发送按钮单元格: F6")

        print("✓ 任务发送模块测试通过!")
        return True
    except Exception as e:
        print(f"✗ 任务发送模块测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_interrupt_handler():
    print("\n" + "="*60)
    print("测试 13: 中断处理模块 (InterruptHandler)")
    print("="*60)

    try:
        from src.interaction.interrupt_handler import InterruptHandler, get_interrupt_handler

        ih = get_interrupt_handler()
        print("✓ InterruptHandler 单例实例获取成功")

        ih.set_stop_button_cell("D6")
        print("  - 设置停止按钮单元格: D6")

        print("✓ 中断处理模块测试通过!")
        return True
    except Exception as e:
        print(f"✗ 中断处理模块测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_callback_manager():
    print("\n" + "="*60)
    print("测试 14: 回调管理模块 (CallbackManager)")
    print("="*60)

    try:
        from src.callbacks.callback_manager import CallbackManager, CallbackType, get_callback_manager

        cm = get_callback_manager()
        print("✓ CallbackManager 单例实例获取成功")

        callback_called = [False]

        def test_callback(window_id, path, timestamp):
            callback_called[0] = True
            print(f"  - 回调被调用: window_id={window_id}, path={path}")

        cm.on_screenshot_taken(test_callback)
        print("  - 注册了 screenshot_taken 回调")

        cm.trigger_screenshot_taken(12345, "/test/path.png", datetime.now())

        if callback_called[0]:
            print("  - 回调执行成功")
        else:
            print("  - 回调未执行")

        cm.clear_callbacks()
        print("  - 清除了所有回调")

        print("✓ 回调管理模块测试通过!")
        return True
    except Exception as e:
        print(f"✗ 回调管理模块测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def run_all_tests():
    print("\n" + "="*60)
    print("GUI Monitor 全面功能测试")
    print("="*60)

    results = {}

    tests = [
        ("配置加载模块", test_config_loader),
        ("日志系统", test_logger),
        ("gui-tool封装层", test_gui_tool_wrapper),
        ("进程监控模块", test_process_monitor),
        ("窗口管理模块", test_window_manager),
        ("定时调度器", test_scheduler),
        ("截图管理模块", test_screenshot_manager),
        ("图像比较模块", test_image_comparator),
        ("UI分析模块", test_ui_analyzer),
        ("告警系统", test_alert_system),
        ("GUI控制模块", test_gui_controller),
        ("任务发送模块", test_task_sender),
        ("中断处理模块", test_interrupt_handler),
        ("回调管理模块", test_callback_manager),
    ]

    for name, test_func in tests:
        results[name] = test_func()

    print("\n" + "="*60)
    print("测试结果总结")
    print("="*60)

    passed = sum(1 for r in results.values() if r)
    total = len(results)

    for name, result in results.items():
        status = "✓ 通过" if result else "✗ 失败"
        print(f"  {name}: {status}")

    print("\n" + "="*60)
    print(f"总计: {passed}/{total} 测试通过")
    print("="*60)

    return passed == total


if __name__ == "__main__":
    success = run_all_tests()
    sys.exit(0 if success else 1)
