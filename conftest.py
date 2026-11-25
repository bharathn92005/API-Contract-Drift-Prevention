import sys
from pathlib import Path

# Make imports work from project root
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent / "contract_platform"))
sys.path.insert(0, str(Path(__file__).resolve().parent / "services" / "order_service"))
sys.path.insert(0, str(Path(__file__).resolve().parent / "services" / "user_service"))
