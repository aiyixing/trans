"""
测试改进后的截图流程

这个脚本将测试：
1. 改进的截图流程（前置窗口 -> 失败则恢复/最大化 -> 再前置 -> 截图）
2. 详细的日志输出
3. 截图是否成功保存
"""

import os
import sys
import time
from datetime import datetime

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'src'))


def test_screenshot_with_improved_flow():
    """测试改进后的截图流程"""
    print("\n" + "="*70)
    print("测试: 改进后的截图流程")
    print("="*70)

    from src.core.window_manager import get_window_manager
    from src.core.process_monitor import get_process_monitor

    print("\n初始化窗口管理器...")
    wm = get_window_manager()

    print("\n初始化进程监控器...")
    pm = get_process_monitor()

    print("\n获取目标窗口列表...")
    target_windows = pm.get_target_windows()

    if not target_windows:
        print("\n⚠ 没有找到目标窗口，请确保 Trae CN.exe 正在运行")
        return False

    print(f"\n找到 {len(target_windows)} 个目标窗口:")
    for win in target_windows:
        print(f"  - ID: {win.get('id')}, Title: {win.get('title', 'N/A')}")

    print("\n" + "-"*70)
    print("开始测试截图流程...")
    print("-"*70)

    results = []
    test_output_dir = "./test_screenshots"

    if not os.path.exists(test_output_dir):
        os.makedirs(test_output_dir, exist_ok=True)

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

        success, message = wm.screenshot_window(
            window_id, output_path, prepare_window=True
        )

        result = {
            "window_id": window_id,
            "window_title": window_title,
            "success": success,
            "message": message,
            "file_exists": os.path.exists(output_path),
            "file_size": os.path.getsize(output_path) if os.path.exists(output_path) else 0
        }

        results.append(result)

        if success and result["file_exists"]:
            print(f"\n✓ 截图成功!")
            print(f"  文件大小: {result['file_size']} 字节")
            print(f"  保存路径: {output_path}")
        else:
            print(f"\n✗ 截图失败!")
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
        print(f"  窗口 {result['window_id']}: {status}")
        if result["success"] and result["file_exists"]:
            print(f"    文件: {result['file_size']} 字节")
        else:
            print(f"    原因: {result['message']}")

    print(f"\n总计: {success_count}/{total_count} 截图成功")

    print("""

截图流程总结：
====================

改进后的截图流程:
1. 尝试激活窗口 (raise_window)
   - 如果成功，等待 0.3 秒
   - 如果失败，继续下一步

2. 如果激活失败，尝试最大化窗口
   - 激活窗口
   - 等待 0.2 秒
   - 发送 win+up 按键
   - 等待 0.3 秒
   - 再次激活窗口

3. 如果最大化也失败，尝试恢复窗口
   - 激活窗口
   - 等待 0.1 秒
   - 发送 win+down 按键
   - 等待 0.3 秒
   - 再次激活窗口

4. 执行截图命令
   - 检查文件是否存在
   - 返回文件大小

5. 如果失败，重试最多 2 次
   - 每次间隔 0.5 秒

配置项：
====================
screenshot:
  retry_count: 2           # 重试次数
  retry_delay: 0.5         # 重试间隔

查看截图：
====================
测试截图保存在: ./test_screenshots/
正式截图保存在: ./screenshots/<window_id>/

""")

    return success_count == total_count


def run_all_tests():
    print("\n" + "="*70)
    print("GUI Monitor 改进截图流程测试")
    print("="*70)
    print(f"\n测试时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

    results = {}
    results["改进后的截图流程"] = test_screenshot_with_improved_flow()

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
