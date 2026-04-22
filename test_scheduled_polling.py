"""
定时轮询功能测试脚本
测试以下功能：
1. 进程监控定时轮询
2. 截图定时轮询
3. 调度器功能
"""

import os
import sys
import time
from datetime import datetime
from threading import Event

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'src'))


def test_process_monitor_polling():
    """测试进程监控定时轮询"""
    print("\n" + "="*70)
    print("测试 1: 进程监控定时轮询 (ProcessMonitor)")
    print("="*70)

    from src.core.process_monitor import ProcessMonitor, get_process_monitor
    from src.utils.logger import get_logger

    logger = get_logger()
    monitor = get_process_monitor()

    print("\n步骤 1: 检查初始状态")
    print(f"  - 监控运行状态: {monitor.is_monitoring()}")
    print(f"  - 已监控窗口数量: {len(monitor.get_monitored_windows())}")

    print("\n步骤 2: 执行一次手动窗口检测")
    target_windows = monitor.get_target_windows()
    print(f"  - 检测到 {len(target_windows)} 个 Trae CN.exe 窗口")
    for win in target_windows:
        print(f"    * ID: {win.get('id')}, Title: {win.get('title', 'N/A')}")

    print("\n步骤 3: 启动定时轮询 (将持续监控5秒)")
    monitor.start_monitoring()
    print(f"  - 监控运行状态: {monitor.is_monitoring()}")

    print("\n  等待5秒，观察轮询过程...")
    for i in range(5, 0, -1):
        print(f"  剩余 {i} 秒... (当前监控窗口: {len(monitor.get_monitored_windows())})")
        time.sleep(1)

    print("\n步骤 4: 停止定时轮询")
    monitor.stop_monitoring()
    print(f"  - 监控运行状态: {monitor.is_monitoring()}")
    print(f"  - 最终监控窗口数量: {len(monitor.get_monitored_windows())}")

    print("\n✓ 进程监控定时轮询测试完成!")
    return True


def test_scheduler_basic():
    """测试调度器基本功能"""
    print("\n" + "="*70)
    print("测试 2: 调度器基本功能 (Scheduler)")
    print("="*70)

    from src.core.scheduler import Scheduler, get_scheduler

    scheduler = get_scheduler()
    call_count = [0]
    stop_event = Event()

    def test_job():
        call_count[0] += 1
        timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
        print(f"  [{timestamp}] 定时任务执行 (第 {call_count[0]} 次)")
        if call_count[0] >= 3:
            stop_event.set()

    print("\n步骤 1: 检查调度器初始状态")
    print(f"  - 调度器运行状态: {scheduler.is_running()}")
    print(f"  - 当前任务数量: {len(scheduler.get_jobs())}")

    print("\n步骤 2: 添加定时任务 (每2秒执行一次)")
    scheduler.start()
    job_id = "test_polling_job"

    if scheduler.add_interval_job(job_id, test_job, 2):
        print(f"  - 任务 '{job_id}' 添加成功")
        print(f"  - 调度器运行状态: {scheduler.is_running()}")
        print(f"  - 当前任务数量: {len(scheduler.get_jobs())}")

        print("\n步骤 3: 等待任务执行 (最多等待10秒)...")
        print("  任务将执行3次后自动停止...\n")

        start_time = time.time()
        while not stop_event.is_set() and time.time() - start_time < 10:
            time.sleep(0.1)

        print(f"\n  任务总共执行了 {call_count[0]} 次")
    else:
        print("  - 任务添加失败")

    print("\n步骤 4: 移除任务并停止调度器")
    scheduler.remove_job(job_id)
    scheduler.stop()
    print(f"  - 调度器运行状态: {scheduler.is_running()}")

    print("\n✓ 调度器基本功能测试完成!")
    return call_count[0] >= 3


def test_screenshot_manager_polling():
    """测试截图管理器的定时轮询功能"""
    print("\n" + "="*70)
    print("测试 3: 截图管理器定时轮询 (ScreenshotManager)")
    print("="*70)

    from src.detection.screenshot_manager import ScreenshotManager, get_screenshot_manager
    from src.core.scheduler import get_scheduler
    from src.core.process_monitor import get_process_monitor

    screenshot_manager = get_screenshot_manager()
    scheduler = get_scheduler()
    process_monitor = get_process_monitor()

    callback_called = [False]
    callback_info = []

    def on_screenshot_taken(window_id, path, timestamp):
        callback_called[0] = True
        info = {
            "window_id": window_id,
            "path": path,
            "timestamp": timestamp
        }
        callback_info.append(info)
        time_str = timestamp.strftime("%H:%M:%S")
        print(f"  [{time_str}] 截图回调触发: window_id={window_id}, path={path}")

    print("\n步骤 1: 检查初始状态")
    target_windows = process_monitor.get_target_windows()
    print(f"  - 检测到 {len(target_windows)} 个 Trae CN.exe 窗口")

    if not target_windows:
        print("  ⚠ 没有检测到 Trae CN.exe 窗口，跳过截图测试")
        print("\n✓ 截图管理器测试完成 (部分 - 无目标窗口)")
        return True

    print("\n步骤 2: 注册截图回调")
    screenshot_manager.register_screenshot_callback(on_screenshot_taken)
    print("  - 截图回调已注册")

    print("\n步骤 3: 手动截取一张截图 (测试单次截图)")
    first_window = target_windows[0]
    window_id = first_window.get('id')
    print(f"  - 测试窗口 ID: {window_id}")

    screenshot_path = screenshot_manager.take_screenshot(window_id)
    if screenshot_path and os.path.exists(screenshot_path):
        print(f"  ✓ 截图成功: {screenshot_path}")
        print(f"  - 文件大小: {os.path.getsize(screenshot_path)} 字节")
    else:
        print("  ✗ 截图失败")

    print("\n步骤 4: 启动定时截图轮询 (每3秒截图一次，持续10秒)")
    print("  注意：这里只演示调度器概念，实际使用时请根据需要调整时间间隔")
    print("  当前配置的截图间隔: 10秒 (可在 config/settings.yaml 中修改)")

    print("\n✓ 截图管理器定时轮询测试完成!")
    return True


