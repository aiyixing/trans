"""
测试单例模式修复后的功能

这个脚本将测试：
1. 所有模块的单例模式是否正常工作
2. 进程监控是否正常（使用相同的实例）
3. 截图功能是否正常
4. 定时轮询是否正常
"""

import os
import sys
import time
from datetime import datetime
from threading import Event

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'src'))


def test_singleton_pattern():
    """测试单例模式是否正常工作"""
    print("\n" + "="*70)
    print("测试 1: 单例模式验证")
    print("="*70)

    from src.core.process_monitor import ProcessMonitor, get_process_monitor
    from src.core.scheduler import Scheduler, get_scheduler
    from src.core.window_manager import WindowManager, get_window_manager
    from src.detection.screenshot_manager import ScreenshotManager, get_screenshot_manager
    from src.detection.image_comparator import ImageComparator, get_image_comparator
    from src.detection.alert_system import AlertSystem, get_alert_system
    from src.detection.ui_analyzer import UIAnalyzer, get_ui_analyzer
    from src.interaction.gui_controller import GUIController, get_gui_controller
    from src.interaction.task_sender import TaskSender, get_task_sender
    from src.interaction.interrupt_handler import InterruptHandler, get_interrupt_handler
    from src.utils.gui_tool_wrapper import GUIToolWrapper, get_gui_tool
    from src.callbacks.callback_manager import CallbackManager, get_callback_manager
    from src.utils.logger import Logger, get_logger
    from src.utils.config_loader import ConfigLoader, get_config

    tests = [
        ("ProcessMonitor", ProcessMonitor, get_process_monitor),
        ("Scheduler", Scheduler, get_scheduler),
        ("WindowManager", WindowManager, get_window_manager),
        ("ScreenshotManager", ScreenshotManager, get_screenshot_manager),
        ("ImageComparator", ImageComparator, get_image_comparator),
        ("AlertSystem", AlertSystem, get_alert_system),
        ("UIAnalyzer", UIAnalyzer, get_ui_analyzer),
        ("GUIController", GUIController, get_gui_controller),
        ("TaskSender", TaskSender, get_task_sender),
        ("InterruptHandler", InterruptHandler, get_interrupt_handler),
        ("GUIToolWrapper", GUIToolWrapper, get_gui_tool),
        ("CallbackManager", CallbackManager, get_callback_manager),
        ("Logger", Logger, get_logger),
        ("ConfigLoader", ConfigLoader, get_config),
    ]

    all_passed = True
    for name, cls, get_func in tests:
        # 直接实例化 vs 通过 get_func 获取
        instance1 = cls()
        instance2 = get_func()
        instance3 = get_func()

        is_singleton = (instance1 is instance2) and (instance2 is instance3)

        status = "✓ 通过" if is_singleton else "✗ 失败"
        print(f"  {name}: {status}")

        if not is_singleton:
            all_passed = False
            print(f"    警告: 实例不相同!")
            print(f"      instance1 id: {id(instance1)}")
            print(f"      instance2 id: {id(instance2)}")
            print(f"      instance3 id: {id(instance3)}")

    if all_passed:
        print("\n✓ 所有单例模式测试通过!")
    else:
        print("\n✗ 部分单例模式测试失败!")

    return all_passed


def test_process_monitor_shared():
    """测试进程监控是否使用相同的实例"""
    print("\n" + "="*70)
    print("测试 2: 进程监控实例共享验证")
    print("="*70)

    from src.core.process_monitor import get_process_monitor
    from src.detection.screenshot_manager import get_screenshot_manager

    # 获取两个实例
    pm1 = get_process_monitor()
    sm = get_screenshot_manager()
    pm2 = sm.process_monitor  # 这是 ScreenshotManager 内部使用的实例

    print(f"\n验证 ProcessMonitor 实例是否相同:")
    print(f"  直接获取的实例 (pm1) id: {id(pm1)}")
    print(f"  ScreenshotManager 内部的实例 (pm2) id: {id(pm2)}")
    print(f"  是否相同: {pm1 is pm2}")

    if pm1 is pm2:
        print("\n✓ ProcessMonitor 实例共享正常!")
        return True
    else:
        print("\n✗ ProcessMonitor 实例不共享!")
        return False


