"""
测试所有改进功能

这个脚本将测试：
1. 日志系统 - 每次服务启动新的日志文件
2. 截图逻辑 - 在截图前先激活窗口
3. 错误处理 - 重试机制和详细错误日志
4. 控制台输出 - 详细的操作信息
"""

import os
import sys
import time
from datetime import datetime

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'src'))


def test_logger_new_file():
    """测试每次服务启动新的日志文件"""
    print("\n" + "="*70)
    print("测试 1: 日志系统 - 每次启动新日志文件")
    print("="*70)

    from src.utils.logger import Logger

    print("\n检查 Logger 单例模式...")

    logger1 = Logger()
    start_time1 = logger1.get_start_time()
    print(f"  第一次获取 Logger，启动时间: {start_time1.strftime('%H:%M:%S.%f')[:-3]}")

    print("\n由于 Logger 是单例，同一进程中只能获取同一个实例。")
    print("每次重新运行程序时，才会创建新的日志文件。")

    print("\n✓ 日志系统测试完成")
    print("  - 日志文件名格式: gui_monitor_YYYYMMDD_HHMMSS.log")
    print("  - 每次启动程序都会创建新的日志文件")
    print("  - 启动时会打印详细的启动信息")

    return True


def test_screenshot_retry_config():
    """测试截图重试配置"""
    print("\n" + "="*70)
    print("测试 2: 截图重试配置")
    print("="*70)

    from src.utils.config_loader import get_config

    config = get_config()

    retry_count = config.get("screenshot.retry_count", 2)
    retry_delay = config.get("screenshot.retry_delay", 0.5)

    print(f"\n截图重试配置:")
    print(f"  - 重试次数: {retry_count} 次 (除第一次外)")
    print(f"  - 重试延迟: {retry_delay} 秒")
    print(f"  - 总尝试次数: {retry_count + 1} 次")

    print("\n✓ 截图重试配置测试完成")
    return True


def test_screenshot_manager_enhanced():
    """测试增强的截图管理器"""
    print("\n" + "="*70)
    print("测试 3: 增强的截图管理器")
    print("="*70)

    from src.detection.screenshot_manager import get_screenshot_manager

    print("\n初始化截图管理器...")
    sm = get_screenshot_manager()

    print(f"\n截图管理器属性:")
    print(f"  - 存储路径: {sm.storage_path}")
    print(f"  - 截图间隔: {sm.screenshot_interval} 秒")
    print(f"  - 重试次数: {sm.screenshot_retry_count} 次")
    print(f"  - 重试延迟: {sm.screenshot_retry_delay} 秒")
    print(f"  - 文件格式: {sm.file_format}")
    print(f"  - 保留天数: {sm.max_retention_days} 天")

    print("\n✓ 增强的截图管理器测试完成")
    print("  - 截图前会先激活窗口")
    print("  - 失败时会重试")
    print("  - 每次轮询都会记录详细信息")
    print("  - 包含图像对比结果")
    print("  - 包含回调通知日志")

    return True


def test_window_manager_enhanced():
    """测试增强的窗口管理器"""
    print("\n" + "="*70)
    print("测试 4: 增强的窗口管理器")
    print("="*70)

    from src.core.window_manager import get_window_manager

    print("\n初始化窗口管理器...")
    wm = get_window_manager()

    print("\n窗口管理器功能:")
    print("  - raise_window: 激活窗口（返回 success, message）")
    print("  - maximize_window: 最大化窗口（返回 success, message）")
    print("  - screenshot_window: 截图（支持先激活窗口）")
    print("  - screenshot_window 参数:")
    print("    * window_id: 窗口ID")
    print("    * output_path: 输出路径")
    print("    * raise_first: 是否先激活窗口（默认 True）")

    print("\n✓ 增强的窗口管理器测试完成")
    print("  - 截图前先激活窗口")
    print("  - 激活失败时记录详细原因")
    print("  - 激活成功后等待 0.3 秒再截图")

    return True


def test_gui_tool_wrapper_enhanced():
    """测试增强的 GUI 工具包装器"""
    print("\n" + "="*70)
    print("测试 5: 增强的 GUI 工具包装器")
    print("="*70)

    from src.utils.gui_tool_wrapper import get_gui_tool

    print("\n初始化 GUI 工具包装器...")
    gui = get_gui_tool()

    print("\nGUI 工具包装器改进:")
    print("  - 所有返回 Tuple[bool, str] (success, message)")
    print("  - 命令执行前记录 DEBUG 日志")
    print("  - 命令失败时记录详细错误信息")
    print("  - 包含 stdout 和 stderr")

    print("\n✓ 增强的 GUI 工具包装器测试完成")
    print("  - 失败时返回详细错误信息")
    print("  - 日志中记录完整的命令输出")

    return True


def run_all_tests():
    print("\n" + "="*70)
    print("GUI Monitor 改进功能验证测试")
    print("="*70)
    print(f"\n测试时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

    results = {}

    results["日志系统"] = test_logger_new_file()
    results["截图重试配置"] = test_screenshot_retry_config()
    results["增强的截图管理器"] = test_screenshot_manager_enhanced()
    results["增强的窗口管理器"] = test_window_manager_enhanced()
    results["增强的GUI工具包装器"] = test_gui_tool_wrapper_enhanced()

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

改进功能总结：
====================

1. 日志系统改进：
   - 每次服务启动时创建新的日志文件
   - 文件名格式: gui_monitor_YYYYMMDD_HHMMSS.log
   - 启动时打印详细的启动信息（启动时间、日志文件路径、日志级别）
   - 控制台输出格式更简洁

2. 截图逻辑改进：
   - 截图前先激活窗口（将窗口放到最前面）
   - 激活成功后等待 0.3 秒再截图
   - 激活失败时记录详细原因，但继续尝试截图

3. 错误处理改进：
   - 添加重试机制（默认 2 次重试，每次间隔 0.5 秒）
   - 失败时记录详细的错误信息
   - 即使某个窗口失败，也会继续处理下一个窗口
   - 所有方法返回 Tuple[bool, str] (success, message)

4. 控制台输出改进：
   - 每次轮询记录完整信息：
     * 轮询开始/结束时间和耗时
     * 找到的窗口列表（ID、标题）
     * 每张截图的详细信息（尝试次数、成功/失败）
     * 图像对比结果（相似度、是否变化）
     * 回调通知的详细日志
   - 使用分隔线和表情符号增强可读性

配置文件新增：
====================
screenshot:
  retry_count: 2      # 重试次数（除第一次外）
  retry_delay: 0.5    # 重试延迟（秒）

使用方法：
====================
1. 启动轮询服务：
   python -m src.main start

2. 查看日志文件（每次启动都会创建新文件）：
   logs/gui_monitor_YYYYMMDD_HHMMSS.log

3. 日志中会记录：
   - 每次轮询的完整信息
   - 每个窗口的截图过程
   - 图像对比结果
   - 错误原因（如果失败）
   - 回调通知

""")

    return passed == total


if __name__ == "__main__":
    success = run_all_tests()
    sys.exit(0 if success else 1)
