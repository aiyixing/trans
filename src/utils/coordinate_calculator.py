import os
from typing import Dict, Optional, Tuple, Union
from urllib.parse import unquote


class CoordinateCalculator:
    _instance = None
    _initialized = False

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        if CoordinateCalculator._initialized:
            return
        CoordinateCalculator._initialized = True

    def url_decode_path(self, encoded_path: str) -> str:
        if not encoded_path:
            return ""
        
        if encoded_path.startswith("file:///"):
            path = encoded_path[8:]
        elif encoded_path.startswith("file://"):
            path = encoded_path[7:]
        else:
            path = encoded_path
        
        path = unquote(path)
        path = path.replace("/", os.sep)
        
        if len(path) >= 2 and path[1] == ":":
            pass
        elif path.startswith(os.sep) and len(path) > 3 and path[2] == ":":
            path = path[1:]
        
        return path

    def calculate_relative_position(
        self, 
        absolute_bounds: Dict[str, int], 
        parent_bounds: Dict[str, int]
    ) -> Dict[str, float]:
        abs_x = absolute_bounds.get("x", 0)
        abs_y = absolute_bounds.get("y", 0)
        abs_width = absolute_bounds.get("width", 0)
        abs_height = absolute_bounds.get("height", 0)
        
        parent_x = parent_bounds.get("x", 0)
        parent_y = parent_bounds.get("y", 0)
        parent_width = parent_bounds.get("width", 1)
        parent_height = parent_bounds.get("height", 1)
        
        rel_x = (abs_x - parent_x) / parent_width if parent_width > 0 else 0.0
        rel_y = (abs_y - parent_y) / parent_height if parent_height > 0 else 0.0
        rel_width = abs_width / parent_width if parent_width > 0 else 0.0
        rel_height = abs_height / parent_height if parent_height > 0 else 0.0
        
        return {
            "x_ratio": rel_x,
            "y_ratio": rel_y,
            "width_ratio": rel_width,
            "height_ratio": rel_height
        }

    def calculate_absolute_position(
        self,
        relative_position: Dict[str, float],
        parent_bounds: Dict[str, int]
    ) -> Dict[str, int]:
        x_ratio = relative_position.get("x_ratio", 0.0)
        y_ratio = relative_position.get("y_ratio", 0.0)
        width_ratio = relative_position.get("width_ratio", 0.0)
        height_ratio = relative_position.get("height_ratio", 0.0)
        
        parent_x = parent_bounds.get("x", 0)
        parent_y = parent_bounds.get("y", 0)
        parent_width = parent_bounds.get("width", 0)
        parent_height = parent_bounds.get("height", 0)
        
        abs_x = int(parent_x + x_ratio * parent_width)
        abs_y = int(parent_y + y_ratio * parent_height)
        abs_width = int(width_ratio * parent_width)
        abs_height = int(height_ratio * parent_height)
        
        return {
            "x": abs_x,
            "y": abs_y,
            "width": abs_width,
            "height": abs_height
        }

    def scale_coordinates(
        self,
        coordinates: Dict[str, int],
        scale_factor: float
    ) -> Dict[str, int]:
        x = coordinates.get("x", 0)
        y = coordinates.get("y", 0)
        width = coordinates.get("width", 0)
        height = coordinates.get("height", 0)
        
        return {
            "x": int(x * scale_factor),
            "y": int(y * scale_factor),
            "width": int(width * scale_factor),
            "height": int(height * scale_factor)
        }

    def get_center_point(self, bounds: Dict[str, int]) -> Tuple[int, int]:
        x = bounds.get("x", 0)
        y = bounds.get("y", 0)
        width = bounds.get("width", 0)
        height = bounds.get("height", 0)
        
        center_x = x + width // 2
        center_y = y + height // 2
        
        return (center_x, center_y)

    def get_bottom_center_point(self, bounds: Dict[str, int], margin_ratio: float = 0.15) -> Tuple[int, int]:
        x = bounds.get("x", 0)
        y = bounds.get("y", 0)
        width = bounds.get("width", 0)
        height = bounds.get("height", 0)
        
        center_x = x + width // 2
        bottom_y = y + height - int(height * margin_ratio)
        
        return (center_x, bottom_y)

    def calculate_bounds_from_ratios(
        self,
        parent_bounds: Dict[str, int],
        x_ratio: float = 0.15,
        y_ratio: float = 0.8,
        width_ratio: float = 0.7,
        height_ratio: float = 0.08
    ) -> Dict[str, int]:
        parent_x = parent_bounds.get("x", 0)
        parent_y = parent_bounds.get("y", 0)
        parent_width = parent_bounds.get("width", 0)
        parent_height = parent_bounds.get("height", 0)
        
        child_x = int(parent_x + parent_width * x_ratio)
        child_y = int(parent_y + parent_height * y_ratio)
        child_width = int(parent_width * width_ratio)
        child_height = int(parent_height * height_ratio)
        
        return {
            "x": child_x,
            "y": child_y,
            "width": child_width,
            "height": child_height
        }

    def bounds_to_tuple(self, bounds: Dict[str, int]) -> Tuple[int, int, int, int]:
        return (
            bounds.get("x", 0),
            bounds.get("y", 0),
            bounds.get("width", 0),
            bounds.get("height", 0)
        )

    def tuple_to_bounds(self, bounds_tuple: Tuple[int, int, int, int]) -> Dict[str, int]:
        if len(bounds_tuple) >= 4:
            return {
                "x": bounds_tuple[0],
                "y": bounds_tuple[1],
                "width": bounds_tuple[2],
                "height": bounds_tuple[3]
            }
        return {"x": 0, "y": 0, "width": 0, "height": 0}

    def is_point_in_bounds(self, point: Tuple[int, int], bounds: Dict[str, int]) -> bool:
        px, py = point
        x = bounds.get("x", 0)
        y = bounds.get("y", 0)
        width = bounds.get("width", 0)
        height = bounds.get("height", 0)
        
        return x <= px <= x + width and y <= py <= y + height

    def calculate_intersection(
        self,
        bounds1: Dict[str, int],
        bounds2: Dict[str, int]
    ) -> Optional[Dict[str, int]]:
        x1 = bounds1.get("x", 0)
        y1 = bounds1.get("y", 0)
        w1 = bounds1.get("width", 0)
        h1 = bounds1.get("height", 0)
        
        x2 = bounds2.get("x", 0)
        y2 = bounds2.get("y", 0)
        w2 = bounds2.get("width", 0)
        h2 = bounds2.get("height", 0)
        
        ix = max(x1, x2)
        iy = max(y1, y2)
        iw = min(x1 + w1, x2 + w2) - ix
        ih = min(y1 + h1, y2 + h2) - iy
        
        if iw > 0 and ih > 0:
            return {
                "x": ix,
                "y": iy,
                "width": iw,
                "height": ih
            }
        return None

    def calculate_area(self, bounds: Dict[str, int]) -> int:
        width = bounds.get("width", 0)
        height = bounds.get("height", 0)
        return width * height

    def normalize_path(self, path: str) -> str:
        if not path:
            return ""
        return os.path.normpath(path)

    def paths_equal(self, path1: str, path2: str, case_sensitive: bool = False) -> bool:
        if not path1 or not path2:
            return False
        
        norm1 = self.normalize_path(path1)
        norm2 = self.normalize_path(path2)
        
        if case_sensitive:
            return norm1 == norm2
        else:
            return norm1.lower() == norm2.lower()


def get_coordinate_calculator() -> CoordinateCalculator:
    return CoordinateCalculator()