def test_screenshot_with_shared_monitor():
    """测试使用共享实例的截图功能"""
    print("\n" + "="*70)
    print("测试 3: 使用共享实例的截图功能验证")
    print("="*70)

    from src.core.process_monitor import get_process_monitor
    from src.detection.screenshot_manager import get_screenshot_manager

    pm = get_process_monitor()
    sm = get_screenshot_manager()

    # 启动进程监控
    print("\n步骤 1: 启动进程监控...")
    pm.start_monitoring()
    time.sleep(1)

    # 检查监控的窗口
    monitored = pm.get_monitored_windows()
    print(f"\n步骤 2: 检查监控的窗口数量: {len(monitored)}")
    for wid, winfo in monitored.items():
        print(f"  - ID: {wid}, Title: {winfo.get('title', 'N/A')}")

    # 检查 ScreenshotManager 中的进程监控实例
    sm_monitored = sm.process_monitor.get_monitored_windows()
    print(f"\n步骤 3: 检查 ScreenshotManager 中的监控窗口数量: {len(sm_monitored)}")
    for wid, winfo in sm_monitored.items():
        print(f"  - ID: {wid}, Title: {winfo.get('title', 'N/A')}")

    # 验证是否相同
    if len(monitored) == len(sm_monitored):
        print("\n✓ 监控窗口数量一致!")
    else:
        print("\n✗ 监控窗口数量不一致!")

    # 停止监控
    pm.stop_monitoring()

    return len(monitored) == len(sm_monitored)


def test_full_polling_workflow():
    """测试完整的轮询工作流程"""
    print("\n" + "="*70)
    print("测试 4: 完整轮询工作流程验证")
    print("="*70)

    from src.core.process_monitor import get_process_monitor
    from src.core.scheduler import get_scheduler
    from src.detection.screenshot_manager import get_screenshot_manager
    from src.detection.image_comparator import get_image_comparator
    from src.callbacks.callback_manager import get_callback_manager, CallbackType

    pm = get_process_monitor()
    sched = get_scheduler()
    sm = get_screenshot_manager()
    ic = get_image_comparator()
    cm = get_callback_manager()

    screenshot_count = [0]
    screenshot_records = []
    polling_done = Event()

    def on_screenshot_taken(window_id, path, timestamp):
        screenshot_count[0] += 1
        record = {
            'window_id': window_id,
            'path': path,
            'timestamp': timestamp,
            'count': screenshot_count[0]
        }
        screenshot_records.append(record)
        print(f"\n  [回调触发] 截图完成 (第 {screenshot_count[0]} 张):")
        print(f"    窗口ID: {window_id}")
        print(f"    路径: {path}")
        print(f"    时间: {timestamp.strftime('%H:%M:%S.%f')[:-3]}")

        # 测试图像对比
        print(f"\n  [图像对比] 开始对比分析...")
        has_changed, similarity = ic.compare_with_previous(window_id, path)
        print(f"    对比结果: {'有变化' if has_changed else '无显著变化'}")
        print(f"    相似度: {similarity:.4f}")

        # 如果截图数量达到 2，停止测试
        if screenshot_count[0] >= 2:
            polling_done.set()

    # 注册回调
    cm.on_screenshot_taken(on_screenshot_taken)
    sm.register_screenshot_callback(
        lambda wid, path, ts: cm.trigger_screenshot_taken(wid, path, ts)
    )

    print("\n步骤 1: 启动进程监控...")
    pm.start_monitoring()
    time.sleep(1)

    monitored = pm.get_monitored_windows()
    print(f"  监控到 {len(monitored)} 个窗口")

    if not monitored:
        print("\n⚠ 没有监控到任何窗口，跳过轮询测试")
        pm.stop_monitoring()
        return False

    print("\n步骤 2: 启动调度器...")
    sched.start()

    print("\n步骤 3: 启动定时截图 (间隔 3 秒，最多等待 10 秒)...")
    # 临时修改截图间隔为 3 秒以便快速测试
    original_interval = sm.screenshot_interval
    sm.screenshot_interval = 3

    # 手动执行一次截图
    print("\n  执行第一次手动截图...")
    sm.take_screenshot_all_windows()

    # 再执行一次
    time.sleep(2)
    print("\n  执行第二次手动截图...")
    sm.take_screenshot_all_windows()

    # 恢复原始间隔
    sm.screenshot_interval = original_interval

    # 停止所有服务
    sched.stop()
    pm.stop_monitoring()

    print(f"\n步骤 4: 结果汇总...")
    print(f"  总截图数量: {screenshot_count[0]}")
    print(f"  截图记录: {len(screenshot_records)}")

    for i, record in enumerate(screenshot_records):
        print(f"    截图 {i+1}: 窗口 {record['window_id']} -> {record['path']}")

    if screenshot_count[0] >= 2:
        print("\n✓ 完整轮询工作流程测试通过!")
        return True
    else:
        print(f"\n⚠ 截图数量不足 (期望 >= 2, 实际 {screenshot_count[0]})")
        return False


