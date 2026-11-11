"""
==============================================================================
PACKAGE: AGENTS (MULTI-AGENT QUANT WYCKOFF SYSTEM)
Dự án: Kiemcom_chungkhoan
Kiến trúc: Plug-and-Play Multi-Agent System
- BaseAgent: Abstract Base Class
- QuantDiagnostician: Agent 1 (Chẩn đoán Số liệu & Trích xuất Fact Sheet)
- WyckoffStrategist: Agent 2 & 3 (Chiến Lược Gia Wyckoff & Phản Biện Rủi Ro)
- ExecutiveReporter: Agent 4 (Giám Đốc Điều Hành & Xuất Bản Báo Cáo)
==============================================================================
"""

from src.agents.base_agent import BaseAgent
from src.agents.agent_quant_diagnostician import QuantDiagnostician
from src.agents.agent_wyckoff_strategist import WyckoffStrategist
from src.agents.agent_executive_reporter import ExecutiveReporter

__all__ = [
    "BaseAgent",
    "QuantDiagnostician",
    "WyckoffStrategist",
    "ExecutiveReporter",
]

