import time
import sys
from datetime import datetime

print("="*70)
print("  快捷键管理器测试")
print("="*70)

try:
    import keyboard
    print("  [OK] keyboard 库已安装")
except ImportError as e:
    print(f"  [ERROR] keyboard 库未安装: {e}")
    sys.exit(1)

print("\n  测试快捷键功能:")
print("  - Ctrl+Shift+Q: 紧急终止程序")
print("  - Ctrl+Shift+P: 暂停/继续")
print("  - Ctrl+Shift+I: 显示状态")
print("\n  请按下 Ctrl+Shift+I 来测试快捷键...")
print("="*70)

is_paused = False
running = True

def handle_emergency_exit():
    global running
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]
    print(f"\n{'='*70}")
    print(f"  [紧急终止] 检测到快捷键: Ctrl+Shift+Q")
    print(f"  [紧急终止] 时间: {timestamp}")
    print(f"{'='*70}")
    running = False

def handle_pause_resume():
    global is_paused
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]
    is_paused = not is_paused
    print(f"\n{'='*70}")
    if is_paused:
        print(f"  [暂停] 检测到快捷键: Ctrl+Shift+P")
    else:
        print(f"  [继续] 检测到快捷键: Ctrl+Shift+P")
    print(f"  时间: {timestamp}")
    print(f"{'='*70}")

def handle_show_status():
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]
    print(f"\n{'='*70}")
    print(f"  [状态查询] 检测到快捷键: Ctrl+Shift+I")
    print(f"  时间: {timestamp}")
    print(f"  暂停状态: {'已暂停' if is_paused else '正常运行'}")
    print(f"{'='*70}")

try:
    keyboard.add_hotkey('ctrl+shift+q', handle_emergency_exit, suppress=False)
    keyboard.add_hotkey('ctrl+shift+p', handle_pause_resume, suppress=False)
    keyboard.add_hotkey('ctrl+shift+i', handle_show_status, suppress=False)
    print("\n  [OK] 快捷键已注册")
except Exception as e:
    print(f"\n  [ERROR] 注册快捷键失败: {e}")
    print("  可能需要以管理员身份运行程序")
    sys.exit(1)

print("\n  快捷键监听已启动...")
print("  按 Ctrl+C 或 Ctrl+Shift+Q 退出\n")

try:
    while running:
        time.sleep(1)
        print(f"\r  运行中... (状态: {'暂停' if is_paused else '正常'})", end="")
except KeyboardInterrupt:
    print("\n\n  [Ctrl+C] 检测到键盘中断，退出...")

print("\n" + "="*70)
print("  测试结束")
print("="*70)
