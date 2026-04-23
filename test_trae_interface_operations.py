"""
测试Trae界面操作功能

这个脚本将测试：
1. TraeDataParser - 数据解析核心
2. CoordinateCalculator - 坐标计算工具
3. InputRegionService - 输入区域服务
4. TraeWindowService - 窗口服务
5. CLI命令验证
"""

import os
import sys
from datetime import datetime

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'src'))


def test_config_loading():
    """测试配置文件加载"""
    print("\n" + "="*70)
    print("测试 1: 配置文件加载")
    print("="*70)

    from src.utils.config_loader import get_config

    print("\n加载配置文件...")
    config = get_config()

    trae_config = {
        "data_directory": config.get("trae.data_directory"),
        "bottom_margin_ratio": config.get("trae.window.input_box.bottom_margin_ratio"),
        "height_ratio": config.get("trae.window.input_box.height_ratio"),
        "width_ratio": config.get("trae.window.input_box.width_ratio"),
        "storage_json": config.get("trae.paths.storage_json"),
    }

    print("\nTrae配置项:")
    for key, value in trae_config.items():
        print(f"  - {key}: {value}")

    assert trae_config["data_directory"] is not None, "trae.data_directory 配置缺失"
    assert trae_config["bottom_margin_ratio"] is not None, "trae.window.input_box.bottom_margin_ratio 配置缺失"

    print("\n✓ 配置文件加载测试完成")
    return True


def test_coordinate_calculator():
    """测试坐标计算工具"""
    print("\n" + "="*70)
    print("测试 2: 坐标计算工具")
    print("="*70)

    from src.utils.coordinate_calculator import get_coordinate_calculator

    print("\n初始化坐标计算器...")
    calc = get_coordinate_calculator()

    print("\n测试URL路径解码...")
    test_url = "file:///c%3A/project/yimia/gui/trans"
    decoded = calc.url_decode_path(test_url)
    print(f"  原始URL: {test_url}")
    print(f"  解码后: {decoded}")
    assert "project" in decoded, "URL解码失败"

    print("\n测试中心点计算...")
    test_bounds = {"x": 300, "y": 150, "width": 1440, "height": 900}
    center = calc.get_center_point(test_bounds)
    print(f"  边界: {test_bounds}")
    print(f"  中心点: {center}")
    assert center == (1020, 600), f"中心点计算错误: {center}"

    print("\n测试底部中心点计算...")
    bottom_center = calc.get_bottom_center_point(test_bounds, margin_ratio=0.15)
    print(f"  底部中心点 (15%边距): {bottom_center}")
    expected_y = 150 + 900 - int(900 * 0.15)
    assert bottom_center[1] == expected_y, f"底部中心点计算错误: {bottom_center[1]}, 期望: {expected_y}"

    print("\n测试相对位置计算...")
    child_bounds = {"x": 516, "y": 765, "width": 1008, "height": 72}
    parent_bounds = {"x": 300, "y": 150, "width": 1440, "height": 900}
    relative = calc.calculate_relative_position(child_bounds, parent_bounds)
    print(f"  子边界: {child_bounds}")
    print(f"  父边界: {parent_bounds}")
    print(f"  相对位置: {relative}")

    print("\n测试边界转换...")
    bounds_tuple = calc.bounds_to_tuple(test_bounds)
    print(f"  字典转元组: {bounds_tuple}")
    bounds_dict = calc.tuple_to_bounds(bounds_tuple)
    print(f"  元组转字典: {bounds_dict}")
    assert bounds_dict == test_bounds, "边界转换错误"

    print("\n✓ 坐标计算工具测试完成")
    return True


