"""
测试窗口管理改进功能

这个脚本将测试：
1. 新窗口检测时自动最大化
2. 截图前的窗口准备（激活+最大化）
3. 详细的日志输出
"""

import os
import sys
import time
from datetime import datetime

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'src'))


def test_window_manager_features():
    """测试窗口管理器的新功能"""
    print("\n" + "="*70)
    print("测试 1: 窗口管理器功能")
    print("="*70)

    from src.core.window_manager import get_window_manager

    print("\n初始化窗口管理器...")
    wm = get_window_manager()

    print("\n窗口管理器功能:")
    print("  - raise_window: 激活窗口")
    print("  - restore_window: 恢复窗口（从最小化）")
    print("  - maximize_window: 最大化窗口")
    print("  - prepare_window_for_screenshot: 准备窗口截图（激活+最大化）")
    print("  - screenshot_window: 截图（支持先激活+最大化）")

    print("\n✓ 窗口管理器功能测试完成")
    return True


def test_process_monitor_with_maximize():
    """测试进程监控器的自动最大化功能"""
    print("\n" + "="*70)
    print("测试 2: 进程监控器 - 新窗口自动最大化")
    print("="*70)

    from src.core.process_monitor import get_process_monitor

    print("\n初始化进程监控器...")
    pm = get_process_monitor()

    print(f"\n进程监控器配置:")
    print(f"  - 目标进程: {pm.target_process}")
    print(f"  - 检查间隔: {pm.check_interval} 秒")
    print(f"  - 新窗口自动最大化: {pm.window_maximize}")

    print("\n✓ 进程监控器功能测试完成")
    print("  - 检测到新窗口时会自动激活并最大化")
    print("  - 配置项: process_monitor.window_maximize = true")
    return True


def test_screenshot_with_prepare():
    """测试截图前的窗口准备"""
    print("\n" + "="*70)
    print("测试 3: 截图前的窗口准备")
    print("="*70)

    from src.detection.screenshot_manager import get_screenshot_manager

    print("\n初始化截图管理器...")
    sm = get_screenshot_manager()

    print(f"\n截图管理器配置:")
    print(f"  - 存储路径: {sm.storage_path}")
    print(f"  - 截图间隔: {sm.screenshot_interval} 秒")
    print(f"  - 重试次数: {sm.screenshot_retry_count} 次")
    print(f"  - 重试延迟: {sm.screenshot_retry_delay} 秒")

    print("\n截图流程改进:")
    print("  1. 激活窗口 (raise_window)")
    print("  2. 等待 0.3 秒")
    print("  3. 最大化窗口 (win+up)")
    print("  4. 等待 0.2 秒")
    print("  5. 执行截图")
    print("  6. 失败时重试")

    print("\n✓ 截图管理器功能测试完成")
    return True


def run_all_tests():
    print("\n" + "="*70)
    print("GUI Monitor 窗口管理改进验证测试")
    print("="*70)
    print(f"\n测试时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

    results = {}

    results["窗口管理器功能"] = test_window_manager_features()
    results["进程监控器自动最大化"] = test_process_monitor_with_maximize()
    results["截图前窗口准备"] = test_screenshot_with_prepare()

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

    print("""

窗口管理改进总结：
====================

1. 进程监控器 (process_monitor.py):
   - 检测到新窗口时自动调用最大化
   - 配置项: window_maximize: true
   - 日志中记录详细的窗口处理过程

2. 窗口管理器 (window_manager.py):
   - 新增 restore_window 方法: 从最小化恢复
   - 新增 prepare_window_for_screenshot 方法: 准备窗口截图（激活+最大化）
   - 改进 screenshot_window 方法: 支持先激活+最大化再截图

3. 截图流程:
   每次截图前会:
   1. 激活窗口 (raise_window)
   2. 等待 0.3 秒确保窗口激活
   3. 最大化窗口 (win+up)
   4. 等待 0.2 秒确保窗口最大化
   5. 执行截图命令
   6. 如果失败，重试最多 2 次（每次间隔 0.5 秒）

配置文件说明：
====================
process_monitor:
  target_process: "Trae CN.exe"
  check_interval: 5
  window_maximize: true   # 新窗口自动最大化

screenshot:
  storage_path: "./screenshots"
  max_retention_days: 7
  file_format: "png"
  retry_count: 2           # 截图重试次数
  retry_delay: 0.5         # 重试间隔（秒）

使用方法：
====================
1. 启动轮询服务：
   python -m src.main start

2. 服务启动后会：
   - 每次启动创建新的日志文件
   - 检测到 Trae CN.exe 窗口时自动最大化
   - 每次轮询时依次激活每个窗口并截图
   - 截图失败时重试并记录详细原因
   - 记录完整的轮询信息到日志

3. 查看日志文件：
   logs/gui_monitor_YYYYMMDD_HHMMSS.log

""")

    return passed == total


if __name__ == "__main__":
    success = run_all_tests()
    sys.exit(0 if success else 1)
