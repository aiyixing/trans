"""
诊断定时轮询问题的详细测试脚本
"""

import os
import sys
import time
from datetime import datetime
from threading import Event

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'src'))


def diagnose_step_by_step():
    """逐步诊断定时轮询问题"""
    print("\n" + "="*80)
    print("定时轮询详细诊断")
    print("="*80)
    print(f"\n诊断时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

    print("\n" + "-"*80)
    print("步骤 1: 检查配置")
    print("-"*80)

    from src.utils.config_loader import get_config
    config = get_config()

    print(f"\n当前配置:")
    print(f"  - process_monitor.check_interval: {config.get('process_monitor.check_interval')} 秒")
    print(f"  - scheduler.screenshot_interval: {config.get('scheduler.screenshot_interval')} 秒")
    print(f"  - logging.level: {config.get('logging.level')}")
    print(f"  - screenshot.storage_path: {config.get('screenshot.storage_path')}")

    print("\n" + "-"*80)
    print("步骤 2: 检查进程监控器状态")
    print("-"*80)

    from src.core.process_monitor import get_process_monitor
    pm = get_process_monitor()

    print(f"\n进程监控器初始状态:")
    print(f"  - 是否在监控: {pm.is_monitoring()}")
    print(f"  - 已监控窗口数: {len(pm.get_monitored_windows())}")

    print("\n手动获取一次目标窗口:")
    target_windows = pm.get_target_windows()
    print(f"  - 检测到 {len(target_windows)} 个目标窗口")
    for win in target_windows:
        print(f"    * ID: {win.get('id')}, Title: {win.get('title', 'N/A')}")

    print("\n" + "-"*80)
    print("步骤 3: 检查调度器状态")
    print("-"*80)

    from src.core.scheduler import get_scheduler
    sched = get_scheduler()

    print(f"\n调度器初始状态:")
    print(f"  - 是否运行: {sched.is_running()}")
    print(f"  - 当前任务数: {len(sched.get_jobs())}")

    print("\n" + "-"*80)
    print("步骤 4: 检查截图管理器状态")
    print("-"*80)

    from src.detection.screenshot_manager import get_screenshot_manager
    sm = get_screenshot_manager()

    print(f"\n截图管理器配置:")
    print(f"  - 截图间隔: {sm.screenshot_interval} 秒")
    print(f"  - 存储路径: {sm.storage_path}")
    print(f"  - 最后截图: {sm.get_all_last_screenshots()}")

    print("\n" + "-"*80)
    print("步骤 5: 手动测试截图功能")
    print("-"*80)

    if target_windows:
        first_window = target_windows[0]
        window_id = first_window.get('id')
        print(f"\n测试窗口 ID: {window_id}")

        print(f"\n调用 take_screenshot_all_windows():")
        results = sm.take_screenshot_all_windows()
        print(f"  - 结果: {results}")

        for wid, path in results.items():
            if path and os.path.exists(path):
                print(f"    * 窗口 {wid}: 截图成功 -> {path}")
                print(f"      文件大小: {os.path.getsize(path)} 字节")
            else:
                print(f"    * 窗口 {wid}: 截图失败或路径不存在")

        print(f"\n检查截图目录:")
        screenshots_dir = sm.storage_path
        if os.path.exists(screenshots_dir):
            for root, dirs, files in os.walk(screenshots_dir):
                level = root.replace(screenshots_dir, '').count(os.sep)
                indent = ' ' * 2 * level
                print(f"{indent}{os.path.basename(root)}/")
                subindent = ' ' * 2 * (level + 1)
                for file in files:
                    filepath = os.path.join(root, file)
                    size = os.path.getsize(filepath)
                    mtime = datetime.fromtimestamp(os.path.getmtime(filepath))
                    print(f"{subindent}{file} ({size} bytes, {mtime.strftime('%H:%M:%S')})")
        else:
            print(f"  截图目录不存在: {screenshots_dir}")
    else:
        print("  没有检测到目标窗口，跳过截图测试")

    print("\n" + "-"*80)
    print("步骤 6: 测试调度器添加任务")
    print("-"*80)

    test_counter = [0]
    stop_event = Event()

    def test_task():
        test_counter[0] += 1
        now = datetime.now().strftime("%H:%M:%S.%f")[:-3]
        print(f"  [{now}] 测试任务执行 (第 {test_counter[0]} 次)")
        if test_counter[0] >= 3:
            stop_event.set()

    print("\n启动调度器...")
    sched.start()
    print(f"  - 调度器状态: {sched.is_running()}")

    print("\n添加定时任务 (每2秒执行一次)...")
    job_id = "diagnose_test_job"
    if sched.add_interval_job(job_id, test_task, 2):
        print(f"  - 任务添加成功")
        print(f"  - 当前任务数: {len(sched.get_jobs())}")
        print(f"\n等待任务执行 (最多10秒，执行3次后自动停止)...")

        start_time = time.time()
        while not stop_event.is_set() and time.time() - start_time < 10:
            time.sleep(0.1)

        print(f"\n任务执行次数: {test_counter[0]}")
    else:
        print("  - 任务添加失败")

    print("\n清理任务...")
    sched.remove_job(job_id)
    sched.stop()
    print(f"  - 调度器状态: {sched.is_running()}")

    print("\n" + "-"*80)
    print("步骤 7: 完整启动所有服务并观察")
    print("-"*80)

    print("\n注意：由于完整启动需要较长时间，这里只演示关键步骤")
    print("\n完整启动流程是:")
    print("  1. process_monitor.start_monitoring()  # 启动进程监控 (每5秒检查)")
    print("  2. scheduler.start()                    # 启动调度器")
    print("  3. screenshot_manager.start_scheduled_screenshots()  # 添加定时截图任务")

    print("\n" + "="*80)
    print("诊断完成")
    print("="*80)

    print("\n关键发现:")
    print("  1. 当前日志级别是 INFO，但 _scheduled_screenshot_task 使用的是 DEBUG 级别")
    print("  2. 需要确保:")
    print("     - 调度器已启动 (scheduler.start())")
    print("     - 任务已添加 (add_interval_job 返回 True)")
    print("     - process_monitor 已检测到窗口并有监控记录")
    print("  3. 每次截图都会保存到 screenshots/<window_id>/ 目录下")


if __name__ == "__main__":
    diagnose_step_by_step()