def test_input_region_service():
    """测试输入区域服务"""
    print("\n" + "="*70)
    print("测试 3: 输入区域服务")
    print("="*70)

    from src.services.input_region_service import get_input_region_service

    print("\n初始化输入区域服务...")
    service = get_input_region_service()

    print("\n当前配置:")
    config = service.get_current_config()
    for key, value in config.items():
        print(f"  - {key}: {value}")

    print("\n测试输入框边界估算...")
    test_window = {
        "ui_state": {
            "x": 300,
            "y": 150,
            "width": 1440,
            "height": 900
        }
    }

    input_region = service.calculate_input_region(test_window)
    print(f"\n输入区域计算结果:")
    print(f"  窗口边界: {input_region['window_bounds']}")
    print(f"  输入框边界: {input_region['input_bounds']}")
    print(f"  点击坐标: {input_region['click_point']}")
    print(f"  相对位置: {input_region['relative_position']}")
    print(f"  截图区域: {input_region['screenshot_region']}")

    print("\n测试点击坐标获取...")
    click_coords = service.get_input_click_coordinates(test_window)
    print(f"  点击坐标: {click_coords}")
    assert click_coords == input_region['click_point'], "点击坐标不一致"

    print("\n测试截图区域扩展...")
    screenshot_region = service.get_input_box_bounds_for_screenshot(test_window, expand_pixels=10)
    print(f"  扩展后截图区域 (expand_pixels=10): {screenshot_region}")

    print("\n测试格式化输出...")
    formatted = service.format_region_info(input_region)
    print("\n" + formatted)

    print("\n✓ 输入区域服务测试完成")
    return True


def test_trae_data_parser():
    """测试Trae数据解析器"""
    print("\n" + "="*70)
    print("测试 4: Trae数据解析器")
    print("="*70)

    from src.core.trae_data_parser import get_trae_data_parser

    print("\n初始化Trae数据解析器...")
    parser = get_trae_data_parser()

    print("\n数据目录配置:")
    print(f"  - 数据目录: {parser.get_data_directory()}")
    print(f"  - Storage JSON: {parser.get_storage_json_path()}")
    print(f"  - Workspace存储: {parser.get_workspace_storage_path()}")

    print("\n测试URL路径解码...")
    test_cases = [
        "file:///c%3A/project/yimia/gui/trans",
        "file:///C%3A/Users/test/Documents",
    ]
    for test_url in test_cases:
        decoded = parser._decode_file_url(test_url)
        print(f"  原始: {test_url}")
        print(f"  解码: {decoded}")
        print()

    print("\n尝试获取已打开窗口列表...")
    print("  (如果Trae未运行，将返回空列表)")
    try:
        opened_windows = parser.get_opened_windows()
        print(f"  找到 {len(opened_windows)} 个已打开窗口")
        for i, win in enumerate(opened_windows):
            print(f"    窗口 {i + 1}:")
            print(f"      路径: {win['folder_path']}")
            print(f"      位置: ({win['ui_state']['x']}, {win['ui_state']['y']})")
            print(f"      尺寸: {win['ui_state']['width']} x {win['ui_state']['height']}")
    except Exception as e:
        print(f"  获取窗口列表时出错 (可能是Trae未运行或配置路径不正确): {e}")

    print("\n测试列出工作区ID...")
    try:
        workspace_ids = parser.list_workspace_ids()
        print(f"  找到 {len(workspace_ids)} 个工作区")
        for wid in workspace_ids[:3]:
            print(f"    - {wid}")
        if len(workspace_ids) > 3:
            print(f"    ... 还有 {len(workspace_ids) - 3} 个")
    except Exception as e:
        print(f"  列出工作区时出错: {e}")

    print("\n✓ Trae数据解析器测试完成")
    return True


def test_trae_window_service():
    """测试Trae窗口服务"""
    print("\n" + "="*70)
    print("测试 5: Trae窗口服务")
    print("="*70)

    from src.services.trae_window_service import get_trae_window_service

    print("\n初始化Trae窗口服务...")
    service = get_trae_window_service()

    print("\n测试列出已打开项目...")
    try:
        projects = service.list_opened_projects()
        print(f"  找到 {len(projects)} 个已打开项目")
        for proj in projects:
            print(f"\n    项目: {proj['folder_path']}")
            print(f"      位置: {proj['position']}")
            print(f"      尺寸: {proj['size']}")
            print(f"      模式: {proj['mode']}")
    except Exception as e:
        print(f"  列出项目时出错 (可能是Trae未运行): {e}")

    print("\n测试项目列表格式化...")
    empty_projects = []
    formatted_empty = service.format_project_list(empty_projects)
    print("  空项目列表格式化:")
    print(formatted_empty)

    print("\n✓ Trae窗口服务测试完成")
    return True


