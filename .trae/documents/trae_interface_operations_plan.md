# Trae界面操作功能实现计划

## 1. 需求分析

### 1.1 功能需求
用户需要新增以下功能来操作已打开的Trae界面：
1. **列出已打开的项目** - 查看当前有哪些Trae项目被打开
2. **查看界面坐标** - 获取每个项目窗口的位置和尺寸信息
3. **确定输入区域** - 定位Trae界面中的聊天输入框位置，为截图、输入等操作做准备

### 1.2 技术要求
- 通过解析Trae的数据存储目录来获取这些信息，而非直接通过Windows API
- 所有路径配置都应放在配置文件中
- 发送文本记录（SQLite）不是核心功能，可选支持

## 2. 数据来源分析

### 2.1 Trae数据存储目录结构
```
%APPDATA%\Trae CN\
├── globalStorage\
│   ├── storage.json      # 核心数据，包含openedWindows
│   └── state.vscdb        # SQLite数据库，KEY-VALUE存储
├── workspaceStorage\
│   └── {workspace_id1\
│   │   └── workspace.json  # 项目对应的目录信息
│   └── {workspace_id2\
│       └── workspace.json
└── Backups\
    └── {backup_id}\
```

### 2.2 关键数据结构

#### 2.2.1 storage.json 中的 openedWindows
```json
{
  "folder": "file:///c%3A/project/yimia/gui/trans",
  "backupPath": "C:\\Users\\ai88\\AppData\\Roaming\\Trae CN\\Backups\\8f353a85c995ca9f23dd4405f94b9f2d",
  "uiState": {
    "mode": 0,
    "x": 300,
    "y": 150,
    "width": 1440,
    "height": 900
  }
}
```

**字段说明：**
- `folder`: 项目目录路径（URL编码）
- `backupPath`: 备份目录路径
- `uiState.x/y/width/height`: 窗口位置和尺寸
- `uiState.mode`: 窗口模式（0-普通，1-最大化等）

#### 2.2.2 workspace.json 结构
- 包含工作区元数据，用于关联workspace_id与实际项目路径

## 3. 现有项目分析

### 3.1 现有架构
项目已具备以下核心模块：
- `WindowManager`: 窗口管理（激活、最大化、截图等）
- `GUIController`: GUI操作（点击、输入、键盘操作等）
- `ProcessMonitor`: 进程监控
- `ScreenshotManager`: 截图管理

### 3.2 技术栈
- Python 3.x
- PyYAML: 配置管理
- Pillow: 图像处理
- APScheduler: 定时任务
- keyboard: 快捷键监听

### 3.3 配置文件结构
配置文件位于 `config/settings.yaml`，使用单例模式的 `ConfigLoader` 管理

## 4. 实现方案

### 4.1 架构设计

#### 4.1.1 模块划分

```
src/
├── core/
│   └── trae_data_parser.py      # Trae数据解析核心
├── services/
│   ├── trae_window_service.py    # Trae窗口服务
│   └── input_region_service.py # 输入区域定位服务
└── utils/
│   └── coordinate_calculator.py # 坐标计算工具
```

#### 4.1.2 核心类设计

