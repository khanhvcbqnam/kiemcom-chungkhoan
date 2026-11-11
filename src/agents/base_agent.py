"""
==============================================================================
MODULE: BASE AGENT SCHEMA
Dự án: Kiemcom_chungkhoan
Kiến trúc: Multi-Agent System (MAS) - Plug-and-Play
==============================================================================
"""

from abc import ABC, abstractmethod
from typing import Any, Dict


class BaseAgent(ABC):
    """
    Abstract Base Class định nghĩa giao thức chuẩn hóa cho mọi tác nhân (Agent)
    trong Hệ thống Đa Tác Nhân (Multi-Agent System).
    """

    def __init__(self, name: str, role: str) -> None:
        self.name = name
        self.role = role

    @abstractmethod
    def run(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Thực thi nhiệm vụ chính của Agent.
        :param input_data: Dữ liệu đầu vào chuẩn hóa (Dict).
        :return: Kết quả xử lý chuẩn hóa (Dict).
        """
        pass

    def get_info(self) -> Dict[str, str]:
        return {
            "name": self.name,
            "role": self.role,
        }

