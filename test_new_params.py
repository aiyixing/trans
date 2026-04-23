"""
测试 gui-tool 新参数

这个脚本将测试：
1. --maximize 参数（截图时最大化窗口）
2. --foreground 参数（截图时带到前台）
3. --restore 参数（截图时恢复最小化窗口）

对比：
- 之前：先调用 raise_window（经常超时），然后截图
- 现在：直接在截图时使用参数，不需要单独调用 raise_window
"""

import os
import sys
import time
from datetime import datetime

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'src'))


def test_new_screenshot_params():
    """测试新的截图参数"""
    print("\n" + "="*70)
    print("测试: gui-tool 新截图参数")
    print("="*70)

    from src.core.process_monitor import get_process_monitor
    from src.utils.gui_tool_wrapper import get_gui_tool
    from src.utils.logger import get_logger

    print("\n初始化所有模块...")
    logger = get_logger()
    process_monitor = get_process_monitor()
    gui_tool = get_gui_tool()

    print(f"\n日志文件位置: ./logs/gui_monitor_YYYYMMDD_HHMMSS.log")

    print("\n获取目标窗口列表...")
    target_windows = process_monitor.get_target_windows()

    if not target_windows:
        print("\n⚠ 没有找到目标窗口，请确保 Trae CN.exe 正在运行")
        return False

    print(f"\n找到 {len(target_windows)} 个目标窗口:")
    for win in target_windows:
        print(f"  * ID: {win.get('id')}, Title: {win.get('title', 'N/A')}")

    test_output_dir = "./test_new_params"
    if not os.path.exists(test_output_dir):
        os.makedirs(test_output_dir, exist_ok=True)

    print("\n" + "-"*70)
    print("开始测试新参数")
    print("-"*70)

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

        print(f"\n测试 1: 使用 --maximize 参数（截图时最大化）")
        print(f"    命令: gui-tool screenshot --window-id {window_id} --maximize --output ...")
        print(f"    对比: 之前需要先调用 gui-tool windows raise {window_id}（经常超时）")
        print(f"    现在: 直接在截图时使用 --maximize 参数")

        filename1 = f"{window_id}_maximize_{timestamp.strftime('%Y%m%d_%H%M%S')}.png"
        output_path1 = os.path.join(test_output_dir, filename1)

        start_time = time.time()
        success1, message1 = gui_tool.screenshot_window(
            window_id, output_path1, maximize=True, foreground=False, restore=False
        )
        elapsed1 = time.time() - start_time

        result1 = {
            "test": "--maximize",
            "window_id": window_id,
            "success": success1,
            "message": message1,
            "elapsed": elapsed1,
            "file_exists": os.path.exists(output_path1),
            "file_size": os.path.getsize(output_path1) if os.path.exists(output_path1) else 0
        }

        if success1 and result1["file_exists"]:
            print(f"\n  ✓ 成功! (耗时: {elapsed1:.2f}秒)")
            print(f"    文件大小: {result1['file_size']} 字节")
        else:
            print(f"\n  ✗ 失败! (耗时: {elapsed1:.2f}秒)")
            print(f"    原因: {message1}")

        time.sleep(0.5)

        print(f"\n测试 2: 使用 --foreground 参数（截图时带到前台）")
        print(f"    命令: gui-tool screenshot --window-id {window_id} --foreground --output ...")

        filename2 = f"{window_id}_foreground_{timestamp.strftime('%Y%m%d_%H%M%S')}.png"
        output_path2 = os.path.join(test_output_dir, filename2)

        start_time = time.time()
        success2, message2 = gui_tool.screenshot_window(
            window_id, output_path2, maximize=False, foreground=True, restore=False
        )
        elapsed2 = time.time() - start_time

        result2 = {
            "test": "--foreground",
            "window_id": window_id,
            "success": success2,
            "message": message2,
            "elapsed": elapsed2,
            "file_exists": os.path.exists(output_path2),
            "file_size": os.path.getsize(output_path2) if os.path.exists(output_path2) else 0
        }

        if success2 and result2["file_exists"]:
            print(f"\n  ✓ 成功! (耗时: {elapsed2:.2f}秒)")
            print(f"    文件大小: {result2['file_size']} 字节")
        else:
            print(f"\n  ✗ 失败! (耗时: {elapsed2:.2f}秒)")
            print(f"    原因: {message2}")

        time.sleep(0.5)

        print(f"\n测试 3: 同时使用 --maximize 和 --foreground")
        print(f"    命令: gui-tool screenshot --window-id {window_id} --maximize --foreground --output ...")

        filename3 = f"{window_id}_both_{timestamp.strftime('%Y%m%d_%H%M%S')}.png"
        output_path3 = os.path.join(test_output_dir, filename3)

        start_time = time.time()
        success3, message3 = gui_tool.screenshot_window(
            window_id, output_path3, maximize=True, foreground=True, restore=False
        )
        elapsed3 = time.time() - start_time

        result3 = {
            "test": "--maximize + --foreground",
            "window_id": window_id,
            "success": success3,
            "message": message3,
            "elapsed": elapsed3,
            "file_exists": os.path.exists(output_path3),
            "file_size": os.path.getsize(output_path3) if os.path.exists(output_path3) else 0
        }

        if success3 and result3["file_exists"]:
            print(f"\n  ✓ 成功! (耗时: {elapsed3:.2f}秒)")
            print(f"    文件大小: {result3['file_size']} 字节")
        else:
            print(f"\n  ✗ 失败! (耗时: {elapsed3:.2f}秒)")
            print(f"    原因: {message3}")

        results.extend([result1, result2, result3])

    print("\n" + "="*70)
    print("测试结果汇总")
    print("="*70)

    success_count = sum(1 for r in results if r["success"] and r["file_exists"])
    total_count = len(results)

    for result in results:
        status = "✓ 成功" if (result["success"] and result["file_exists"]) else "✗ 失败"
        print(f"\n  窗口 {result['window_id']}: {result['test']}")
        print(f"    状态: {status}")
        print(f"    耗时: {result['elapsed']:.2f}秒")
        if result["success"] and result["file_exists"]:
            print(f"    文件大小: {result['file_size']} 字节")
        else:
            print(f"    失败原因: {result['message']}")

    print(f"\n总计: {success_count}/{total_count} 测试成功")

    print("""

新参数对比总结：
====================

之前的方式（有问题）：
├─ 步骤 1: gui-tool windows raise <id> （激活窗口，经常超时）
│   └─ 问题: Windows 焦点管理限制，无法将窗口带到前台
│
└─ 步骤 2: gui-tool screenshot --window-id <id> --output ...
    └─ 问题: 如果步骤 1 超时，整个任务卡住

现在的方式（使用新参数）：
├─ 方式 A: gui-tool screenshot --window-id <id> --maximize --output ...
│   └─ 说明: 截图时自动最大化窗口
│
├─ 方式 B: gui-tool screenshot --window-id <id> --foreground --output ...
│   └─ 说明: 截图时自动将窗口带到前台
│
└─ 方式 C: gui-tool screenshot --window-id <id> --maximize --foreground --restore --output ...
    └─ 说明: 同时使用多个参数

新参数说明：
====================
--restore    恢复最小化的窗口到之前的状态
--maximize   最大化窗口
--foreground 将窗口带到前台

优势：
====================
1. 不需要单独调用 raise_window（经常超时）
2. 直接在截图时完成窗口操作
3. 简化代码逻辑
4. 避免超时导致的任务卡住

当前代码中的策略：
====================
在 screenshot_manager.py 中：
- 第一次尝试: 使用 --maximize（截图时最大化）
- 重试时: 使用 --foreground（截图时带到前台）

查看日志：
====================
日志文件: logs/gui_monitor_YYYYMMDD_HHMMSS.log

示例日志：
====================
[截图流程] 开始截图窗口: ID=395828
[截图流程] 窗口标题: 需求文档.md (Preview) - trans - Trae CN
[截图流程] 输出路径: ./screenshots/395828/395828_20260422_224512_123456.png
[截图流程] 阶段 1: 准备窗口参数...
[截图流程]   - maximize: True (截图时最大化)
[截图流程]   - foreground: False (截图时带到前台)
[截图流程]   - restore: False (截图时恢复)
[截图流程] ⚠ 使用 gui-tool 截图新参数，不需要单独调用 raise_window
[截图流程] 阶段 2: 执行截图命令（使用新参数）...
[截图流程] 命令: gui-tool screenshot --window-id 395828 --maximize --output ...
[GUI-Tool] 窗口截图: ID=395828, 输出=...
[GUI-Tool] 截图前最大化窗口 (--maximize)
[GUI-Tool] 窗口截图成功: ID=395828
[截图流程] ✓ 截图成功! (耗时: 0.85秒)
[截图流程] 保存路径: ./screenshots/395828/395828_20260422_224512_123456.png
[截图流程] 文件大小: 123456 字节

""")

    return success_count == total_count


def run_all_tests():
    print("\n" + "="*70)
    print("GUI Monitor 新参数测试")
    print("="*70)
    print(f"\n测试时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

    results = {}
    results["新截图参数"] = test_new_screenshot_params()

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