**TraeDataParser (数据解析层）
- 职责：解析Trae数据目录的文件读取和解析
- 方法：
  - `parse_storage_json()`: 解析storage.json
  - `parse_workspace_json(workspace_id)`: 解析指定workspace的json
  - `get_opened_windows()`: 获取已打开窗口列表
  - `get_window_ui_state(folder_path)`: 获取指定项目的UI状态

**TraeWindowService（窗口服务层）
- 职责：提供Trae窗口的高级操作接口
- 方法：
  - `list_opened_projects()`: 列出所有已打开项目
  - `get_project_coordinates(folder_path)`: 获取项目坐标信息
  - `get_window_by_project(folder_path)`: 根据项目路径获取窗口
  - `sync_with_actual_windows()`: 与实际Windows窗口同步

**InputRegionService（输入区域服务层）
- 职责：定位Trae界面中的聊天输入框
- 方法：
  - `calculate_input_region(window_info)`: 计算输入框区域
  - `get_input_click_coordinates(window_info)`: 获取输入框点击坐标
  - `estimate_input_box_bounds(window_bounds)`: 估算输入框边界

**CoordinateCalculator（坐标计算工具）
- 职责：坐标转换和计算
- 方法：
  - `url_decode_path(encoded_path)`: URL解码路径
  - `calculate_relative_position(absolute_bounds, parent_bounds)`: 计算相对位置
  - `scale_coordinates(coordinates, scale_factor)`: 缩放坐标

### 4.2 配置项扩展

在 `config/settings.yaml` 新增配置：

```yaml
trae:
  # Trae数据存储目录
  data_directory: "${APPDATA}/Trae CN
  
  # 窗口相关配置
  window:
    # 输入框位置估算参数（相对于窗口的比例）
    input_box:
      # 输入框距底部高度比例: 0.15  # 距底部15%窗口高度
      # 输入框高度比例
      height_ratio: 0.08
      # 输入框宽度比例
      width_ratio: 0.7
      # 水平居中偏移
      horizontal_offset: 0.0
  
  # 数据文件路径配置（相对于data_directory）
  paths:
    global_storage: "globalStorage"
    workspace_storage: "workspaceStorage"
    storage_json: "globalStorage/storage.json"
    state_vscdb: "globalStorage/state.vscdb"
```

### 4.3 实现步骤

#### 阶段1：基础数据解析层
1. 创建 `src/core/trae_data_parser.py`
   - 实现storage.json解析
   - 实现workspace.json解析
   - 实现URL路径解码
   - 实现窗口UI状态提取

2. 更新 `config/settings.yaml`
   - 添加Trae数据目录配置
   - 添加输入框估算参数配置

#### 阶段2：坐标计算与输入区域定位
3. 创建 `src/utils/coordinate_calculator.py`
   - 实现坐标转换工具函数
   - 实现相对位置计算

4. 创建 `src/services/input_region_service.py`
   - 实现基于窗口尺寸的输入框位置估算
   - 提供点击坐标计算
   - 提供区域边界计算

#### 阶段3：服务层整合
5. 创建 `src/services/trae_window_service.py`
   - 整合数据解析和坐标计算
   - 提供项目列表查询接口
   - 提供项目坐标查询接口
   - 实现与实际Windows窗口的关联

6. 更新 `src/main.py`
   - 添加新的CLI命令：
     - `trae-list`: 列出已打开的Trae项目
     - `trae-info`: 查看指定项目的详细信息
     - `trae-input`: 获取指定项目的输入框位置
   - 集成新服务到主应用

#### 阶段4：测试与文档
7. 创建测试文件
8. 编写使用示例

## 5. 接口设计

### 5.1 CLI接口

#### 5.1.1 trae-list 命令
```bash
python -m src.main trae-list
```
输出示例：
```
已打开的Trae项目:
1. 项目路径: c:\project\yimia\gui\trans
   窗口位置: (300, 150)
   窗口尺寸: 1440 x 900
   工作区ID: 8f353a85c995ca9f23dd4405f94b9f2d
```

#### 5.1.2 trae-info 命令
```bash
python -m src.main trae-info --project "c:\project\yimia\gui\trans"
```
输出示例：
```
项目信息:
  路径: c:\project\yimia\gui\trans
  备份路径: C:\Users\ai88\AppData\Roaming\Trae CN\Backups\8f353a85c995ca9f23dd4405f94b9f2d

窗口UI状态:
  位置: X=300, Y=150
  尺寸: 宽度=1440, 高度=900
  模式: 普通模式

输入框估算位置:
  点击坐标: (720, 780)  # 窗口中心点，高度的85%位置
  区域边界: 左=216, 上=756, 右=1224, 下=828
  相对位置: 水平居中，距底部15%窗口高度
```

#### 5.1.3 trae-input 命令
```bash
python -m src.main trae-input --project "c:\project\yimia\gui\trans"
```
输出示例：
```
输入框位置信息:
  窗口坐标系统:
    绝对点击位置: (720, 780)
    区域边界: (216, 756, 1224, 828)
  
  相对窗口比例:
    水平位置: 50.0% (居中)
    垂直位置: 86.7% (距底部13.3%)
  
  推荐操作:
    点击坐标: (720, 780)
    截图区域: (216, 756, 1008, 72)  # x, y, width, height
```

### 5.2 Python API接口

#### 5.2.1 TraeDataParser
```python
from src.core.trae_data_parser import TraeDataParser

parser = TraeDataParser()

# 获取所有已打开窗口
windows = parser.get_opened_windows()
# 返回: List[Dict] 包含folder, backupPath, uiState等

# 获取指定项目的UI状态
ui_state = parser.get_window_ui_state("c:\\project\\yimia\\gui\\trans")
# 返回: {'x': 300, 'y': 150, 'width': 1440, 'height': 900, 'mode': 0}

# 解析workspace信息
workspace_info = parser.parse_workspace_json("workspace_id")
```

#### 5.2.2 TraeWindowService
```python
from src.services.trae_window_service import TraeWindowService

service = TraeWindowService()

# 列出所有已打开项目
projects = service.list_opened_projects()
# 返回: List[ProjectInfo] 包含路径、坐标、尺寸等

# 获取项目详细信息
project_info = service.get_project_coordinates("c:\\project\\yimia\\gui\\trans")
# 返回: ProjectInfo对象

# 与实际Windows窗口同步
service.sync_with_actual_windows()
```

#### 5.2.3 InputRegionService
```python
from src.services.input_region_service import InputRegionService

input_service = InputRegionService()

# 计算输入框区域
window_bounds = {'x': 300, 'y': 150, 'width': 1440, 'height': 900}
input_region = input_service.calculate_input_region(window_bounds)
# 返回: {'click_point': (720, 780), 'bounds': (216, 756, 1224, 828)}

# 获取点击坐标
click_coords = input_service.get_input_click_coordinates(window_bounds)
# 返回: (720, 780)
```

## 6. 风险与考虑

### 6.1 技术风险
1. **storage.json格式变化**
   - 风险：Trae更新可能改变JSON结构
   - 应对：添加健壮的解析逻辑，字段不存在时返回默认值或抛出明确错误

2. **窗口坐标与实际窗口不同步**
   - 风险：storage.json中的坐标可能是历史数据，与实际窗口位置不符
   - 应对：
     - 提供`sync_with_actual_windows()`方法
     - 在CLI输出中提示用户注意数据可能滞后
     - 可选择使用Windows API获取实时坐标作为补充

3. **输入框位置估算不准确**
   - 风险：Trae界面布局变化导致估算失效
   - 应对：
     - 配置化估算参数，便于调整
     - 提供手动校准机制
     - 结合图像识别（可选后续优化）

### 6.2 兼容性考虑
1. **多平台支持**
   - 当前仅支持Windows（Trae CN是Windows应用）
   - 路径处理使用os.path模块确保跨平台兼容

2. **Trae版本兼容性**
   - 针对Trae CN的特定版本
   - 预留版本检测和适配接口

### 6.3 性能考虑
1. **文件读取频率**
   - storage.json可能频繁变化
   - 实现缓存机制，避免重复读取
   - 提供刷新方法

2. **JSON解析性能**
   - 文件通常较小，性能影响可忽略
   - 使用标准json模块

## 7. 测试计划

### 7.1 单元测试
1. **TraeDataParser测试**
   - 测试storage.json解析
   - 测试URL路径解码
   - 测试错误处理（文件不存在、格式错误）

2. **CoordinateCalculator测试**
   - 测试坐标转换
   - 测试相对位置计算

3. **InputRegionService测试**
   - 测试输入框位置估算
   - 测试不同窗口尺寸下的计算

### 7.2 集成测试
1. **TraeWindowService测试**
   - 测试完整流程：读取→解析→计算
   - 测试与实际窗口的同步

### 7.3 CLI测试
1. **命令行参数解析测试
   - trae-list命令
   - trae-info命令
   - trae-input命令

## 8. 后续优化方向

### 8.1 短期优化（1-2周）
1. **实时窗口同步
   - 结合Windows API获取实时窗口位置
   - 实现storage.json数据与实际窗口的关联

2. **输入框位置校准
   - 添加手动校准功能
   - 保存校准后的位置配置

### 8.2 中期优化（1个月）
1. **图像识别定位**
   - 使用模板匹配或OCR定位输入框
   - 提高定位精度

2. **多窗口管理**
   - 支持多个Trae窗口同时操作
   - 窗口切换和焦点管理

### 8.3 长期优化（3个月）
1. **智能交互**
   - 基于历史操作的智能定位
   - 学习用户习惯

2. **插件化架构**
   - 支持不同IDE/编辑器的适配
   - 模块化扩展

## 9. 实施时间表

| 阶段 | 任务 | 优先级 |
|------|------|--------|
| 阶段1 | 基础数据解析层 | 高 |
| 阶段2 | 坐标计算与输入区域定位 | 高 |
| 阶段3 | 服务层整合与CLI | 高 |
| 阶段4 | 测试与文档 | 中 |

## 10. 验收标准

1. **功能验收**
   - [ ] 能正确解析storage.json并列出已打开项目
   - [ ] 能正确提取窗口坐标和尺寸
   - [ ] 能合理估算输入框位置
   - [ ] CLI命令正常工作

2. **代码质量验收**
   - [ ] 代码符合项目现有风格
   - [ ] 有适当的错误处理
   - [ ] 配置项完整
   - [ ] 无明显性能问题

3. **文档验收**
   - [ ] 测试用例覆盖主要场景
   - [ ] 使用示例清晰