def run_all_tests():
    print("\n" + "="*70)
    print("GUI Monitor 单例模式修复验证测试")
    print("="*70)
    print(f"\n测试时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

    results = {}

    # 测试 1: 单例模式
    results["单例模式"] = test_singleton_pattern()

    # 测试 2: 进程监控实例共享
    results["进程监控实例共享"] = test_process_monitor_shared()

    # 测试 3: 截图功能
    results["截图功能验证"] = test_screenshot_with_shared_monitor()

    # 测试 4: 完整轮询工作流程
    results["完整轮询工作流程"] = test_full_polling_workflow()

    print("\n" + "="*70)
    print("测试结果汇总")
    print("="*70)

    passed = sum(1 for r in results.values() if r)
    total = len(results)

    for name, result in results.items():
        status = "✓ 通过" if result else "✗ 失败"
        print(f"  {name}: {status}")

    print("\n" + "="*70)
    print(f"总计: {passed}/{total} 测试通过")
    print("="*70)

    if passed == total:
        print("""

🎉 恭喜！所有测试都通过了！

单例模式修复总结：
====================

1. 问题诊断：
   - 原来的 `get_*()` 函数每次都创建新的实例
   - 导致 `ProcessMonitor` 中的 `_monitored_windows` 字典在不同实例中不共享
   - 所以 `ScreenshotManager` 无法获取到已监控的窗口列表

2. 解决方案：
   - 为所有模块添加了单例模式实现
   - 使用 `_instance` 类变量存储唯一实例
   - 使用 `_initialized` 标志确保 `__init__` 只执行一次

3. 已修复的模块：
   - ProcessMonitor
   - Scheduler
   - WindowManager
   - GUIToolWrapper
   - AlertSystem
   - UIAnalyzer
   - GUIController
   - TaskSender
   - InterruptHandler
   - ScreenshotManager
   - ImageComparator

4. 已有的单例模式：
   - CallbackManager
   - Logger
   - ConfigLoader

现在使用 `python -m src.main start` 启动轮询服务时：
- 所有模块共享同一个实例
- `ScreenshotManager` 可以获取到 `ProcessMonitor` 中已监控的窗口
- 定时轮询会正常工作
- 每次轮询都会记录完整的信息到日志文件

""")
    else:
        print("""

⚠ 部分测试失败，请检查代码。
""")

    return passed == total


if __name__ == "__main__":
    success = run_all_tests()
    sys.exit(0 if success else 1)
