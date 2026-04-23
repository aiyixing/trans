"""
测试日志记录功能

这个脚本将测试：
1. 激活窗口的日志记录
2. 超时/失败的日志记录
3. 跳过激活后的处理日志
4. 截图的详细日志
"""

import os
import sys
import time
from datetime import datetime

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'src'))


def test_complete_logging():
    """测试完整的日志记录流程"""
    print("\n" + "="*70)
    print("测试: 完整日志记录流程")
    print("="*70)

    from src.core.window_manager import get_window_manager
    from src.core.process_monitor import get_process_monitor
    from src.detection.screenshot_manager import get_screenshot_manager
    from src.utils.logger import get_logger

    print("\n初始化所有模块...")
    logger = get_logger()
    process_monitor = get_process_monitor()
    window_manager = get_window_manager()
    screenshot_manager = get_screenshot_manager()

    print(f"\n日志文件位置: {logger.log_file}")

    print("\n获取目标窗口列表...")
    target_windows = process_monitor.get_target_windows()

    if not target_windows:
        print("\n⚠ 没有找到目标窗口，请确保 Trae CN.exe 正在运行")
        return False

    print(f"\n找到 {len(target_windows)} 个目标窗口:")
    for win in target_windows:
        print(f"  * ID: {win.get('id')}, Title: {win.get('title', 'N/A')}")

    print("\n" + "-"*70)
    print("开始测试完整的截图流程（包括日志记录）")
    print("-"*70)

    test_output_dir = "./test_log_screenshots"
    if not os.path.exists(test_output_dir):
        os.makedirs(test_output_dir, exist_ok=True)

    results = []

    for win in target_windows:
        window_id = win.get('id')
        window_title = win.get('title', 'Unknown')

        if window_id is None:
            continue

        print(f"\n{'='*60}")
        print(f"测试窗口: ID={window_id}")
        print(f"窗口标题: {window_title}")
        print(f"{'='*60}")

        timestamp = datetime.now()
        timestamp_str = timestamp.strftime("%Y%m%d_%H%M%S_%f")
        output_path = os.path.join(test_output_dir, f"{window_id}_{timestamp_str}.png")

        print(f"\n输出路径: {output_path}")

        print(f"\n步骤 1: 尝试激活窗口 (1秒超时)...")
        print(f"         ├─ 成功 → 等待 → 截图")
        print(f"         └─ 超时/失败 → 跳过激活，直接截图")

        start_time = time.time()
        success, message = window_manager.screenshot_window(
            window_id, output_path, prepare_window=True
        )
        elapsed = time.time() - start_time

        result = {
            "window_id": window_id,
            "window_title": window_title,
            "success": success,
            "message": message,
            "elapsed": elapsed,
            "file_exists": os.path.exists(output_path),
            "file_size": os.path.getsize(output_path) if os.path.exists(output_path) else 0
        }

        results.append(result)

        if success and result["file_exists"]:
            print(f"\n✓ 截图成功!")
            print(f"  耗时: {elapsed:.2f}秒")
            print(f"  文件大小: {result['file_size']} 字节")
            print(f"  保存路径: {output_path}")
        else:
            print(f"\n✗ 截图失败!")
            print(f"  耗时: {elapsed:.2f}秒")
            print(f"  失败原因: {message}")
            if not result["file_exists"]:
                print(f"  文件不存在")

    print("\n" + "="*70)
    print("测试结果汇总")
    print("="*70)

    success_count = sum(1 for r in results if r["success"] and r["file_exists"])
    total_count = len(results)

    for result in results:
        status = "✓ 成功" if (result["success"] and result["file_exists"]) else "✗ 失败"
        print(f"\n  窗口 {result['window_id']}: {status}")
        print(f"    标题: {result['window_title']}")
        print(f"    耗时: {result['elapsed']:.2f}秒")
        if result["success"] and result["file_exists"]:
            print(f"    文件大小: {result['file_size']} 字节")
        else:
            print(f"    失败原因: {result['message']}")

    print(f"\n总计: {success_count}/{total_count} 截图成功")

    print("""

日志记录说明：
====================

每次截图都会记录以下信息：

1. 窗口准备阶段 (prepare_window_for_screenshot):
   ├─ [窗口准备] 准备截图: ID=xxx, 标题=xxx
   ├─ 步骤 1: 尝试激活窗口...
   │   ├─ ✓ 窗口激活成功 (耗时: x.xx秒)
   │   └─ ✗ 窗口激活失败 (耗时: x.xx秒), 原因: 命令超时
   ├─ 如果超时:
   │   └─ ⚠ 激活窗口超时，跳过其他准备步骤
   │   └─ ⚠ 直接尝试截图（不激活窗口）
   └─ 窗口准备结果: xxx

2. 截图阶段 (screenshot_window):
   ├─ [截图流程] 开始截图窗口: ID=xxx
   ├─ [截图流程] 窗口标题: xxx
   ├─ [截图流程] 输出路径: xxx
   ├─ 阶段 1: 准备窗口...
   ├─ 阶段 2: 执行截图命令...
   ├─ 如果成功:
   │   ├─ ✓ 截图成功!
   │   ├─ 保存路径: xxx
   │   └─ 文件大小: xxx 字节
   └─ 如果失败:
       ├─ ✗ 截图失败!
       └─ 失败原因: xxx

3. 重试机制 (_take_screenshot_with_retry):
   ├─ 尝试 1/3...
   ├─ 尝试 2/3...
   ├─ 尝试 3/3...
   └─ 如果全部失败:
       └─ ✗ 截图失败，已尝试 3 次。最后错误: xxx

4. 轮询汇总 (_scheduled_screenshot_task):
   ├─ 第 N 次轮询开始
   ├─ 开始时间: xxx
   ├─ 找到 xxx 个窗口
   ├─ 对每个窗口执行截图
   ├─ 图像对比结果
   ├─ 轮询结束
   └─ 总计: 成功 x, 失败 x, 有变化 x

查看日志：
====================
日志文件位置: logs/gui_monitor_YYYYMMDD_HHMMSS.log

示例日志：
====================
[窗口准备] 准备截图: ID=395828, 标题=需求文档.md (Preview) - trans - Trae CN
[窗口准备] 步骤 1: 尝试激活窗口...
[激活窗口] 尝试激活窗口: ID=395828
[GUI-Tool] 激活窗口: ID=395828
[激活窗口] ✗ 窗口激活失败 (耗时: 1.01秒): ID=395828, 原因: 命令超时: 命令超时 (5秒)
[窗口准备] ✗ 激活窗口失败: 命令超时: 命令超时 (5秒)
[窗口准备] ⚠ 激活窗口超时，跳过其他准备步骤
[窗口准备] ⚠ 直接尝试截图（不激活窗口）
[截图流程] 窗口准备结果: 激活窗口超时，直接尝试截图
[截图流程] 阶段 2: 执行截图命令...
[GUI-Tool] 窗口截图: ID=395828, 输出=./test_log_screenshots/395828_20260422_224512_123456.png
[GUI-Tool] 窗口截图成功: ID=395828
[截图流程] ✓ 截图成功!
[截图流程] 保存路径: ./test_log_screenshots/395828_20260422_224512_123456.png
[截图流程] 文件大小: 123456 字节

""")

    return success_count == total_count


def run_all_tests():
    print("\n" + "="*70)
    print("GUI Monitor 日志记录测试")
    print("="*70)
    print(f"\n测试时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

    results = {}
    results["完整日志记录流程"] = test_complete_logging()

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

    return passed == total


if __name__ == "__main__":
    success = run_all_tests()
    sys.exit(0 if success else 1)