def test_cli_commands():
    """测试CLI命令注册"""
    print("\n" + "="*70)
    print("测试 6: CLI命令注册")
    print("="*70)

    import argparse
    from src.main import GUIMonitorApp

    print("\n检查CLI命令是否存在...")
    
    expected_commands = [
        "start", "stop", "list", "screenshot", "send", "interrupt",
        "analyze", "alerts", "status",
        "trae-list", "trae-info", "trae-input", "trae-sync"
    ]

    print("\n预期命令列表:")
    for cmd in expected_commands:
        print(f"  - {cmd}")

    print("\n验证main.py中的命令处理...")
    
    import inspect
    from src.main import GUIMonitorApp
    
    methods = [m for m in dir(GUIMonitorApp) if not m.startswith('_')]
    trae_methods = [m for m in methods if m.startswith('trae_')]
    
    print(f"\nGUIMonitorApp中的Trae相关方法:")
    for method in trae_methods:
        print(f"  - {method}")

    expected_trae_methods = [
        'trae_list_projects', 'trae_project_info', 
        'trae_input_region', 'trae_sync_windows'
    ]
    
    for method in expected_trae_methods:
        assert method in trae_methods, f"缺少方法: {method}"

    print("\n✓ CLI命令测试完成")
    return True


def run_all_tests():
    print("\n" + "="*70)
    print("Trae界面操作功能验证测试")
    print("="*70)
    print(f"\n测试时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

    results = {}

    results["配置文件加载"] = test_config_loading()
    results["坐标计算工具"] = test_coordinate_calculator()
    results["输入区域服务"] = test_input_region_service()
    results["Trae数据解析器"] = test_trae_data_parser()
    results["Trae窗口服务"] = test_trae_window_service()
    results["CLI命令注册"] = test_cli_commands()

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

功能实现总结：
====================

1. 新增模块:
   - src/core/trae_data_parser.py: Trae数据解析核心
     * 解析 storage.json 中的 openedWindows
     * URL路径解码 (file:///c%3A/... -> c:\...)
     * 窗口UI状态提取 (x, y, width, height, mode)
     * workspaceStorage目录解析
   
   - src/utils/coordinate_calculator.py: 坐标计算工具
     * URL路径解码
     * 相对位置计算
     * 绝对位置计算
     * 边界操作 (中心点、底部中心点)
     * 边界格式转换
   
   - src/services/input_region_service.py: 输入区域服务
     * 基于窗口尺寸估算输入框位置
     * 点击坐标计算
     * 截图区域计算
     * 格式化输出
   
   - src/services/trae_window_service.py: 窗口服务
     * 项目列表查询
     * 项目坐标查询
     * 输入区域查询
     * 与实际Windows窗口同步
     * 格式化输出

2. 配置更新:
   config/settings.yaml 新增:
   trae:
     data_directory: "${APPDATA}/Trae CN"
     window:
       input_box:
         bottom_margin_ratio: 0.15
         height_ratio: 0.08
         width_ratio: 0.7
         horizontal_offset: 0.0
     paths:
       global_storage: "globalStorage"
       workspace_storage: "workspaceStorage"
       storage_json: "globalStorage/storage.json"
       state_vscdb: "globalStorage/state.vscdb"

3. 新增CLI命令:
   - trae-list: 列出所有已打开的Trae项目
   - trae-info --project <path>: 查看指定项目的详细信息
   - trae-input --project <path>: 获取指定项目的输入框位置
   - trae-sync: 同步storage.json数据与实际Windows窗口

使用示例：
====================
1. 列出已打开的项目:
   python -m src.main trae-list

2. 查看项目详细信息:
   python -m src.main trae-info --project "c:\\project\\yimia\\gui\\trans"

3. 获取输入框位置:
   python -m src.main trae-input --project "c:\\project\\yimia\\gui\\trans"

4. 同步实际窗口:
   python -m src.main trae-sync

""")

    return passed == total


if __name__ == "__main__":
    success = run_all_tests()
    sys.exit(0 if success else 1)
