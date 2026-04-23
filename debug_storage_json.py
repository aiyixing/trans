"""
调试脚本：直接检查 storage.json 的内容和结构
"""

import json
import os

def debug_storage_json():
    storage_json_path = os.path.join(
        os.environ.get("APPDATA", ""),
        "Trae CN",
        "User",
        "globalStorage",
        "storage.json"
    )
    
    print(f"检查文件路径: {storage_json_path}")
    print(f"文件是否存在: {os.path.exists(storage_json_path)}")
    
    if not os.path.exists(storage_json_path):
        print("错误：文件不存在！")
        return
    
    print("\n" + "="*80)
    print("文件内容预览（前2000字符）:")
    print("="*80)
    
    with open(storage_json_path, "r", encoding="utf-8") as f:
        content = f.read()
        print(content[:2000])
        if len(content) > 2000:
            print(f"\n... 还有 {len(content) - 2000} 字符")
    
    print("\n" + "="*80)
    print("解析为 JSON:")
    print("="*80)
    
    try:
        with open(storage_json_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        
        print(f"JSON 类型: {type(data)}")
        
        if isinstance(data, dict):
            print(f"顶级键: {list(data.keys())}")
            
            if "openedWindows" in data:
                opened_windows = data["openedWindows"]
                print(f"\nopenedWindows 类型: {type(opened_windows)}")
                if isinstance(opened_windows, list):
                    print(f"openedWindows 数量: {len(opened_windows)}")
                    for i, win in enumerate(opened_windows):
                        print(f"\n窗口 {i + 1}:")
                        print(f"  类型: {type(win)}")
                        if isinstance(win, dict):
                            print(f"  键: {list(win.keys())}")
                            for key, value in win.items():
                                if key == "uiState":
                                    print(f"  {key}: {value}")
                                else:
                                    print(f"  {key}: {value[:100] if isinstance(value, str) and len(value) > 100 else value}")
                else:
                    print(f"openedWindows 不是列表! 内容: {opened_windows}")
            else:
                print("\n警告: 没有找到 'openedWindows' 键!")
                print(f"\n完整数据结构:")
                for key, value in data.items():
                    print(f"  {key}: {type(value)}")
                    if isinstance(value, (dict, list)):
                        print(f"    预览: {str(value)[:200]}")
                    
        elif isinstance(data, list):
            print(f"JSON 是列表，长度: {len(data)}")
            for i, item in enumerate(data[:3]):
                print(f"\n项目 {i}:")
                print(f"  类型: {type(item)}")
                if isinstance(item, dict):
                    print(f"  键: {list(item.keys())}")
        else:
            print(f"JSON 是其他类型: {data}")
            
    except json.JSONDecodeError as e:
        print(f"JSON 解析错误: {e}")
        print("\n尝试寻找 openedWindows 在文本中的位置...")
        idx = content.find("openedWindows")
        if idx >= 0:
            start = max(0, idx - 50)
            end = min(len(content), idx + 200)
            print(f"\n在位置 {idx} 附近找到 'openedWindows':")
            print(content[start:end])


if __name__ == "__main__":
    debug_storage_json()