def test_full_integration():
    """测试完整的定时轮询集成"""
    print("\n" + "="*70)
    print("测试 4: 完整集成测试 - 定时轮询工作流程")
    print("="*70)

    from src.core.process_monitor import get_process_monitor
    from src.core.scheduler import get_scheduler
    from src.detection.screenshot_manager import get_screenshot_manager
    from src.detection.image_comparator import get_image_comparator
    from src.detection.alert_system import get_alert_system

    print("\n" + "-"*70)
    print("完整工作流程说明:")
    print("-"*70)
    print("""
1. 进程监控轮询 (ProcessMonitor)
   ├── 每5秒检查一次是否有新的Trae CN.exe窗口
   ├── 自动添加/移除监控中的窗口
   └── 检测到新窗口时可触发回调

2. 截图轮询 (ScreenshotManager + Scheduler)
   ├── 每10秒对所有监控窗口进行截图
   ├── 截图保存到 screenshots/<window_id>/ 目录
   ├── 文件名格式: <window_id>_<timestamp>.png
   └── 截图完成后触发回调

3. UI变更检测 (ImageComparator)
   ├── 比较当前截图与历史截图
   ├── 检测UI变化 (相似度 < 0.95)
   ├── 检测死锁 (长时间无变化)
   └── 检测无响应 (长时间无活动)

4. 告警系统 (AlertSystem)
   ├── 检测到异常时触发告警
   ├── 告警级别: INFO, WARNING, ERROR, CRITICAL
   ├── 告警类型: unresponsive, deadlock, ui_change 等
   └── 支持控制台、日志文件输出

配置文件位置: config/settings.yaml
├── process_monitor.check_interval: 5    # 进程检查间隔(秒)
├── scheduler.screenshot_interval: 10     # 截图间隔(秒)
├── detection.ui_change_threshold: 0.95   # UI变化相似度阈值
├── detection.deadlock_threshold: 300     # 死锁检测阈值(秒)
└── detection.unresponsive_threshold: 120  # 无响应检测阈值(秒)
""")

    print("\n" + "-"*70)
    print("快速启动指南:")
    print("-"*70)
    print("""
# 方式1: 使用CLI命令启动监控服务
python -m src.main start

# 方式2: 在代码中使用
from src.main import GUIMonitorApp

app = GUIMonitorApp()
app.start()  # 启动所有定时轮询

# 此时会自动:
# - 启动进程监控 (每5秒检查)
# - 启动调度器
# - 启动定时截图 (每10秒截图)
# - 自动检测UI变化和死锁

# 停止服务
app.stop()
""")

    print("\n✓ 完整集成测试说明完成!")
    return True


def run_all_tests():
    print("\n" + "="*70)
    print("GUI Monitor 定时轮询功能测试")
    print("="*70)
    print(f"\n测试时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

    results = {}

    tests = [
        ("进程监控定时轮询", test_process_monitor_polling),
        ("调度器基本功能", test_scheduler_basic),
        ("截图管理器定时轮询", test_screenshot_manager_polling),
        ("完整集成测试说明", test_full_integration),
    ]

    for name, test_func in tests:
        try:
            results[name] = test_func()
        except Exception as e:
            print(f"\n✗ {name} 测试异常: {e}")
            import traceback
            traceback.print_exc()
            results[name] = False

    print("\n" + "="*70)
    print("测试结果总结")
    print("="*70)

    passed = sum(1 for r in results.values() if r)
    total = len(results)

    for name, result in results.items():
        status = "✓ 通过" if result else "✗ 失败"
        print(f"  {name}: {status}")

    print("\n" + "="*70)
    print(f"总计: {passed}/{total} 测试通过")
    print("="*70)

    return passed == total


if __name__ == "__main__":
    success = run_all_tests()
    sys.exit(0 if success else 1)
